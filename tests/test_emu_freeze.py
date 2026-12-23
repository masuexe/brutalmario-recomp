"""Exercise the freeze checks without a ROM or reference emulator."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import qualify_emu_freeze as freeze
from sprite_replay import outputs


class FreezeEvidenceTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.identity = dict(core_sha256='core', reference_core_options=freeze.CORE_OPTIONS)
        self.directory = self.root / 'room085-shared'

    def record(self, *, fine=False):
        name = freeze.FINE if fine else self.directory.name
        directory = self.root / name
        directory.mkdir()
        path = ROOT / 'recomp/inputs' / (name + '.script')
        script = path.read_bytes()
        (directory / 'input.script').write_bytes(script)
        frames = [2108, 3613, *range(3643, 3874, 10)] if fine else [2108, 3613, 3783, 3883]
        log = [f'core option {freeze.CORE_OPTIONS} (default disabled)']
        for frame, tag in zip(frames, freeze.dump_tags(script), strict=True):
            data = bytearray(131072)
            if frame >= 3663:
                data[0x100], data[0x10B] = 0x12, 0xBB if fine else 0x85
                data[0x13:0x15] = (62981).to_bytes(2, 'little')
            (directory / (tag + '.wram.bin')).write_bytes(data)
            log.append(f'script f={frame} dump {tag} fb=256x224')
        log.append(f'script f={frames[-1]} quit')
        (directory / 'run.log').write_text('\n'.join(log) + '\n')
        receipt = freeze.fixture(freeze.HOST, self.identity, path, script)
        receipt['outputs'] = outputs(directory, script)
        (directory / 'receipt.json').write_text(json.dumps(receipt))
        return directory

    def test_check_never_recaptures_missing_evidence(self):
        self.record()
        (self.directory / 'r2.wram.bin').unlink()
        with patch.object(freeze, 'capture') as run, self.assertRaises(FileNotFoundError):
            freeze.measure(self.root, '085', self.identity)
        run.assert_not_called()

    def test_changed_core_and_options_reject_reuse(self):
        self.record()
        self.assertEqual(freeze.measure(self.root, '085', self.identity)['counter'], 62981)
        for key in self.identity:
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, 'receipt differs'):
                freeze.measure(self.root, '085', dict(self.identity, **{key: 'other'}))

    def test_second_sample_must_still_be_in_the_room_and_mode(self):
        self.record()
        path = self.directory / 'r2.wram.bin'
        original = path.read_bytes()
        for address, error in [(0x10B, 'wrong room'), (0x100, 'mode'), (0x13, 'counter changed')]:
            data = bytearray(original)
            data[address] ^= 1
            path.write_bytes(data)
            with self.subTest(address=address), self.assertRaisesRegex(ValueError, error):
                freeze.samples(self.directory, '085', ['map', 'castle_idle', 'r1', 'r2'], fine=False)

    def test_same_emulator_frame_or_missing_core_option_fails(self):
        self.record()
        path = self.directory / 'run.log'
        log = path.read_text()
        for bad in (log.replace('3883', '3783'), log.replace('enabled', 'disabled')):
            path.write_text(bad)
            with self.assertRaises(ValueError):
                freeze.samples(self.directory, '085', ['map', 'castle_idle', 'r1', 'r2'], fine=False)

    def test_fine_probe_checks_middle_samples_after_loading(self):
        directory = self.record(fine=True)
        entry = freeze.measure(self.root, '0BB', self.identity, fine=True)
        self.assertEqual(entry['tags'], [f'f{n}' for n in range(160, 371, 10)])
        path = directory / 'f240.wram.bin'
        data = bytearray(path.read_bytes())
        data[0x14] ^= 1
        path.write_bytes(data)
        with self.assertRaisesRegex(ValueError, 'counter changed'):
            freeze.samples(directory, '0BB', ['map', 'castle_idle', *freeze.FINE_TAGS], fine=True)

    def test_stale_report_is_rejected(self):
        (self.root / 'report.json').write_text('{"rooms": {}}')
        with patch.object(freeze, 'qualify', return_value={'rooms': {'085': {}}}):
            with self.assertRaisesRegex(ValueError, 'saved report differs'):
                freeze.check(self.root)
