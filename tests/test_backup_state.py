"""Snapshots must preserve distinct player profiles without changing live saves."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import backup_state as backup


class BackupStateTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.enterContext(patch.object(backup, 'ROOT', self.root))
        self.enterContext(patch.object(backup.time, 'strftime', return_value='fixed'))
        self.dest = self.root / 'local/backups/test-fixed'
        self.files = {
            'saves/save.srm': b'root',
            'local/build/old/saves/save.srm': b'old',
            'local/build/old/saves/save.srm.bak': b'backup',
            'local/build-windows/old/saves/save.srm': b'windows',
            'local/play/a/practice/b/saves/save.srm.before-cheat.1': b'practice',
        }
        for name, data in self.files.items():
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        (self.root / 'local/play/settings.ini').write_text('settings')

    def snapshot(self, *args):
        with patch.object(sys, 'argv', ['backup_state.py', '--label', 'test', *args]):
            backup.main()
        records = json.loads((self.dest / 'manifest.json').read_text())['profiles']
        self.assertEqual(records.keys(), self.files.keys())
        for name, data in self.files.items():
            record = records[name]
            self.assertEqual(record['sha256'], hashlib.sha256(data).hexdigest())
            self.assertEqual(record['bytes'], len(data))
            self.assertEqual((self.dest / record['path']).read_bytes(), data)
            self.assertEqual((self.root / name).read_bytes(), data)
            self.assertFalse((self.dest / record['path']).samefile(self.root / name))

    def test_saves_only_mirrors_paths_and_refuses_collisions(self):
        self.snapshot('--saves-only')
        self.assertFalse((self.dest / 'saves').exists())
        self.assertFalse((self.dest / 'profiles/local/play/settings.ini').exists())
        for name in self.files:
            self.assertTrue((self.dest / 'profiles' / name).is_file())
        (self.root / 'saves/save.srm').write_bytes(b'changed')
        with self.assertRaises(SystemExit):
            self.snapshot('--saves-only')
        self.assertEqual((self.dest / 'profiles/saves/save.srm').read_bytes(), b'root')

    def test_full_snapshot_preserves_legacy_practice_tree(self):
        self.snapshot()
        self.assertEqual((self.dest / 'saves/settings.ini').read_text(), 'settings')
        self.assertFalse((self.dest / 'profiles/local/play').exists())

    def test_changed_source_never_gets_a_completion_manifest(self):
        copy = backup.shutil.copy2

        def change_after_copy(source, target):
            copy(source, target)
            source.write_bytes(b'new save')

        with patch.object(backup.shutil, 'copy2', side_effect=change_after_copy):
            with self.assertRaisesRegex(ValueError, 'changed'):
                self.snapshot('--saves-only')
        self.assertFalse((self.dest / 'manifest.json').exists())

    def test_linked_save_is_rejected(self):
        (self.root / 'saves/link').symlink_to(self.root / 'saves/save.srm')
        with self.assertRaisesRegex(ValueError, 'symbolic link'):
            self.snapshot('--saves-only')
        self.assertFalse(self.dest.exists())
