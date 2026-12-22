"""Exercise practice preflight and save safety without the player's files."""
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import native_build
import native_session
import play_native_target
from restoration_targets import ACTIVE_PRODUCT, RESTORATIONS


class SessionTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.play = self.root / "player one"
        self.save = self.play / "saves/save.srm"
        self.save.parent.mkdir(parents=True)
        self.save.write_bytes(b"current")
        self.previous = self.save.with_name("save.srm.before-cheat")
        self.previous.write_bytes(b"previous")

    def run_launcher(self, *args):
        argv = ["play_native_target.py", "--play-dir", str(self.play), *args]
        with patch.object(sys, "argv", argv), redirect_stdout(io.StringIO()), \
             patch.object(play_native_target, "check_build", return_value=(self.root / "game", self.root / "rom")):
            return play_native_target.main()

    def test_print_and_failed_preflight_leave_session_untouched(self):
        with patch.object(play_native_target, "environment", return_value={}):
            self.run_launcher("--special-zone", "--print-env")
        with patch.object(play_native_target, "environment", side_effect=ValueError("bad pack")):
            with self.assertRaisesRegex(ValueError, "bad pack"):
                self.run_launcher("--complete-all")
        self.assertEqual(list(self.play.iterdir()), [self.save.parent])
        self.assertEqual(self.save.read_bytes(), b"current")
        self.assertEqual(self.previous.read_bytes(), b"previous")

    def test_numbered_backups_preserve_earlier_saves(self):
        for index in (1, 2):
            self.save.write_bytes(bytes([index]))
            native_session.backup_save(self.play)
            self.assertFalse(self.save.exists())
        self.assertEqual(self.previous.read_bytes(), b"previous")
        for index in (1, 2):
            self.assertEqual(Path(f"{self.previous}.{index}").read_bytes(), bytes([index]))

    def test_failure_prevents_child_launch(self):
        self.save.unlink()
        self.save.mkdir()
        with patch.object(play_native_target, "environment", return_value={}), \
             patch.object(play_native_target, "ROOT", self.root), \
             patch.object(play_native_target.subprocess, "call") as child:
            script = self.root / "recomp/inputs/cheat-complete-all.script"
            script.parent.mkdir(parents=True)
            script.touch()
            with self.assertRaisesRegex(SystemExit, "regular save"):
                self.run_launcher("--complete-all")
            child.assert_not_called()
        self.assertTrue(self.save.is_dir())
        self.assertEqual(self.previous.read_bytes(), b"previous")

    def test_relative_script_config_and_child_status(self):
        with patch.object(play_native_target, "environment", return_value={}), \
             patch.object(play_native_target, "ROOT", self.root), \
             patch.object(play_native_target.subprocess, "call", return_value=17) as child:
            script = "recomp/inputs/cheat-special-zone.script"
            self.assertEqual(self.run_launcher("--script", script), 17)
            command = child.call_args.args[0]
            self.assertEqual(command[command.index("--script") + 1], str(Path(script).resolve()))
            self.assertEqual(command[command.index("--config") + 1], str(self.play / "config.ini"))
            self.assertEqual(self.save.read_bytes(), b"current")

    def test_same_rom_does_not_qualify_wrong_host_or_stale_sources(self):
        target = ACTIVE_PRODUCT
        cfg = self.root / "config/restorations" / (target + ".json")
        cfg.parent.mkdir(parents=True)
        cfg.write_text(json.dumps({"output": {"sha256": "same-rom"}}))
        folder = self.root / "local/build" / target
        folder.mkdir(parents=True)
        binary = folder / RESTORATIONS[target]["binary"]
        binary.write_bytes(b"new host")
        receipt = dict(target=target, binary_sha256=native_build.digest(binary),
                       native_inputs_sha256="current", rom_sha256="same-rom")
        (folder / "m1-build.json").write_text(json.dumps(receipt))
        with patch.object(native_build, "ROOT", self.root), \
             patch.object(native_build, "inputs", return_value="current") as inputs:
            self.assertEqual(native_build.verify_binary(target, binary), receipt)
            inputs.return_value = "changed"
            with self.assertRaises(ValueError):
                native_build.verify_binary(target, binary)
            inputs.return_value = "current"
            binary.write_bytes(b"older host")
            with self.assertRaises(ValueError):
                native_build.verify_binary(target, binary)
