"""Instruction fixtures, LoROM table reads and relocations for AOT bus timing tests."""
from typing import NamedTuple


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


def relocate_palette_reads(spec, base, count, relocated_base):
    """Move the three LDA abs,X reads together, keeping each table's relative address."""
    # The zero-terminated index table precedes two arrays of color bytes.
    for offset in (0, count + 1, 2 * count + 1):
        original = b'\xbd' + (base + offset).to_bytes(2, 'little')
        relocated = b'\xbd' + (relocated_base + offset).to_bytes(2, 'little')
        spec = spec.with_instruction_replaced(original, relocated)
    return spec


# Synthetic instruction fixtures, also verified against the user's ROM
# when available. Nothing is copied into a prepared game image.
INDEXED_CODE = bytes.fromhex("""
    bc e5 0d b9 28 f8 85 00 ac d9 13 c0 0a d0 07 ac
    e8 1d c0 01 d0 11 ad d6 0d 4a 4a a8 b9 11 1f a8
    b9 75 f8 25 00 f0 02 a9 01 60
""")
POINTER_CODE = bytes.fromhex('a7 8a a6 8a e8 d0 05 a2 00 80 e6 8c 86 8a 60')
PALETTE_CODE = bytes.fromhex('a9 23 8d 21 21 a9 34 8d 22 21 a9 12 8d 22 21 60')
SPRITE_Y_CODE = bytes.fromhex("""
    5a 20 a7 f1 7a a2 19 a5 00 18 7d dd f0 85 0e a5
    01 7d f5 f0 d0 39 a5 02 18 7d 0d f1 85 0f a5 03
    69 00 d0 2b a5 0e c9 f0 b0 25 99 00 03 a5 0f 99
    01 03 bd c5 f0 99 02 03 bd 25 f1 09 30 99 03 03
    5a 98 4a 4a a8 a9 02 99 60 04 7a c8 c8 c8 c8 ca
    10 b5 ae de 0d 60
""")
SPRITE_CODE = bytes.fromhex("""
    20 a7 f1 a0 00 a2 1f a5 00 18 7d ef ef 85 0e a5
    01 7d 0f f0 d0 39 a5 02 18 7d 2f f0 85 0f a5 03
    69 00 d0 2b a5 0e c9 f0 b0 25 99 00 03 a5 0f 99
    01 03 bd cf ef 99 02 03 bd 4f f0 09 30 99 03 03
    5a 98 4a 4a a8 a9 02 99 60 04 7a c8 c8 c8 c8 ca
    10 b5 ae de 0d 60
""")

COORDINATE_CODE = bytes.fromhex('bd 65 0e eb bd 35 0e c2 20 38 f9 1a 00 99 00 00 e2 20 60')
CALLER15_CODE = bytes.fromhex('8a 18 69 10 aa a0 02 20 32 a0 ae de 0d a0 00') + COORDINATE_CODE
CALLER_CODE = bytes.fromhex(
    '8a 18 69 10 aa a0 02 20 c2 f1 ae de 0d a5 02 38 fd 55 0e 85 02 b0 02 c6 03 a0 00') + COORDINATE_CODE

RECORDS_CALLER_CODE = bytes.fromhex("""
    ad b7 06 29 07 a8 ad b7 06 4a 4a 4a aa bf 20 18
    7f 39 97 a1 f0 04 20 5b a2 60 af dd ff 7f c9 22
    d0 01 60 a9 22 8f dd ff 7f c2 30 af 7b 83 7f aa
    18 69 06 00 8f 7b 83 7f a9 50 7c 9f 7d 83 7f a9
    00 01 9f 7f 83 7f a9 fe 38 9f 81 83 7f af 7b 83
    7f aa 18 69 06 00 8f 7b 83 7f a9 50 7d 9f 7d 83
    7f a9 00 01 9f 7f 83 7f a9 fe 38 9f 81 83 7f af
    7b 83 7f aa 18 69 06 00 8f 7b 83 7f a9 50 9c 9f
    7d 83 7f a9 00 01 9f 7f 83 7f a9 fe 38 9f 81 83
    7f af 7b 83 7f aa 18 69 06 00 8f 7b 83 7f a9 50
    9d 9f 7d 83 7f a9 00 01 9f 7f 83 7f a9 fe 38 9f
    81 83 7f e2 30 a9 ff 9f 83 83 7f 60
""")
RECORDS_LEAF_CODE = bytes.fromhex("""
    af dd ff 7f c9 33 d0 01 60 a9 33 8f dd ff 7f c2
    30 af 7b 83 7f aa 18 69 06 00 8f 7b 83 7f a9 50
    7c 9f 7d 83 7f a9 00 01 9f 7f 83 7f a9 38 38 9f
    81 83 7f af 7b 83 7f aa 18 69 06 00 8f 7b 83 7f
    a9 50 7d 9f 7d 83 7f a9 00 01 9f 7f 83 7f a9 39
    38 9f 81 83 7f af 7b 83 7f aa 18 69 06 00 8f 7b
    83 7f a9 50 9c 9f 7d 83 7f a9 00 01 9f 7f 83 7f
    a9 48 38 9f 81 83 7f af 7b 83 7f aa 18 69 06 00
    8f 7b 83 7f a9 50 9d 9f 7d 83 7f a9 00 01 9f 7f
    83 7f a9 49 38 9f 81 83 7f e2 30 a9 ff 9f 83 83
    7f 60
""")

BUFFER_FLAGS_CODE = bytes.fromhex("""
    c2 30 a6 08 bf 00 d0 7e 29 ff 00 e2 30 85 08 a2
    09 bf 78 90 04 c9 ff f0 0c c5 08 f0 32 da fa e2
    20 ca 10 ed 60 c2 20 da ad b3 0d 29 ff 00 aa bd
    11 1f 29 ff 00 d0 e7 ae d6 0d bd 19 1f cf 82 90
    04 d0 db bd 17 1f cf 84 90 04 d0 d2 fa e2 20 bd
    06 a1 05 07 85 07 60
""")

BUFFER_READ_CODE = bytes.fromhex("""
    a5 04 c9 00 08 b0 18 c2 30 da a6 04 bf 00 c8 7e
    fa 29 ff 00 f0 09 c9 87 00 b0 04 e2 30 18 60 e2
    30 38 60
""")

BUFFER_INDEX_CODE = bytes.fromhex("""
    a5 00 29 0f 00 85 04 a5 00 29 10 00 0a 0a 0a 0a
    65 04 85 04 a5 02 0a 0a 0a 0a 29 ff 00 65 04 85
    04 a5 02 29 10 00 f0 08 a5 04 18 69 00 02 85 04
    bd 11 1f 29 ff 00 f0 08 a5 04 18 69 00 04 85 04
    60
""")


COPY_FIXTURE = Fixture(0x0d, 0xa6ba, bytes.fromhex(
    'a5 04 85 6b 85 6e a5 05 85 6c 85 6f ad 28 19 8d a1 1b 60'))

# The same entry point may host different synthetic instruction sequences.
FIXTURES = {
    'pointer': Fixture(0x00, 0xb983, POINTER_CODE, x=0),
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
    'palette80': Fixture(0x16, 0x9585, bytes.fromhex(
        'a2 00 bd 94 94 f0 12 8d 21 21 bd 35 95 8d 22 21 bd e5 94 8d 22 21 e8 80 e9 60')),
    'palette30': Fixture(0x13, 0xefb2, bytes.fromhex(
        'a2 00 bd 57 ef f0 12 8d 21 21 bd 94 ef 8d 22 21 bd 76 ef 8d 22 21 e8 80 e9 ae de 0d 60')),
    'restore_pointer': Fixture(0x0d, 0xa6b1, bytes.fromhex('a5 6b 85 04 a5 6c 85 05 60')),
    'advance_row': Fixture(0x0d, 0xa97d, bytes.fromhex(
        'a5 57 18 69 10 85 57 a8 90 0a a5 6c 69 00 85 6c 85 6f 85 05 60')),
    'frame_phase': Fixture(0x15, 0xa055, bytes.fromhex('a5 13 18 7d 45 a0 60')),
    'clear': Fixture(0x16, 0x9f2b, bytes.fromhex(
        'ad 11 1f c9 06 f0 0b a2 07 a9 00 9f a0 ff 7f ca 10 f7 60')),
    'copy': COPY_FIXTURE,
    'copy_mmio': COPY_FIXTURE._replace(code=COPY_FIXTURE.relocate_operand('8d a1 1b', 0x2100)),
}


HELPER_MAX_DP_OFFSET = {
    'restore_pointer': 0x6c,
    'advance_row': 0x6f,
    'frame_phase': 0x13,
}
