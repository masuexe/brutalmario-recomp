"""Differential tests of generated leaf code against the pinned interpreter."""
from contextlib import contextmanager
from pathlib import Path
from typing import NamedTuple
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
ENGINE = ROOT / 'local/upstream/snesrecomp'
sys.path.insert(0, str(ROOT / 'tools'))
from generator_patches import prepare

# Synthetic instruction fixtures, also verified against the user's ROM
# when available. Nothing is copied into a prepared game image.
INDEXED_CODE = bytes.fromhex('bc e5 0d b9 28 f8 85 00 ac d9 13 c0 0a d0 07 ac e8 1d c0 01 d0 11 ad d6 0d 4a 4a a8 b9 11 1f a8 b9 75 f8 25 00 f0 02 a9 01 60')
CODE = bytes.fromhex('a7 8a a6 8a e8 d0 05 a2 00 80 e6 8c 86 8a 60')
PALETTE_CODE = bytes.fromhex('a9 23 8d 21 21 a9 34 8d 22 21 a9 12 8d 22 21 60')
SPRITE_Y_CODE = bytes.fromhex('5a 20 a7 f1 7a a2 19 a5 00 18 7d dd f0 85 0e a5 01 7d f5 f0 d0 39 a5 02 18 7d 0d f1 85 0f a5 03 69 00 d0 2b a5 0e c9 f0 b0 25 99 00 03 a5 0f 99 01 03 bd c5 f0 99 02 03 bd 25 f1 09 30 99 03 03 5a 98 4a 4a a8 a9 02 99 60 04 7a c8 c8 c8 c8 ca 10 b5 ae de 0d 60')
SPRITE_CODE = bytes.fromhex('20 a7 f1 a0 00 a2 1f a5 00 18 7d ef ef 85 0e a5 01 7d 0f f0 d0 39 a5 02 18 7d 2f f0 85 0f a5 03 69 00 d0 2b a5 0e c9 f0 b0 25 99 00 03 a5 0f 99 01 03 bd cf ef 99 02 03 bd 4f f0 09 30 99 03 03 5a 98 4a 4a a8 a9 02 99 60 04 7a c8 c8 c8 c8 ca 10 b5 ae de 0d 60')

COORDINATE_CODE = bytes.fromhex('bd 65 0e eb bd 35 0e c2 20 38 f9 1a 00 99 00 00 e2 20 60')
CALLER15_CODE = bytes.fromhex('8a 18 69 10 aa a0 02 20 32 a0 ae de 0d a0 00') + COORDINATE_CODE
CALLER_CODE = bytes.fromhex(
    '8a 18 69 10 aa a0 02 20 c2 f1 ae de 0d a5 02 38 fd 55 0e 85 02 b0 02 c6 03 a0 00') + COORDINATE_CODE

RECORDS_CALLER_CODE = bytes.fromhex('ad b7 06 29 07 a8 ad b7 06 4a 4a 4a aa bf 20 18 7f 39 97 a1 f0 04 20 5b a2 60 af dd ff 7f c9 22 d0 01 60 a9 22 8f dd ff 7f c2 30 af 7b 83 7f aa 18 69 06 00 8f 7b 83 7f a9 50 7c 9f 7d 83 7f a9 00 01 9f 7f 83 7f a9 fe 38 9f 81 83 7f af 7b 83 7f aa 18 69 06 00 8f 7b 83 7f a9 50 7d 9f 7d 83 7f a9 00 01 9f 7f 83 7f a9 fe 38 9f 81 83 7f af 7b 83 7f aa 18 69 06 00 8f 7b 83 7f a9 50 9c 9f 7d 83 7f a9 00 01 9f 7f 83 7f a9 fe 38 9f 81 83 7f af 7b 83 7f aa 18 69 06 00 8f 7b 83 7f a9 50 9d 9f 7d 83 7f a9 00 01 9f 7f 83 7f a9 fe 38 9f 81 83 7f e2 30 a9 ff 9f 83 83 7f 60')
RECORDS_LEAF_CODE = bytes.fromhex('af dd ff 7f c9 33 d0 01 60 a9 33 8f dd ff 7f c2 30 af 7b 83 7f aa 18 69 06 00 8f 7b 83 7f a9 50 7c 9f 7d 83 7f a9 00 01 9f 7f 83 7f a9 38 38 9f 81 83 7f af 7b 83 7f aa 18 69 06 00 8f 7b 83 7f a9 50 7d 9f 7d 83 7f a9 00 01 9f 7f 83 7f a9 39 38 9f 81 83 7f af 7b 83 7f aa 18 69 06 00 8f 7b 83 7f a9 50 9c 9f 7d 83 7f a9 00 01 9f 7f 83 7f a9 48 38 9f 81 83 7f af 7b 83 7f aa 18 69 06 00 8f 7b 83 7f a9 50 9d 9f 7d 83 7f a9 00 01 9f 7f 83 7f a9 49 38 9f 81 83 7f e2 30 a9 ff 9f 83 83 7f 60')

BUFFER_FLAGS_CODE = bytes.fromhex('c2 30 a6 08 bf 00 d0 7e 29 ff 00 e2 30 85 08 a2 09 bf 78 90 04 c9 ff f0 0c c5 08 f0 32 da fa e2 20 ca 10 ed 60 c2 20 da ad b3 0d 29 ff 00 aa bd 11 1f 29 ff 00 d0 e7 ae d6 0d bd 19 1f cf 82 90 04 d0 db bd 17 1f cf 84 90 04 d0 d2 fa e2 20 bd 06 a1 05 07 85 07 60')

BUFFER_READ_CODE = bytes.fromhex('a5 04 c9 00 08 b0 18 c2 30 da a6 04 bf 00 c8 7e fa 29 ff 00 f0 09 c9 87 00 b0 04 e2 30 18 60 e2 30 38 60')

BUFFER_INDEX_CODE = bytes.fromhex('a5 00 29 0f 00 85 04 a5 00 29 10 00 0a 0a 0a 0a 65 04 85 04 a5 02 0a 0a 0a 0a 29 ff 00 65 04 85 04 a5 02 29 10 00 f0 08 a5 04 18 69 00 02 85 04 bd 11 1f 29 ff 00 f0 08 a5 04 18 69 00 04 85 04 60')


def lorom_offset(bank, address):
    """Map an unmirrored fixture bank and CPU address to a headerless ROM offset."""
    return bank * 0x8000 + (address & 0x7fff)


def lorom_table(rom, bank, address, size, *, label='table'):
    start = lorom_offset(bank, address)
    table = rom[start:start + size]
    if len(table) != size:
        raise ValueError(f'demo-1-1.sfc {label} at ${bank:02X}:{address:04X}: '
                         f'expected {size} bytes, got {len(table)}')
    return table


class Fixture(NamedTuple):
    bank: int
    pc: int
    code: bytes
    m: int = 1
    x: int = 1

    @property
    def offset(self):
        return lorom_offset(self.bank, self.pc)

    def preceding_table(self, rom, base):
        """Read the same-bank table ending just before this entry point."""
        if not 0x8000 <= base < self.pc <= 0xffff:
            raise ValueError(f'invalid table base ${base:04X} for fixture ${self.bank:02X}:{self.pc:04X}')
        return lorom_table(rom, self.bank, base, self.pc - base)

    def with_instruction_replaced(self, pattern, replacement):
        """Return a new fixture without moving any subsequent instructions."""
        if not pattern or len(pattern) != len(replacement):
            raise ValueError('expected nonempty instruction bytes and an equal-length replacement')
        start = self.code.find(pattern)
        if start < 0 or start != self.code.rfind(pattern):
            reason = 'missing' if start < 0 else 'ambiguous'
            raise ValueError(f'fixture ${self.bank:02X}:{self.pc:04X}: {reason} instruction {pattern.hex(" ")}')
        return self._replace(code=self.code[:start] + replacement + self.code[start + len(pattern):])

    def relocate_operand(self, instruction, address):
        """Patch only the 16- or 24-bit address of a unique instruction byte sequence."""
        pattern = bytes.fromhex(instruction)
        if len(pattern) not in (3, 4):
            raise ValueError(f'expected opcode and 16- or 24-bit address: {instruction}')
        operand = address.to_bytes(len(pattern) - 1, 'little')
        return self.with_instruction_replaced(pattern, pattern[:1] + operand).code


COPY_FIXTURE = Fixture(0x0d, 0xa6ba, bytes.fromhex(
    'a5 04 85 6b 85 6e a5 05 85 6c 85 6f ad 28 19 8d a1 1b 60'))

# The same entry point may host different synthetic instruction sequences.
FIXTURES = {
    'pointer': Fixture(0x00, 0xb983, CODE, x=0),
    'indexed': Fixture(0x04, 0xf87c, INDEXED_CODE),
    'records_caller': Fixture(0x15, 0xa19f, RECORDS_CALLER_CODE),
    'records_leaf': Fixture(0x15, 0xa25b, RECORDS_LEAF_CODE),
    'buffer_flags': Fixture(0x15, 0xa110, BUFFER_FLAGS_CODE),
    'buffer_read': Fixture(0x15, 0xa0e3, BUFFER_READ_CODE, m=0),
    'buffer_index': Fixture(0x15, 0xa2fd, BUFFER_INDEX_CODE, m=0),
    'caller15': Fixture(0x15, 0xa023, CALLER15_CODE),
    'coordinate15': Fixture(0x15, 0xa032, COORDINATE_CODE),
    'sprite_y': Fixture(0x13, 0xf13d, SPRITE_Y_CODE),
    'sprite': Fixture(0x13, 0xf06f, SPRITE_CODE),
    'caller': Fixture(0x13, 0xf1a7, CALLER_CODE),
    'coordinate': Fixture(0x13, 0xf1c2, COORDINATE_CODE),
    'palette': Fixture(0x0d, 0xa6ba, PALETTE_CODE),
    'palette80': Fixture(0x16, 0x9585, bytes.fromhex('a2 00 bd 94 94 f0 12 8d 21 21 bd 35 95 8d 22 21 bd e5 94 8d 22 21 e8 80 e9 60')),
    'palette30': Fixture(0x13, 0xefb2, bytes.fromhex('a2 00 bd 57 ef f0 12 8d 21 21 bd 94 ef 8d 22 21 bd 76 ef 8d 22 21 e8 80 e9 ae de 0d 60')),
    'restore_pointer': Fixture(0x0d, 0xa6b1, bytes.fromhex('a5 6b 85 04 a5 6c 85 05 60')),
    'advance_row': Fixture(0x0d, 0xa97d, bytes.fromhex('a5 57 18 69 10 85 57 a8 90 0a a5 6c 69 00 85 6c 85 6f 85 05 60')),
    'frame_phase': Fixture(0x15, 0xa055, bytes.fromhex('a5 13 18 7d 45 a0 60')),
    'clear': Fixture(0x16, 0x9f2b, b'\xad\x11\x1f\xc9\x06\xf0\x0b\xa2\x07\xa9\x00\x9f\xa0\xff\x7f\xca\x10\xf7`'),
    'copy': COPY_FIXTURE,
    'copy_mmio': COPY_FIXTURE._replace(code=COPY_FIXTURE.relocate_operand('8d a1 1b', 0x2100)),
}


HELPER_MAX_DP_OFFSET = {
    'restore_pointer': 0x6c,
    'advance_row': 0x6f,
    'frame_phase': 0x13,
}

PROBE_HARNESSES = {
    'pointer': ('aot_bus_timing_test.c', ()),
    'indexed': ('aot_indexed_timing_test.c', ()),
    'clear': ('aot_wram_timing_test.c', ('CLEAR_FIXTURE',)),
    'copy': ('aot_wram_timing_test.c', ('COPY_FIXTURE',)),
    'copy_mmio': ('aot_wram_timing_test.c', ('COPY_MMIO_FIXTURE',)),
}


def validate_buffer_address(label, address, allowed):
    if not isinstance(address, int) or address not in allowed:
        raise ValueError(f'unsupported buffer {label}: {address!r}')


def fixture_address_defines(spec):
    return f'#define CODE_BANK {spec.bank:#x}\n#define CODE_PC {spec.pc:#x}\n'


def fixture_array(name, values, *, element_type='const uint8_t'):
    items = ','.join(map(str, values))
    return f'static {element_type} {name}[] = {{{items}}};\n'


def relocate_palette_reads(spec, base, count, relocated_base):
    """Move the three LDA abs,X reads together, keeping each table's relative address."""
    # The zero-terminated index table precedes two arrays of color bytes.
    for offset in (0, count + 1, 2 * count + 1):
        original = b'\xbd' + (base + offset).to_bytes(2, 'little')
        relocated = b'\xbd' + (relocated_base + offset).to_bytes(2, 'little')
        spec = spec.with_instruction_replaced(original, relocated)
    return spec


def palette_loop_header(spec, base, count, table):
    return (fixture_address_defines(spec) +
            f'#define TABLE_BASE {base}\n'
            f'#define COLOR_COUNT {count}\n' +
            fixture_array('code', spec.code) + fixture_array('table_bytes', table))


# Keep source offsets intact while ignoring C comments and quoted literals.
_C_NON_CODE = re.compile(r"""
    //(?:\\\n|[^\n])*
  | /\*.*?(?:\*/|\Z)
  | "(?:\\(?:.|\Z)|[^"\\])*(?:"|\Z)
  | '(?:\\(?:.|\Z)|[^'\\])*(?:'|\Z)
""", re.VERBOSE | re.DOTALL)


def _mask_non_code(source):
    return _C_NON_CODE.sub(lambda match: ' ' * len(match[0]), source)


def _unique_match(code, pattern, label):
    matches = list(re.finditer(pattern, code, re.MULTILINE))
    if len(matches) != 1:
        raise ValueError(f'{label}: expected one match, found {len(matches)}')
    return matches[0]


def extract_functions(source, signature, names):
    """Copy the requested definitions from the pinned C sources in probe order."""
    code = _mask_non_code(source)
    parts = []
    for name in names:
        pattern = rf'^[ \t]*({signature}\s+{re.escape(name)})\s*' r'\([^;{}]*\)\s*\{'
        match = _unique_match(code, pattern, name)
        depth = 1
        for i in range(match.end(), len(code)):
            depth += (code[i] == '{') - (code[i] == '}')
            if depth == 0:
                parts.append(source[match.start(1):i + 1] + '\n')
                break
        else:
            raise ValueError(f'{name}: unterminated function body')
    return ''.join(parts)


def legacy_palette_source(source):
    """Redirect the synthetic palette probe and its trace labels to the legacy control."""
    entry = 'Probe_M1X1'
    helpers = {
        'M1AotPaletteWrite8': 'LegacyPaletteWrite8',
        'M1AotPaletteWriteSupported': 'LegacyPaletteWriteSupported',
    }
    probe = extract_functions(source, 'RecompReturn', (entry,))
    code = re.sub(r'\bextern\b[^;{}]*;', '', _mask_non_code(probe))
    # Each of the three stores (index, low byte, high byte) needs both calls.
    for name in helpers:
        calls = len(re.findall(rf'\b{name}\s*\(', code))
        if calls != 3:
            raise ValueError(f'{name}: expected 3 calls, found {calls}')
    renames = {entry: 'LegacyProbe_M1X1', **helpers}
    pattern = r'\b(?:' + '|'.join(renames) + r')\b'
    return re.sub(pattern, lambda match: renames[match[0]], source)


def extract_opcode_clocks(source):
    """Copy the bridge's post-op clock updates up to cartridge/APU scheduling."""
    code = _mask_non_code(source)
    start = _unique_match(code, r'^[ \t]*unsigned\s+_internal\s*=\s*'
                          r'\(unsigned\)\s*_cyc\s*>\s*s_interp_bus_cycles\b',
                          'post-op clock start').start()
    # The pinned updates are straight-line code. Never borrow a later block's guard.
    block = re.split(r'[{}]', code[start:], maxsplit=1)[0]
    end = _unique_match(block, r'^[ \t]*if\s*\(\s*g_snes\s*&&\s*g_snes\s*->\s*cart\s*\)',
                        'post-op cartridge guard').start()
    return source[start:start + end]


class FixtureRelocationTests(unittest.TestCase):
    def test_palette_reads_follow_the_tables_even_when_instructions_move(self):
        code = bytes.fromhex('ea bd 94 94 ea bd 35 95 ea bd e5 94 60')
        spec = FIXTURES['palette80']._replace(code=code)
        moved = relocate_palette_reads(spec, 0x9494, 80, 0xa0f0)
        self.assertEqual(moved.code, bytes.fromhex('ea bd f0 a0 ea bd 91 a1 ea bd 41 a1 60'))
        self.assertEqual(spec.code, code)

    def test_palette_requires_each_indexed_read_exactly_once(self):
        spec = FIXTURES['palette80']
        for instruction in ('bd 94 94', 'bd 35 95', 'bd e5 94'):
            read = bytes.fromhex(instruction)
            missing = spec.with_instruction_replaced(read, b'\xad' + read[1:])
            duplicate = spec._replace(code=spec.code + read)
            for reason, invalid in (('missing', missing), ('ambiguous', duplicate)):
                with self.subTest(instruction=instruction, reason=reason):
                    with self.assertRaisesRegex(ValueError, f'{reason} instruction {instruction}'):
                        relocate_palette_reads(invalid, 0x9494, 80, 0xa0f0)

    def test_width_patches_preserve_the_original_fixture_and_instruction_positions(self):
        spec = Fixture(0x13, 0xf1c2, bytes.fromhex('ea c2 20 38 e2 20 60'))
        narrow = spec.with_instruction_replaced(b'\xc2\x20', b'\x38\x38')
        narrow = narrow.with_instruction_replaced(b'\xe2\x20', b'\x38\x38')
        self.assertEqual(narrow.code, bytes.fromhex('ea 38 38 38 38 38 60'))
        self.assertEqual(spec.code, bytes.fromhex('ea c2 20 38 e2 20 60'))

    def test_rejects_empty_or_resized_instruction_patches(self):
        spec = FIXTURES['coordinate']
        for pattern, replacement in ((b'', b''), (b'\xc2\x20', b'\x38'), (b'\xe2\x20', b'\x38' * 3)):
            with self.subTest(pattern=pattern), self.assertRaises(ValueError):
                spec.with_instruction_replaced(pattern, replacement)

    def test_changes_only_the_address_in_little_endian_order(self):
        spec = Fixture(0x15, 0xa000, bytes.fromhex('bd 11 1f bf 00 c8 7e 60'))
        self.assertEqual(spec.relocate_operand('bd 11 1f', 0x1234),
                         bytes.fromhex('bd 34 12 bf 00 c8 7e 60'))
        self.assertEqual(spec.relocate_operand('bf 00 c8 7e', 0x7efffe),
                         bytes.fromhex('bd 11 1f bf fe ff 7e 60'))
        self.assertEqual(spec.relocate_operand('bf 00 c8 7e', 0x7ec800), spec.code)

    def test_rejects_missing_or_ambiguous_matches_even_for_unchanged_addresses(self):
        for code, reason in (('bf 00 c8 7f', 'missing'), ('bf 00 c8 7e bf 00 c8 7e', 'ambiguous')):
            spec = Fixture(0x15, 0xa000, bytes.fromhex(code))
            message = f'15:A000: {reason} instruction bf 00 c8 7e'
            with self.subTest(code=code), self.assertRaisesRegex(ValueError, message):
                spec.relocate_operand('bf 00 c8 7e', 0x7ec800)


class FunctionExtractionTests(unittest.TestCase):
    clock_start = 'unsigned _internal = (unsigned)_cyc > s_interp_bus_cycles ? 1 : 0;\n'
    cart_guard = 'if (g_snes && g_snes->cart)\n'

    def test_opcode_clocks_preserve_indentation_and_stop_before_scheduling(self):
        earlier = f'{self.cart_guard}    earlier();\n/*\n{self.clock_start}*/\n'
        clocks = (f'\t{self.clock_start}'
                  '  /* } */ snes_refresh_charge();\n'
                  '  if (g_snes) snes_sync_master_clock(g_snes, cpu->master_cycles);\n')
        scheduling = '  if(g_snes && g_snes->cart)\n    cart_sync();\napu_sync();\n'
        self.assertEqual(extract_opcode_clocks(earlier + clocks + scheduling), clocks)

    def test_opcode_clocks_require_unique_boundaries_in_the_same_block(self):
        start, guard = self.clock_start, self.cart_guard
        for source in (guard, start * 2 + guard, start, start + guard * 2,
                       start + '}\n' + guard, start + '/*\n' + guard + '*/\n'):
            with self.subTest(source=source), self.assertRaisesRegex(ValueError, 'post-op'):
                extract_opcode_clocks(source)

    def test_ignores_non_code_and_prototypes_and_preserves_order(self):
        first = r'''static int first(void) {
    // } and a continued comment \
    }
    if (ok) { puts("escaped quote \" and }"); }
    return '}' + '\''; /* { */
}
'''
        second = 'static void second(int x) /* } */\n{ if (x) { run(); } }\n'
        source = ('/*\nstatic int first(void) { return 0; }\n*/\n'
                  'static int first(void);\n' + first + second)
        self.assertEqual(extract_functions(source, r'static\s+\w+', ('second', 'first')),
                         second + first)

    def test_rejects_missing_ambiguous_or_incomplete_definitions(self):
        definition = 'void probe(void) {}\n'
        for source in ('void probe(void);\nvoid other(void) {}', definition * 2,
                       'void probe(void) { /* } */', 'void probe(void) { puts("}',
                       'void probe(void) { puts("}\\', "void probe(void) { return '}\\"):
            with self.subTest(source=source), self.assertRaisesRegex(ValueError, 'probe'):
                extract_functions(source, 'void', ('probe',))


class _TimingProbes(unittest.TestCase):
    """Probe paths shared by input validation and compiled timing tests."""

    @classmethod
    def checked_fixture(cls, name):
        """Check the original instructions before applying any probe-specific edits."""
        spec = FIXTURES[name]
        if cls.rom is not None:
            offset = spec.offset
            if cls.rom[offset:offset + len(spec.code)] != spec.code:
                raise ValueError(f'demo-1-1.sfc code mismatch at ${spec.bank:02X}:{spec.pc:04X} (offset {offset:#x})')
        return spec

    def require_rom(self, purpose):
        if self.rom is None:
            self.skipTest(f'requires the verified local ROM for {purpose}')
        return self.rom

    def emit(self, generator, fixture, *, code=None, func_name='Probe', declarations=''):
        spec = FIXTURES[fixture]
        if code is None:
            code = spec.code
        offset = spec.offset
        header = (f'#include "cpu_state.h"\n{declarations}'
                  '#include "common_cpu_infra.h"\n#include "cpu_trace.h"\n')
        script = ('from snes65816 import set_rom_image_size\n'
                  'from v2.emit_function import emit_function\n'
                  f'rom=bytearray(0x100000);rom[{offset}:{offset}+{len(code)}]={code!r}\n'
                  'set_rom_image_size(len(rom))\n'
                  f'print({header!r} + emit_function(bytes(rom),{spec.bank},{spec.pc},'
                  f'{spec.m},{spec.x},func_name={func_name!r}))\n')
        env = os.environ.copy()
        env['PYTHONPATH'] = str(generator / 'recompiler')
        return subprocess.run([sys.executable, '-c', script], cwd=ROOT, env=env,
                              capture_output=True, text=True)

    def write_generated_source(self, path, generator, fixture, **options):
        """Write a successful emission and return its text for derived sources."""
        result = self.emit(generator, fixture, **options)
        self.assertEqual(result.returncode, 0, result.stderr)
        path.write_text(result.stdout)
        return result.stdout

    def call_chain_sources(self, entry, *callees, prefix=''):
        """Write one C file per function, declaring every M/X variant of each callee."""
        targets = [FIXTURES[fixture] for fixture, _ in callees]
        declarations = ''.join(
            f'RecompReturn bank_{target.bank:02X}_{target.pc:04X}_M{m}X{x}(CpuState *);\n'
            for target in targets for m in range(2) for x in range(2))
        sources = []
        for fixture, name in (entry, *callees):
            source = self.path / f'{prefix}{name}.c'
            self.write_generated_source(source, self.generator, fixture,
                                        func_name=name, declarations=declarations)
            sources.append(source)
        return sources

    def assert_exit_code(self, result, expected=0):
        self.assertEqual(result.returncode, expected, result.stdout + result.stderr)

    def compile_and_run(self, name, harness, *sources, defines=(), fixture_headers=True):
        """Always check compilation. The old generator probe expects a runtime failure."""
        binary = self.path / name
        command = ['cc', *(f'-D{define}=1' for define in defines), '-std=c11', '-O2',
                   '-DSNESRECOMP_TRACE=0', '-DSNESRECOMP_REVERSE_DEBUG=0',
                   f'-I{self.include}', '-I' + str(self.include / 'snes')]
        if fixture_headers:
            command.append(f'-I{self.path}')
        command.extend([ROOT / 'tests' / harness, *sources, self.path / 'paced.c',
                        ROOT / 'recomp/aot_timing.c', self.include / 'snes/interp816.c', '-o', binary])
        build = subprocess.run(list(map(str, command)), capture_output=True, text=True)
        self.assert_exit_code(build)
        return subprocess.run([str(binary)], capture_output=True, text=True)

    def check_timing(self, name, harness, *sources, **options):
        result = self.compile_and_run(name, harness, *sources, **options)
        self.assert_exit_code(result)
        print(result.stdout, end='')
        return result

    def check_leaf_timing(self, name, harness, *, fixture=None, code=None, defines=()):
        """Generate one C source for a timing harness shared by one or more fixtures."""
        if fixture is None:
            fixture = name
        source = self.path / f'{name}.c'
        self.write_generated_source(source, self.generator, fixture, code=code)
        return self.check_timing(name, harness, source, defines=defines)

    def build_run(self, generator, fixture='pointer'):
        try:
            harness, defines = PROBE_HARNESSES[fixture]
        except KeyError:
            raise ValueError(f'unsupported probe fixture: {fixture!r}') from None
        # The MMIO probe redirects a store only in the generated copy.
        self.checked_fixture('copy' if fixture == 'copy_mmio' else fixture)
        generated = self.path / 'generated.c'
        self.write_generated_source(generated, generator, fixture)
        return self.compile_and_run('probe', harness, generated, defines=defines, fixture_headers=False)

    def check_probe(self, fixture, expected):
        result = self.build_run(self.generator, fixture)
        self.assert_exit_code(result)
        self.assertEqual(result.stdout, expected + '\n')

    def sprite_probe(self, saved_y):
        rom = self.require_rom('sprite tables')
        if saved_y:
            sprite, table_base, loop_count = 'sprite_y', 0xf0c5, 26
        else:
            sprite, table_base, loop_count = 'sprite', 0xefcf, 32
        spec = self.checked_fixture(sprite)
        # The caller ends with the coordinate routine. Check it first for a precise mismatch address.
        self.checked_fixture('coordinate')
        caller = self.checked_fixture('caller')
        code = rom[spec.offset:caller.offset + len(caller.code)]
        table = spec.preceding_table(rom, table_base)
        (self.path / 'sprite_fixture.h').write_text(
            fixture_address_defines(spec) +
            f'#define TABLE_BASE {table_base}\n'
            f'#define LOOP_COUNT {loop_count}\n#define SAVED_Y {int(saved_y)}\n' +
            fixture_array('code', code) +
            fixture_array('table_bytes', table))
        sources = self.call_chain_sources(
            (sprite, 'Sprite'), ('caller', 'Caller'), ('coordinate', 'Callee'), prefix='sprite_')
        return self.check_timing('sprite', 'aot_sprite_timing_test.c', *sources)

    def buffer_flags_probe(self, compare_address):
        validate_buffer_address('flags compare address', compare_address, (0x049082, 0x001fff, 0x7effff, 0x7efffe))
        rom = self.require_rom('lookup tables')
        spec = self.checked_fixture('buffer_flags')
        code = spec.relocate_operand('cf 82 90 04', compare_address)
        relocation = ''
        if code != spec.code:
            guard = 0 if compare_address == 0x7efffe else 0xa14d
            relocation = f'#define RELOCATED_FIXTURE 1\n#define COMPARE_GUARD {guard}\n'
        (self.path / 'buffer_flags_fixture.h').write_text(
            fixture_address_defines(spec) + relocation +
            fixture_array('code', code) +
            fixture_array('table_bytes', lorom_table(rom, 0x04, 0x9078, 14)) +
            fixture_array('mask_bytes', lorom_table(rom, 0x15, 0xa106, 10)))
        return self.check_leaf_timing('buffer_flags', 'aot_buffer_flags_timing_test.c', code=code)

    def buffer_read_probe(self, table_base):
        validate_buffer_address('read table base', table_base, (0x7ec800, 0x001ffe, 0x7efffe))
        spec = self.checked_fixture('buffer_read')
        code = spec.relocate_operand('bf 00 c8 7e', table_base)
        (self.path / 'buffer_read_fixture.h').write_text(
            fixture_address_defines(spec) +
            f'#define TABLE_BASE {table_base}\n' +
            ('#define RELOCATED_FIXTURE 1\n' if code != spec.code else '') +
            fixture_array('code', code))
        return self.check_leaf_timing('buffer_read', 'aot_buffer_read_timing_test.c', code=code)

    def buffer_index_probe(self, operand):
        validate_buffer_address('index operand', operand, (0x1f11, 0xffff))
        spec = self.checked_fixture('buffer_index')
        code = spec.relocate_operand('bd 11 1f', operand)
        (self.path / 'buffer_index_fixture.h').write_text(
            fixture_address_defines(spec) +
            f'#define TABLE_OPERAND {operand}\n' +
            ('#define BANK_WRAP_FIXTURE 1\n' if operand == 0xffff else '') +
            fixture_array('code', code))
        return self.check_leaf_timing('buffer_index', 'aot_buffer_index_timing_test.c', code=code)

    def helper_probe(self, fixture):
        spec = self.checked_fixture(fixture)
        last_dp = 0x1fff - HELPER_MAX_DP_OFFSET[fixture]
        header = (
            fixture_address_defines(spec) +
            f'#define LAST_DP {last_dp}\n'
            f'#define HELPER_{fixture.upper()} 1\n' +
            fixture_array('code', spec.code))
        if fixture == 'frame_phase':
            rom = self.require_rom('the indexed table span')
            table = lorom_table(rom, 0x15, 0xa045, 256, label='frame phase table')
            header += fixture_array('table_bytes', table)
        (self.path / 'helper_fixture.h').write_text(header)
        return self.check_leaf_timing('helper', 'aot_helpers_timing_test.c', fixture=fixture)

    def palette_probe(self, fixture='palette', *, code_override=None):
        if fixture not in ('palette', 'palette80', 'palette30'):
            raise ValueError(f'unsupported palette fixture: {fixture!r}')
        generated = self.path / 'palette.c'
        source = self.write_generated_source(generated, self.generator, fixture, code=code_override)
        sources = [generated]
        if fixture == 'palette':
            harness = 'aot_mmio_event_test.c'
            legacy = self.path / 'legacy-palette.c'
            legacy.write_text(legacy_palette_source(source))
            sources.append(legacy)
        else:
            harness = 'aot_palette_loop_test.c'
        self.prepare_palette_bridge()
        result = self.compile_and_run('palette-events', harness, *sources)
        self.assert_exit_code(result)
        return result

    def prepare_palette_bridge(self):
        bridge = self.path / 'bridge_write.inc'
        if bridge.is_file():
            return
        source = (self.include / 'snes/interp_bridge.c').read_text()
        functions = extract_functions(source, r'static\s+\w+', (
            'bridge_region_speed', 'bridge_timing_bus', 'bridge_is_apu_port',
            'bridge_apu_port_diag_enabled', 'bridge_bus_write'))
        finish = ('static void bridge_finish_opcode(CpuState *cpu, int _cyc) {\n' +
                  extract_opcode_clocks(source) + '}\n')
        # Only a complete include can be reused by later probes.
        pending = bridge.with_suffix('.tmp')
        pending.write_text(functions + finish)
        pending.replace(bridge)


class ProbeInputTests(_TimingProbes):
    """Check probe inputs and fixtures without running the generator or compiler."""

    # Keep the expected file position independent of lorom_offset().
    FRAME_PHASE_TABLE_OFFSET = 0xaa045
    rom = None
    generator = None

    def setUp(self):
        self.path = Path(self.enterContext(tempfile.TemporaryDirectory()))

    @contextmanager
    def assert_rom_rejected_before_output(self, rom, message):
        with (
            patch.object(type(self), 'rom', rom),
            patch.object(Path, 'write_text', side_effect=AssertionError('unexpected fixture write')),
            patch.object(self, 'emit', side_effect=AssertionError('unexpected code generation')),
            self.assertRaisesRegex(ValueError, re.escape(message)),
        ):
            yield

    def test_probe_rejects_unsupported_fixtures_before_emission(self):
        with patch.object(self, 'emit') as emit:
            for fixture in ('palette', 'unknown'):
                with self.subTest(fixture=fixture), self.assertRaisesRegex(ValueError, fixture):
                    self.build_run(self.generator, fixture)
            emit.assert_not_called()

    def test_palette_probe_rejects_unsupported_fixtures_before_emission(self):
        with patch.object(self, 'emit') as emit:
            for fixture in ('pointer', 'palette99', 'unknown'):
                with self.subTest(fixture=fixture), self.assertRaisesRegex(ValueError, fixture):
                    self.palette_probe(fixture)
            emit.assert_not_called()

    def test_legacy_palette_renames_trace_and_only_whole_symbols(self):
        store = 'if (M1AotPaletteWriteSupported(addr, 1)) M1AotPaletteWrite8(cpu);\n'
        legacy = 'if (LegacyPaletteWriteSupported(addr, 1)) LegacyPaletteWrite8(cpu);\n'
        source = ('RecompReturn Probe_M1X1(void) {\n'
                  'trace("Probe_M1X1"); Probe_M1X1_extra();\n' + store * 3 + '}\n')
        expected = ('RecompReturn LegacyProbe_M1X1(void) {\n'
                    'trace("LegacyProbe_M1X1"); Probe_M1X1_extra();\n' + legacy * 3 + '}\n')
        self.assertEqual(legacy_palette_source(source), expected)

    def test_legacy_palette_rejects_renamed_entry_or_partial_redirect(self):
        store = 'if (M1AotPaletteWriteSupported(addr, 1)) M1AotPaletteWrite8(cpu);\n'
        for name in ('Probe_M1X1', 'M1AotPaletteWriteSupported', 'M1AotPaletteWrite8'):
            source = ('RecompReturn Probe_M1X1(void) {\n' + store * 3 +
                      f'extern void {name}(void); /* {name}() */ trace("{name}()");\n}}')
            changed = source.replace(name, 'Other' + name, 1)
            with (
                self.subTest(symbol=name),
                patch.object(self, 'write_generated_source', return_value=changed),
                self.assertRaisesRegex(ValueError, name),
            ):
                self.palette_probe()
        self.assertFalse((self.path / 'legacy-palette.c').exists())

    def test_changed_or_truncated_rom_instructions_are_rejected(self):
        copy_source = (COPY_FIXTURE.code, '0D:A6BA', 0x6a6ba)
        sources = {
            'pointer': (CODE, '00:B983', 0x3983),
            'indexed': (INDEXED_CODE, '04:F87C', 0x2787c),
            'clear': (FIXTURES['clear'].code, '16:9F2B', 0xb1f2b),
            'copy': copy_source,
            'copy_mmio': copy_source,
        }
        self.assertEqual(sources.keys(), PROBE_HARNESSES.keys())
        for probe, (code, address, offset) in sources.items():
            message = f'code mismatch at ${address} (offset {offset:#x})'
            cases = {'truncated': code[:-1], 'changed': code[:-1] + bytes([code[-1] ^ 1])}
            if probe == 'copy_mmio':
                cases['relocated'] = FIXTURES['copy_mmio'].code
            for reason, data in cases.items():
                with (
                    self.subTest(probe=probe, reason=reason),
                    self.assert_rom_rejected_before_output(bytes(offset) + data, message),
                ):
                    self.build_run(self.generator, probe)

    def test_sprite_probes_reject_changed_callees_before_writing(self):
        caller = FIXTURES['caller']
        rom = bytearray(caller.offset + len(caller.code))
        for spec in (FIXTURES['sprite'], FIXTURES['sprite_y'], caller):
            rom[spec.offset:spec.offset + len(spec.code)] = spec.code
        for saved_y in (False, True):
            for name in ('caller', 'coordinate'):
                target = FIXTURES[name]
                changed = rom.copy()
                changed[target.offset] ^= 1
                message = f'code mismatch at ${target.bank:02X}:{target.pc:04X}'
                with (
                    self.subTest(saved_y=saved_y, callee=name),
                    self.assert_rom_rejected_before_output(changed, message),
                ):
                    self.sprite_probe(saved_y)

    def test_buffer_probes_reject_invalid_addresses_before_lookup(self):
        cases = (
            (self.buffer_flags_probe, 0x001ffe, float(0x049082)),
            (self.buffer_read_probe, 0x001fff, float(0x7ec800)),
            (self.buffer_index_probe, 0xfffe, float(0x1f11)),
        )
        with patch.object(self, 'require_rom', self.fail), patch.object(self, 'checked_fixture', self.fail):
            for probe, *invalid in cases:
                for address in invalid:
                    with self.subTest(probe=probe.__name__, address=address), self.assertRaises(ValueError):
                        probe(address)

    def helper_header(self, fixture, rom):
        with patch.object(type(self), 'rom', rom), patch.object(self, 'check_leaf_timing'):
            self.helper_probe(fixture)
        return (self.path / 'helper_fixture.h').read_text()

    def test_helper_direct_page_limits(self):
        # Keep the documented limits independent of the operand offsets above.
        limits = {'restore_pointer': 0x1f93, 'advance_row': 0x1f90, 'frame_phase': 0x1fec}
        rom = bytearray(self.FRAME_PHASE_TABLE_OFFSET + 256)
        for fixture, expected in limits.items():
            with self.subTest(fixture=fixture):
                spec = FIXTURES[fixture]
                rom[spec.offset:spec.offset + len(spec.code)] = spec.code
                header = self.helper_header(fixture, rom)
                self.assertIn(f'#define LAST_DP {expected}', header.splitlines())

    def test_pointer_and_row_helpers_omit_the_frame_phase_table(self):
        for fixture in ('restore_pointer', 'advance_row'):
            spec = FIXTURES[fixture]
            for rom in (None, bytes(spec.offset) + spec.code):
                with self.subTest(fixture=fixture, has_rom=rom is not None):
                    self.assertNotIn('table_bytes', self.helper_header(fixture, rom))

    def test_preceding_table_stops_at_code_and_requires_the_full_span(self):
        spec = Fixture(1, 0x8004, b'\x60')
        rom = bytes(0x8000) + b'abcd' + spec.code
        self.assertEqual(spec.preceding_table(rom, 0x8000), b'abcd')
        self.assertEqual(spec.preceding_table(rom, 0x8003), b'd')
        with self.assertRaisesRegex(ValueError, 'expected 4 bytes, got 3'):
            spec.preceding_table(rom[:-2], 0x8000)

    def test_preceding_table_rejects_invalid_bounds_before_reading(self):
        spec = Fixture(1, 0x8004, b'\x60')
        for base in (0, 0x7fff, spec.pc, spec.pc + 1, 0x18000):
            with self.subTest(base=base), self.assertRaisesRegex(ValueError, 'invalid table base'):
                spec.preceding_table(None, base)

    def test_lorom_table_requires_complete_lookup_and_mask_data(self):
        # These tables precede the checked instructions, so test short reads directly.
        for bank, address, offset, size in (
            (0x04, 0x9078, 0x21078, 14),
            (0x15, 0xa106, 0xaa106, 10),
            (0x15, 0xa197, 0xaa197, 8),
        ):
            with self.subTest(bank=bank, address=address):
                data = bytes(range(1, size + 1))
                rom = bytes(offset) + data
                for available in (0, size - 1):
                    message = f'${bank:02X}:{address:04X}: expected {size} bytes, got {available}'
                    with self.assertRaisesRegex(ValueError, re.escape(message)):
                        lorom_table(rom[:offset + available], bank, address, size)
                self.assertEqual(lorom_table(rom, bank, address, size), data)
                self.assertEqual(lorom_table(rom + b'\xff', bank, address, size), data)

    def test_frame_phase_rejects_truncated_table_before_writing(self):
        spec = FIXTURES['frame_phase']
        for size in (23, 255):
            rom = bytearray(self.FRAME_PHASE_TABLE_OFFSET + size)
            rom[spec.offset:spec.offset + len(spec.code)] = spec.code
            message = f'frame phase table at $15:A045: expected 256 bytes, got {size}'
            with self.subTest(size=size), self.assert_rom_rejected_before_output(rom, message):
                self.helper_probe('frame_phase')


@unittest.skipUnless(shutil.which('git') and (ENGINE / 'recompiler/v2/emit_function.py').is_file(),
                     'requires the pinned engine and Git')
class _GeneratorProbes(_TimingProbes):
    @classmethod
    def setUpClass(cls):
        path = ROOT / 'local/roms/demo-1-1.sfc'
        cls.rom = path.read_bytes() if path.is_file() else None
        cls.checked_fixture('pointer')
        cls.generator = prepare('demo-1-1')


class GeneratorRejectionTests(_GeneratorProbes):
    def test_unmodeled_instruction_is_rejected(self):
        pointer = self.checked_fixture('pointer')
        probe = pointer.with_instruction_replaced(b'\xe8', b'\xea')  # INX -> NOP
        result = self.emit(self.generator, 'pointer', code=probe.code)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('requires a supported native width/opcode combination: $00B987 NOP', result.stderr)

    def test_unqualified_nested_callee_is_rejected(self):
        code = self.checked_fixture('caller').relocate_operand('20 c2 f1', 0xf000)
        result = self.emit(self.generator, 'caller', code=code)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('require a qualified callee: $13F1AE -> $F000', result.stderr)


@unittest.skipUnless(shutil.which('cc'), 'requires a C compiler')
class AotBusTimingTests(_GeneratorProbes):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.directory = tempfile.TemporaryDirectory(prefix='aot-bus-')
        cls.addClassCleanup(cls.directory.cleanup)
        cls.path = Path(cls.directory.name)
        cls.include = ENGINE / 'runner/src'
        source = (cls.include / 'cpu_state.c').read_text()
        header = '#include "cpu_state.h"\n#include <stdio.h>\n#include <stdlib.h>\n'
        functions = extract_functions(source, r'(?:uint\w*|void)', (
            'cpu_region_speed', 'cpu_read8_paced', 'cpu_read16_paced',
            'cpu_write8_paced', 'cpu_write16_paced'))
        (cls.path / 'paced.c').write_text(header + functions)

    def test_register_memory_clock_and_deadline_equivalence(self):
        self.check_probe('pointer', 'Pointer $00B983: 96 full executions, 620 deadline cutoffs, 4 entry guards passed')

    def test_old_generator_reproduces_ten_clock_error(self):
        result = self.build_run(ENGINE)
        self.assert_exit_code(result, expected=1)
        self.assertIn('clock mismatch: AOT=200 interpreter=190', result.stderr.splitlines())

    def test_indexed_reads_branches_and_deadlines(self):
        self.check_probe('indexed', 'Indexed $04F87C: 3510 interpreter differential cases passed')

    def test_long_indexed_wram_clear_and_deadlines(self):
        self.check_probe('clear', 'WRAM $169F2B: 9480 interpreter differential cases passed')

    def test_direct_page_wram_copy_and_deadlines(self):
        self.check_probe('copy', 'WRAM $0DA6BA: 9480 interpreter differential cases passed')

    def test_mmio_store_yields_before_effects(self):
        self.check_probe('copy_mmio', 'WRAM write guard: yielded at $0DA6C9 before MMIO store to $2100')

    def assert_timing_summary(self, result, label, cases, checks='state/write-order/clock/continuation'):
        self.assertEqual(result.stdout, f'{label}: {cases} {checks} cases passed\n')

    def test_sprite_loop_nested_calls_stack_and_deadlines(self):
        result = self.sprite_probe(saved_y=False)
        self.assert_timing_summary(result, 'Indexed sprite loop (reset Y)', 138536)

    def test_sprite_saved_y_loop_and_wrapping_destinations(self):
        result = self.sprite_probe(saved_y=True)
        self.assert_timing_summary(result, 'Indexed sprite loop (saved Y)', 498557)

    def test_records_word_stores_decimal_pointers_nested_calls_and_deadlines(self):
        rom = self.require_rom('record masks')
        caller = self.checked_fixture('records_caller')
        leaf = self.checked_fixture('records_leaf')
        self.assertEqual(caller.offset + len(caller.code), leaf.offset)
        code = caller.code + leaf.code
        (self.path / 'records_fixture.h').write_text(
            fixture_address_defines(caller) +
            fixture_array('code', code) +
            fixture_array('mask_bytes', lorom_table(rom, 0x15, 0xa197, 8)))
        sources = self.call_chain_sources(
            ('records_caller', 'Caller'), ('records_leaf', 'Callee'), prefix='records_')
        result = self.check_timing('records', 'aot_records_timing_test.c', *sources)
        self.assert_timing_summary(result, 'Record writers', 424913)

    def test_buffer_flags_lookup_predicate_masks_and_deadlines(self):
        result = self.buffer_flags_probe(0x049082)
        self.assert_timing_summary(result, 'Buffer flags $049082', 519995)

    def test_buffer_flags_long_compare_hardware_guard(self):
        result = self.buffer_flags_probe(0x001fff)
        self.assert_timing_summary(result, 'Buffer flags $001FFF', 1)

    def test_buffer_flags_long_compare_bank_endpoint_guard(self):
        result = self.buffer_flags_probe(0x7effff)
        self.assert_timing_summary(result, 'Buffer flags $7EFFFF', 1)

    def test_buffer_flags_long_compare_last_safe_word(self):
        result = self.buffer_flags_probe(0x7efffe)
        self.assert_timing_summary(result, 'Buffer flags $7EFFFE', 1)

    def test_buffer_read_width_stack_predicate_and_deadlines(self):
        result = self.buffer_read_probe(0x7ec800)
        self.assert_timing_summary(result, 'Buffer read $7EC800', 740965)

    def test_buffer_read_hardware_boundary_yields_with_saved_x(self):
        result = self.buffer_read_probe(0x001ffe)
        self.assert_timing_summary(result, 'Buffer read $001FFE', 4)

    def test_buffer_read_bank_endpoint_yields_with_saved_x(self):
        result = self.buffer_read_probe(0x7efffe)
        self.assert_timing_summary(result, 'Buffer read $7EFFFE', 4)

    def test_buffer_index_words_flags_and_deadlines(self):
        result = self.buffer_index_probe(0x1f11)
        self.assert_timing_summary(result, 'Buffer index $1F11', 291524)

    def test_buffer_index_bank_endpoint_yields_before_word_read(self):
        result = self.buffer_index_probe(0xffff)
        self.assert_timing_summary(result, 'Buffer index $FFFF', 1)

    def test_restore_pointer_bytes_flags_and_deadlines(self):
        result = self.helper_probe('restore_pointer')
        self.assert_timing_summary(result, 'Helper $0DA6B1', 19073)

    def test_advance_row_carry_decimal_flags_and_deadlines(self):
        result = self.helper_probe('advance_row')
        self.assert_timing_summary(result, 'Helper $0DA97D', 146049)

    def test_frame_phase_indexed_adc_flags_and_deadlines(self):
        result = self.helper_probe('frame_phase')
        self.assert_timing_summary(result, 'Helper $15A055', 146050)

    def test_bank15_coordinate_caller_and_deadline_continuations(self):
        result = self.caller_probe(bank15=True)
        self.assert_timing_summary(result, 'Nested coordinate caller $15A023 -> $15A032', 27604)

    def test_nested_coordinate_caller_and_deadline_continuations(self):
        result = self.caller_probe(bank15=False)
        self.assert_timing_summary(result, 'Nested coordinate caller $13F1A7 -> $13F1C2', 27604)

    def caller_probe(self, *, bank15):
        if bank15:
            caller, callee, defines = 'caller15', 'coordinate15', ('BANK15_FIXTURE',)
        else:
            caller, callee, defines = 'caller', 'coordinate', ()
        self.checked_fixture(caller)
        sources = self.call_chain_sources((caller, 'Caller'), (callee, 'Callee'))
        return self.check_timing('caller', 'aot_caller_timing_test.c', *sources,
                                 defines=defines, fixture_headers=False)

    def check_coordinate_arithmetic(self, expected, *, bank15=False, narrow=False):
        result = self.coordinate_probe(bank15=bank15, narrow=narrow)
        self.assert_timing_summary(result, f'Coordinate {expected}', 23616, 'state/memory/flag/clock/deadline')

    def test_coordinate_word_arithmetic_widths_flags_and_deadlines(self):
        self.check_coordinate_arithmetic('$13F1C2 ROM M1-M0-M1')

    def test_bank15_coordinate_word_arithmetic_widths_flags_and_deadlines(self):
        self.check_coordinate_arithmetic('$15A032 ROM M1-M0-M1', bank15=True)

    def test_bank15_coordinate_word_endpoints_and_unsafe_contexts_yield(self):
        self.coordinate_guards(bank15=True, entry='$15A032')

    def test_coordinate_byte_arithmetic_flags_and_deadlines(self):
        self.check_coordinate_arithmetic('$13F1C2 synthetic M1', narrow=True)

    def test_coordinate_word_endpoints_and_unsafe_contexts_yield(self):
        self.coordinate_guards(bank15=False, entry='$13F1C2')

    def coordinate_guards(self, *, bank15, entry):
        read, store = 'f9 1a 00', '99 00 00'
        # Expected fallback offsets are independent of the instruction search.
        # None means no fallback, while 0 means fallback at entry.
        cases = (
            ('read-bank-end', read, 0xffff, 10, (0x7e, 0x7f), 0),
            ('store-bank-end', store, 0xffff, 13, (0x7e, 0x7f), 0),
            ('read-hardware', read, 0x1fff, 10, (0, 0x80), 0),
            ('store-hardware', store, 0x1f00, 13, (0, 0x80), 0xff),
            ('store-last-safe', store, 0x1ffe, None, (0, 0x80, 0x7e, 0x7f), 0),
            ('unsafe-data-bank', store, 0, 0, (0x40, 0xc0), 0),
        )
        # Keep the expected instruction operands and bank lists independent of fixture generation.
        expected = (
            ('read=$FFFF store=$0000 Y=$00 DB=7E,7F', 16),
            ('read=$001A store=$FFFF Y=$00 DB=7E,7F', 16),
            ('read=$1FFF store=$0000 Y=$00 DB=00,80', 16),
            ('read=$001A store=$1F00 Y=$FF DB=00,80', 16),
            ('read=$001A store=$1FFE Y=$00 DB=00,80,7E,7F', 32),
            ('read=$001A store=$0000 Y=$00 DB=40,C0', 16),
        )
        for (name, *guard), (label, count) in zip(cases, expected, strict=True):
            with self.subTest(fixture=name):
                result = self.coordinate_probe(guard=guard, bank15=bank15)
                self.assert_timing_summary(result, f'Coordinate {entry} {label}', count, 'safe-fallback/last-safe')

    def coordinate_probe(self, narrow=False, guard=None, bank15=False):
        fixture = 'coordinate15' if bank15 else 'coordinate'
        spec = self.checked_fixture(fixture)
        if narrow:
            # Replace REP and SEP with two SEC instructions each to retain M1.
            spec = spec.with_instruction_replaced(b'\xc2\x20', b'\x38\x38')
            spec = spec.with_instruction_replaced(b'\xe2\x20', b'\x38\x38')
        code = spec.code
        if guard:
            instruction, address, fallback, dbs, y = guard
            pc = 0 if fallback is None else spec.pc + fallback
            code = spec.relocate_operand(instruction, address)
            (self.path / 'coordinate_guard_fixture.h').write_text(
                f'#define EXPECTED_GUARD_PC {pc}\n#define GUARD_Y {y}\n' +
                fixture_array('guard_dbs', dbs, element_type='const unsigned') +
                fixture_array('code', code, element_type='uint8_t'))
        defines = []
        if guard:
            defines.append('COORDINATE_OVERRIDE')
        if narrow:
            defines.append('NARROW_FIXTURE')
        if bank15:
            defines.append('BANK15_FIXTURE')
        return self.check_leaf_timing('coordinate', 'aot_coordinate_timing_test.c',
                                      fixture=fixture, code=code, defines=defines)

    def test_palette_write_events_match_with_legacy_counterexample(self):
        """Total-clock equality must not hide different hardware event times."""
        result = self.palette_probe()
        self.assertEqual(
            result.stdout,
            'write $002121=23 interpreter=16 candidate_AOT=46 delta=30\n'
            'write $002122=34 interpreter=62 candidate_AOT=92 delta=30\n'
            'write $002122=12 interpreter=108 candidate_AOT=138 delta=30\n'
            'equal final master clock=180\n'
            'Palette event qualification: 412 exact-event cases; '
            'legacy negative control retains 72 scanline crossings\n')
        print(result.stdout, end='')

    def test_real_palette_loops_and_complete_deadline_sweeps(self):
        rom = self.require_rom('the two palette tables')
        # Before sweeping deadlines, the C harness varies speed, mirror, bank, pattern and DP.
        non_deadline_cases = 2 * 2 * 6 * 3 * 2
        # docs/aot-palette.md records extra cutoff cases for the page-crossing relocation.
        sweeps = (
            ('palette80', 0x9494, 80, None, 15959),
            ('palette80', 0x9494, 80, 0xa0f0, 16031),
            ('palette30', 0xef57, 30, None, 6067),
        )
        for fixture, base, count, relocated_base, cases in sweeps:
            with self.subTest(fixture=fixture, relocated_base=relocated_base):
                spec = self.checked_fixture(fixture)
                table = spec.preceding_table(rom, base)
                self.assertEqual(table.index(0), count)
                label = ''
                if relocated_base is not None:
                    spec = relocate_palette_reads(spec, base, count, relocated_base)
                    base = relocated_base
                    label = 'Relocated page-crossing fixture: '
                header = self.path / 'palette_loop_fixture.h'
                header.write_text(palette_loop_header(spec, base, count, table))
                result = self.palette_probe(fixture, code_override=spec.code)
                cutoffs = cases - non_deadline_cases
                self.assertEqual(
                    result.stdout,
                    f'Palette loop ${spec.bank:02X}{spec.pc:04X}: '
                    f'{cases} exact-state/event cases; {count} colors; '
                    f'full-loop cutoffs={cutoffs}\n')
                print(label + result.stdout, end='')
