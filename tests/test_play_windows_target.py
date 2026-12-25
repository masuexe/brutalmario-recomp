#!/usr/bin/env python3
"""Review gates for the Windows launcher that mirrors the Linux cheat switches."""
from contextlib import redirect_stdout
import io
import json
import sys
import tempfile
from unittest.mock import patch
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import host_launch
import play_windows_target as windows


class WindowsLauncherTests(unittest.TestCase):
    def test_historical_target_keeps_fixed_waits_by_default(self):
        with tempfile.TemporaryDirectory() as tmp:
            script = Path(tmp) / 'practice.script'
            argv = ['windows', '--room', '0x151', '--emit', str(script)]
            with patch.object(sys, 'argv', argv), redirect_stdout(io.StringIO()):
                windows.main()
            self.assertEqual(script.read_text(), windows.build_script(room=0x151))

    def test_active_launch_checks_image_before_moving_save(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        target = windows.ACTIVE_PRODUCT
        rom = root / 'local/restoration' / target / 'rom.sfc'
        rom.parent.mkdir(parents=True)
        rom.write_bytes(b'rom')
        config = root / 'config/restorations' / (target + '.json')
        config.parent.mkdir(parents=True)
        config.write_text(json.dumps({'output': {'sha256': windows.sha256(rom.read_bytes())}}))
        play = root / 'session'
        save = play / 'saves/save.srm'
        save.parent.mkdir(parents=True)
        save.write_bytes(b'original')
        source = root / 'host.exe'
        source.write_bytes(b'other')
        argv = ['windows', '--target', target, '--exe', str(source), '--play-dir', str(play),
                '--complete-all', '--room', '0xff']
        receipt = {'binary_sha256': windows.sha256(b'current')}
        with patch.object(windows, 'ROOT', root), patch.object(sys, 'argv', argv), \
             patch.object(windows.native_build, 'verify_binary', return_value=receipt) as verify, \
             patch.object(windows, 'pack_environment', return_value={}), \
             patch.object(host_launch.sys, 'platform', 'win32'), redirect_stdout(io.StringIO()), \
             patch.object(windows.subprocess, 'run') as child:
            with self.assertRaisesRegex(SystemExit, 'differs'):
                windows.main()
            verify.assert_called_once_with(target, root / 'local/build-windows' / target /
                                           (windows.RESTORATIONS[target]['binary'] + '.exe'), windows=True)
            source.write_bytes(b'current')
            argv.append('--dry-run')
            self.assertEqual(windows.main(), 0)
            child.assert_not_called()
            self.assertEqual(save.read_bytes(), b'original')
            argv.pop()

            def check_launch(command, **kwargs):
                exe = Path(command[0])
                self.assertEqual(exe.parent, play)
                self.assertEqual(exe.read_bytes(), source.read_bytes())
                self.assertFalse(save.exists())
                self.assertEqual(save.with_name('save.srm.before-cheat').read_bytes(), b'original')
                return windows.subprocess.CompletedProcess(command, 0)

            child.side_effect = check_launch
            self.assertEqual(windows.main(), 0)
            child.assert_called_once()
            self.assertFalse(list(play.glob('*.exe')))

    def test_r52_retains_verified_windows_build_and_save_backup_after_r53_promotion(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        target = 'demo11-native-product-r52'
        rom = root / 'local/restoration' / target / 'rom.sfc'
        rom.parent.mkdir(parents=True)
        rom.write_bytes(b'rom')
        config = root / 'config/restorations' / (target + '.json')
        config.parent.mkdir(parents=True)
        config.write_text(json.dumps({
            'output': {'sha256': windows.sha256(rom.read_bytes())},
            'native_enhancements': True,
        }))
        play = root / 'session'
        save = play / 'saves/save.srm'
        save.parent.mkdir(parents=True)
        save.write_bytes(b'original')
        source = root / 'r52.exe'
        source.write_bytes(b'r52-build')
        argv = ['windows', '--target', target, '--exe', str(source), '--play-dir', str(play),
                '--complete-all', '--room', '0xff']
        receipt = {'binary_sha256': windows.sha256(b'r52-build')}
        with patch.object(windows, 'ROOT', root), patch.object(sys, 'argv', argv), \
             patch.object(windows.native_build, 'verify_binary', return_value=receipt) as verify, \
             patch.object(windows, 'pack_environment', return_value={}), \
             patch.object(host_launch.sys, 'platform', 'win32'), redirect_stdout(io.StringIO()), \
             patch.object(windows.subprocess, 'run') as child:
            child.return_value = windows.subprocess.CompletedProcess([], 0)
            self.assertEqual(windows.main(), 0)
            verify.assert_called_once_with(
                target,
                root / 'local/build-windows' / target / (windows.RESTORATIONS[target]['binary'] + '.exe'),
                windows=True,
            )
            self.assertFalse(save.exists())
            self.assertEqual(save.with_name('save.srm.before-cheat').read_bytes(), b'original')
            self.assertIn('until16 010b == 014d', (play / 'cheat.script').read_text())

    def test_music_slot_is_added_by_the_launcher(self):
        text = windows.add_music(windows.build_script(), 0xA5)
        self.assertIn('forcepoke 0dda a5', text)
        self.assertIn('forcepoke 1dfb a5', text)
        self.assertTrue(text.endswith('turbo off\n'))

    def test_digest_rewrite_requires_a_known_binary(self):
        unknown = Path(self.enterContext(tempfile.TemporaryDirectory())) / 'not-a-binary.bin'
        unknown.write_bytes(b'not an executable')
        with self.assertRaises(SystemExit):
            windows.rewrite_identity(unknown, windows.SHIPPED_ROM_SHA,
                                     '4ee6d47e0f3a6bfb5395d7531f683ab8aaedf6b29de15ab877341adbd0b71e8b',
                                     unknown.with_name('unused.exe'))

    def test_digest_rewrite_replaces_every_site(self):
        source = ROOT / 'local/release/product-r14-event30-v2/bin/BrutalMario.exe'
        if not source.is_file():
            self.skipTest('the shipped Windows bundle is absent')
        target = Path(self.enterContext(tempfile.TemporaryDirectory())) / 'rewrite-check.exe'
        identity = windows.rewrite_identity(
            source, windows.SHIPPED_ROM_SHA,
            '4ee6d47e0f3a6bfb5395d7531f683ab8aaedf6b29de15ab877341adbd0b71e8b', target)
        self.assertEqual(identity['binary_digest_sites'], 2)
        self.assertEqual(identity['ascii_digest_sites'], 1)
        data = target.read_bytes()
        self.assertNotIn(windows.SHIPPED_ROM_SHA.encode('ascii'), data)
        self.assertIn(b'4ee6d47e0f3a6bfb5395d7531f683ab8aaedf6b29de15ab877341adbd0b71e8b', data)


if __name__ == '__main__':
    unittest.main()
