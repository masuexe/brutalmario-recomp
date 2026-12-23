#!/usr/bin/env python3
"""Verify built-in completion scripts and the native sessions that launch them."""
from contextlib import redirect_stdout
import io
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import native_runtime
import play_native_target as launcher
from restoration_targets import ACTIVE_PRODUCT, RESTORATIONS
from sprite_replay import check_timing, outputs

PRODUCT = "demo11-native-product"
INPUTS = ROOT / "recomp/inputs"
FIELDS = {
    0x1EA2: b"\x9f" * 96,
    0x1F02: b"\xff" * 15,
    0x1F27: b"\x01" * 4,
    0x1F2E: b"\x60",
    0x1F2F: b"\xff" * 12,
    0x1182C: bytes(24),
}


class CompletionCheatTests(unittest.TestCase):
    def test_both_scripts_wait_for_map_then_write_exact_fields_and_reload(self):
        for name in ("complete-all", "special-zone"):
            with self.subTest(name=name):
                text = (INPUTS / f"cheat-{name}.script").read_text()
                commands = [line.partition("#")[0].split() for line in text.splitlines()]
                commands = [cmd for cmd in commands if cmd]
                first = next(i for i, cmd in enumerate(commands) if cmd[0] == "poke")
                self.assertEqual(commands[first - 1][:4], ["until", "0100", "==", "0e"])
                pokes = [cmd for cmd in commands if cmd[0] == "poke"]
                writes = [(int(addr, 16), bytes.fromhex(data)) for _, addr, data in pokes]
                expected = [*FIELDS.items(), (0x109, b"\0"), (0x100, b"\x0b")]
                if name == "special-zone":
                    expected.extend([(0x109, b"\0"), (0x1F11, b"\x05\x05"),
                                     (0x1F17, bytes.fromhex("18012801") * 2),
                                     (0x1F1F, bytes.fromhex("11001200") * 2), (0x100, b"\x0b")])
                self.assertEqual(writes, expected)
                self.assertEqual(commands[-1], ["turbo", "off"])
                self.assertFalse(any(cmd[0] in ("quit", "forcepoke") for cmd in commands))

    def test_historical_intro_requires_a_map_wait(self):
        with tempfile.TemporaryDirectory() as tmp:
            script = Path(tmp) / "invalid.script"
            script.write_text("poke 0100 0b\n")
            with self.assertRaisesRegex(SystemExit, "missing overworld wait"):
                launcher.historical_product_script(script, Path(tmp))


class LaunchChecks:
    def launch(self, option=None, lang="en"):
        binary = ROOT / "local/build" / self.target / RESTORATIONS[self.target]["binary"]
        rom = ROOT / "local/restoration" / self.target / "rom.sfc"
        if not binary.is_file() or not rom.is_file():
            self.skipTest(f"{self.target} native build not present")
        tmp = tempfile.TemporaryDirectory(prefix="bm-cheat-")
        self.addCleanup(tmp.cleanup)
        play = Path(tmp.name).resolve()
        save = play / "saves/save.srm"
        save.parent.mkdir()
        save.write_bytes(b"original")
        backup = save.with_name("save.srm.before-cheat")
        backup.write_bytes(b"older")
        argv = ["play_native_target.py", "--play-dir", str(play), "--lang", lang]
        if self.target != ACTIVE_PRODUCT:
            argv.extend(["--target", self.target])
        if option:
            argv.append("--" + option)
        clean = {k: v for k, v in os.environ.items() if not k.startswith(("BM_", "SNESRECOMP_", "M1_"))}
        log = io.StringIO()
        with patch.dict(os.environ, clean, clear=True), patch.object(sys, "argv", argv), \
             patch.object(launcher, "tempfile") as scratch, redirect_stdout(log), \
             patch.object(launcher.subprocess, "call", return_value=0) as child:
            scratch.mkdtemp.return_value = str(play)
            self.assertEqual(launcher.main(), 0)
        child.assert_called_once()
        command = child.call_args.args[0]
        env = child.call_args.kwargs["env"]
        self.assertEqual(child.call_args.kwargs["cwd"], str(play))
        self.assertEqual(command[:6], [str(binary), "--no-launcher", "--config", str(play / "config.ini"),
                                       "--rom", str(rom)])
        packs = {p["variable"]: str(path) for p, path in native_runtime.verified_product_packs(self.target)}
        self.assertEqual(len(packs), self.pack_count)
        self.assertEqual({k: v for k, v in env.items() if k.startswith("BM_")}, dict(packs, BM_LANG=lang))
        self.assertIn(f"packs: {len(packs)}", log.getvalue().splitlines())
        self.assertEqual(backup.read_bytes(), b"older")
        if option:
            self.assertFalse(save.exists())
            self.assertEqual(Path(str(backup) + ".1").read_bytes(), b"original")
            self.assertEqual(len(command), 8)
            self.assertEqual(command[6], "--script")
            script = Path(command[7])
            self.assertEqual(script.name, f"cheat-{option}.script")
            if self.target == ACTIVE_PRODUCT:
                self.assertEqual(script, INPUTS / script.name)
            else:
                self.assertEqual(script.parent, play)
        else:
            self.assertEqual(command[6:], [])
            self.assertEqual(save.read_bytes(), b"original")
        return play, command, env

    def check_map(self, option, frames, room, lang="en"):
        play, command, env = self.launch(option, lang)
        # Append input after the player would take control. Never edit the shipped script.
        probe = b"\ndump end\nturbo on\n"
        if option == "special-zone":
            probe += b"press right 90\nwait 60\ndump moved\n"
        probe += b"press a 2\nwait 60\nuntil 0100 == 14 1200\ndump entry\nquit\n"
        script = play / "probe.script"
        script.write_bytes(Path(command[-1]).read_bytes() + probe)
        command[-1] = str(script)
        command[0] = shutil.copy2(command[0], play)
        env.update(SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy", SNESRECOMP_REWIND="0")
        with (play / "run.log").open("wb") as log:
            result = subprocess.run(command, cwd=play, env=env, stdout=log, stderr=subprocess.STDOUT, timeout=90)
        self.assertEqual(result.returncode, 0, (play / "run.log").read_text())
        outputs(play, script.read_bytes())
        check_timing(play, frames)
        wram = (play / "end.wram.bin").read_bytes()
        self.assertEqual(wram[0x100], 0x0E)
        for address, data in FIELDS.items():
            self.assertEqual(wram[address:address + len(data)], data, hex(address))
        if option == "special-zone":
            self.assertEqual(wram[0x1F11:0x1F13], bytes([5, 5]))
            self.assertEqual(wram[0x1F17:0x1F1F], bytes.fromhex("18012801") * 2)
            moved = (play / "moved.wram.bin").read_bytes()
            self.assertEqual((moved[0x100], moved[0x1F11]), (0x0E, 5))
            self.assertEqual(moved[0x1F17:0x1F1B], bytes.fromhex("38012801"))
        else:
            self.assertEqual(wram[0x1F11], 0)
        entry = (play / "entry.wram.bin").read_bytes()
        self.assertEqual(entry[0x100], 0x14)
        self.assertEqual(int.from_bytes(entry[0x10B:0x10D], "little"), room)


class HistoricalCompletionCheatTests(LaunchChecks, unittest.TestCase):
    target, pack_count = PRODUCT, 45

    def test_normal_product_launch_keeps_save(self):
        self.launch()

    def test_product_completion_after_original_intro(self):
        self.check_map("complete-all", dict(end=2424, entry=2630), 0x105)

    def test_product_special_zone_after_original_intro(self):
        self.check_map("special-zone", dict(end=2794, moved=2945, entry=3111), 0x116)


class ActiveCompletionCheatTests(LaunchChecks, unittest.TestCase):
    target, pack_count = ACTIVE_PRODUCT, 71

    def test_default_launch_keeps_save(self):
        self.launch()

    def test_completion_after_four_room_intro(self):
        self.check_map("complete-all", dict(end=1918, entry=2052), 0x104)

    def test_special_zone_in_both_languages(self):
        for lang in ("en", "ja"):
            with self.subTest(lang=lang):
                self.check_map("special-zone", dict(end=2288, moved=2439, entry=2597), 0x116, lang)


if __name__ == "__main__":
    unittest.main()
