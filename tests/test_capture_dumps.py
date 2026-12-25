"""Qualification must reject incomplete controls as well as changed candidates."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import capture_dumps as dumps
import mazo_capture_checks as mazo
from qualify_seven_ending import samples


class DumpTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.old, self.new = self.root / 'old', self.root / 'new'
        self.old.mkdir()
        self.new.mkdir()

    def fill(self, tag):
        for suffix, size in dumps.SUFFIXES.items():
            for directory in self.old, self.new:
                (directory / f'{tag}.{suffix}').write_bytes(bytes(size or 2))

    def test_script_controls_coverage_even_when_both_sides_agree(self):
        script = b'dump start\ndump end\n'
        for tag in (None, 'start', 'extra'):
            if tag:
                self.fill(tag)
            with self.assertRaisesRegex(ValueError, 'missing .*end'):
                dumps.compare_dumps(self.old, self.new, script)
        self.fill('end')
        with self.assertRaisesRegex(ValueError, 'extra .*extra'):
            dumps.compare_dumps(self.old, self.new, script)
        (self.old / 'input.script').write_bytes(script)
        with self.assertRaisesRegex(ValueError, 'extra .*extra'):
            samples(self.old)

    def test_complete_report_order_and_hashes(self):
        script = b'dump z # last alphabetically\n# dump ignored\ndump a.1\n'
        self.fill('z')
        self.fill('a.1')
        rows = dumps.compare_dumps(self.old, self.new, script)
        self.assertEqual(len(rows), 20)
        self.assertEqual(rows[0], dict(file='a.1.wram.bin', size=131072,
                                       sha256=hashlib.sha256(bytes(131072)).hexdigest()))
        self.assertEqual(rows[-1]['file'], 'z.dma.tsv')
        self.assertEqual(dumps.unchanged_route('route', self.old, self.new, script),
                         [dict(route='route', file=r['file'], sha256=r['sha256']) for r in rows])

    def test_corrupt_or_missing_outputs_fail(self):
        for suffix, left, right in [('wram.bin', b'x', b'x'), ('apu.tsv', b'', b''),
                                    ('regs.json', b'{}', b'[]'), ('vram.bin', None, None)]:
            with self.subTest(suffix=suffix):
                self.fill('x')
                for directory, data in ((self.old, left), (self.new, right)):
                    path = directory / ('x.' + suffix)
                    if data is None:
                        path.unlink()
                    else:
                        path.write_bytes(data)
                with self.assertRaises((ValueError, FileNotFoundError)):
                    dumps.compare_dumps(self.old, self.new, b'dump x')

    def test_invalid_script_cannot_give_empty_success(self):
        for script in [b'quit', b'dump x\ndump x', b'dump ../x', b'dump x y']:
            with self.assertRaises(ValueError):
                dumps.compare_dumps(self.old, self.new, script)

    def test_preserved_routes(self):
        self.assertEqual([(name, len(dumps.dump_tags((ROOT / script).read_bytes())))
                          for name, script in dumps.PRESERVED_ROUTES],
                         [('star1', 3), ('boss', 39), ('lifts', 17),
                          ('0d8', 6), ('0e2', 6), ('0e3', 6), ('0e4', 6)])

    def test_entry_requires_matching_receipt_and_executing_module(self):
        self.enterContext(patch.object(mazo, 'ROOT', self.root))
        module = {'kind': 'immutable-mazo-entry', 'packs': [{'address': 'A28000'}]}
        self.enterContext(patch.dict(mazo.RESTORATIONS, target={'binary': 'game'}))
        host = hashlib.sha256(b'host').hexdigest()
        self.enterContext(patch.object(mazo, 'identity', return_value=module))
        build = dict(rom_sha256='rom', binary_sha256=host, native_content=module,
                     analysis={}, runtime_patches={})
        receipt = dict(build, target='target', stage='native', host_binary_sha256=host,
                       route_sha256=hashlib.sha256(b'quit').hexdigest())
        for path, data in [('config/restorations/target.json', {'output': {'sha256': 'rom'}}),
                           ('local/build/target/m1-build.json', build), ('new/receipt.json', receipt)]:
            (self.root / path).parent.mkdir(parents=True, exist_ok=True)
            (self.root / path).write_text(json.dumps(data))
        binary = self.root / 'local/build/target/game'
        binary.write_bytes(b'host')
        program = self.new / 'program-manifest.json'
        program.write_text('{"nodes":{"018000:0":{}}}')
        (self.root / 'route').write_bytes(b'quit')
        (self.new / 'input.script').write_bytes(b'turbo on\nquit')
        log = '[native-seven] bank=A2 resolutions=2 executed_page_instructions=1\nexit: script quit after'
        args = self.new, 'target', 'route'
        (self.new / 'run.log').write_text(log)
        self.assertEqual(mazo.entry_execution(*args), (2, 1))
        for invalid in (log + ' TIMEOUT', log + '[native-seven] rejected:', log.replace('=1', '=0')):
            (self.new / 'run.log').write_text(invalid)
            with self.assertRaises(ValueError):
                mazo.entry_execution(*args)
        (self.new / 'run.log').write_text(log)
        binary.write_bytes(b'wrong')
        with self.assertRaisesRegex(ValueError, 'binary differs'):
            mazo.entry_execution(*args)
        binary.write_bytes(b'host')
        for address in ('A28000', '228000'):
            program.write_text(json.dumps({'nodes': {address + ':0': {}}}))
            with self.assertRaisesRegex(ValueError, 'split bank'):
                mazo.entry_execution(*args)
        program.write_text('{"nodes":{"018000:0":{}}}')
        receipt['route_sha256'] = 'different'
        (self.new / 'receipt.json').write_text(json.dumps(receipt))
        with self.assertRaisesRegex(ValueError, 'route differs'):
            mazo.entry_execution(*args)

    def test_donor_requires_original_script_manifest_and_binaries(self):
        self.enterContext(patch.object(mazo, 'ROOT', self.root))
        manifest = self.root / 'config/mazo-donor.json'
        manifest.parent.mkdir()
        manifest.write_text(json.dumps({'output': {'sha256': mazo.DONOR_ROM}}))
        receipt = dict(rom_sha256=mazo.DONOR_ROM, diagnostic_core_override=None,
                       reference_core_options='snes9x_echo_buffer_hack=enabled')
        (self.old / 'run.log').write_text('script quit [wav closed: ok]')
        (self.root / 'route').write_bytes(b'quit')
        for key, path in [('script', self.old / 'input.script'),
                          ('frontend', self.root / 'local/build/snesref/snesref'),
                          ('core', self.root / 'local/upstream/snes9x/libretro/snes9x_libretro.so')]:
            path.parent.mkdir(parents=True, exist_ok=True)
            data = b'quit' if key == 'script' else key.encode()
            path.write_bytes(data)
            receipt[key + '_sha256'] = hashlib.sha256(data).hexdigest()
        (self.old / 'receipt.json').write_text(json.dumps(receipt))
        self.assertEqual(mazo.donor_capture(self.old, 'route'), receipt)
        for bad in (self.root / 'local/upstream/snes9x/libretro/snes9x_libretro.so',
                    self.root / 'local/build/snesref/snesref', self.old / 'input.script', manifest):
            original = bad.read_bytes()
            bad.write_bytes(b'{"output":{"sha256":"wrong"}}')
            with self.assertRaises(ValueError):
                mazo.donor_capture(self.old, 'route')
            bad.write_bytes(original)
