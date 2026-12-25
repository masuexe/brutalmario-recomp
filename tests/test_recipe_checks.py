"""Check historical input guards with and without Python optimization."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import wave

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import corridor_checks as corridor
from recipe_checks import write_recipe, write_report
from restore_star_world_1 import sha


class RecipeTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def test_optimized_preparation_does_not_publish_bad_input(self):
        parent = 'demo11-native-product-r6'
        rom = self.root / 'local/restoration' / parent / 'rom.sfc'
        rom.parent.mkdir(parents=True)
        rom.write_bytes(bytes(680000))
        cfg = {'id': parent, 'output': {'sha256': sha(rom.read_bytes())},
               'native_sprite_gap': {'extra_patches': [
                   {'offset': 679720, 'after': '00' * 32},
                   {'offset': 679752, 'after': '0100' + 'ffff' * 15}]}}
        write_recipe(self.root, cfg)
        command = ('from pathlib import Path; import prepare_corridor_192 as tool; '
                   'tool.ROOT = Path.cwd(); tool.prepare()')
        for flags in ('-B', '-OB'):
            result = subprocess.run([sys.executable, flags, '-c',
                                     f'import sys; sys.path.insert(0, {str(ROOT / "tools")!r}); ' + command],
                                    cwd=self.root, capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('r6 parent ROM differs', result.stderr)
            self.assertFalse((self.root / 'config/restorations/demo11-native-product-r7.json').exists())

    def test_outputs_accept_exact_repeats_only(self):
        for publish, path in ((lambda data: write_recipe(self.root, data),
                               self.root / 'config/restorations/item.json'),
                              (lambda data: write_report(self.root / 'report.json', data),
                               self.root / 'report.json')):
            publish({'id': 'item'})
            initial = path.read_bytes()
            publish({'id': 'item'})
            with self.assertRaises(ValueError):
                publish({'id': 'item', 'changed': True})
            self.assertEqual(path.read_bytes(), initial)

    def test_corridor_rejects_missing_checkpoints_wrong_size_and_stale_receipts(self):
        pairs = [('new', 'old')]
        script = b'dump a\ndump b\nquit\n'
        for name, revision in (('new', 10), ('old', 9)):
            directory = self.root / name
            directory.mkdir()
            (directory / 'input.script').write_bytes(b'turbo on\n' + script)
            target = f'demo11-native-product-r{revision}'
            cfg = json.loads((ROOT / 'config/restorations' / (target + '.json')).read_text())
            receipt = dict(stage='native', target=target, rom_sha256=cfg['output']['sha256'],
                           interpreter_only_requested=False, audio_diagnostics=False, route_sha256=sha(script))
            (directory / 'receipt.json').write_text(json.dumps(receipt))
            (directory / 'run.log').write_text('exit: script quit after 2 frames')
            for tag in ('a', 'b'):
                for suffix in corridor.STATE:
                    (directory / f'{tag}.{suffix}').write_bytes(bytes(corridor.SIZES[suffix]))
        self.assertEqual(corridor.unchanged(self.root, pairs, 10), 10)
        new = self.root / 'new'
        path = new / 'receipt.json'
        good = json.loads(path.read_text())
        for field, wrong in [('target', 'demo11-native-product-r9'), ('rom_sha256', 'different'),
                             ('interpreter_only_requested', True), ('audio_diagnostics', True)]:
            path.write_text(json.dumps({**good, field: wrong}))
            with self.assertRaises(ValueError):
                corridor.unchanged(self.root, pairs, 10)
        path.write_text(json.dumps({**good, 'audio_diagnostics': True}))
        (new / 'input.script').write_bytes(script)
        corridor.check_audio(new, 10, self.root / 'old')
        (new / 'input.script').write_bytes(b'turbo on\n' + script)
        with self.assertRaisesRegex(ValueError, 'input differs'):
            corridor.check_audio(new, 10, self.root / 'old')
        path.write_text(json.dumps(good))
        for name in ('old', 'new'):
            (self.root / name / 'a.fb.bgrx').write_bytes(b'')
        with self.assertRaisesRegex(ValueError, 'size'):
            corridor.unchanged(self.root, pairs, 10)
        for name in ('old', 'new'):
            (self.root / name / 'b.wram.bin').unlink()
        with self.assertRaisesRegex(ValueError, 'missing .*b'):
            corridor.unchanged(self.root, pairs, 10)
        (self.root / 'new/input.script').write_bytes(b'turbo on\ndump a\n')
        with self.assertRaisesRegex(ValueError, 'input differs'):
            corridor.unchanged(self.root, pairs, 10)

    def test_wave_duration_counts_frames_across_channels(self):
        path = self.root / 'silence.wav'
        for channels in (1, 2):
            with wave.open(str(path), 'wb') as file:
                file.setparams((channels, 2, 8000, 0, 'NONE', ''))
                file.writeframes(bytes(2 * channels * 12000))
            self.assertEqual(corridor.wav_rms(path), (0.0, 0.0, 1.5))
