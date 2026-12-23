"""Exercise console commands on the active product and the real host queue."""
import os
from pathlib import Path
import re
import subprocess
import tempfile
import unittest
import uuid

from active_host import BINARY, ROOT, TARGET, run_session
from host_test_support import build_host_test
import runtime_patches
from sprite_replay import check_timing, native_host, outputs

SCRIPT = """turbo on
dump before
wait 1
dump closed
wait 1
dump resumed
wait 58
dump boot
quit
"""
FRAMES = {"before": 0, "closed": 1, "resumed": 2, "boot": 60}


class CheatConsoleTests(unittest.TestCase):
    def test_complete_on_fresh_drained_and_busy_queues(self):
        runtime_patches.prepare_runtime()
        with tempfile.TemporaryDirectory() as directory:
            exe = Path(directory) / "console_queue"
            build_host_test(ROOT / "tests/console_queue_test.c", exe)
            env = {k: v for k, v in os.environ.items() if not k.startswith("SNESRECOMP_")}
            subprocess.run([exe], cwd=directory, env=env, check=True, timeout=15)


class ActiveConsoleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not BINARY.is_file():
            raise unittest.SkipTest(f"Missing active binary at {BINARY}")
        native_host(TARGET)

    def capture(self, name, batch=""):
        settings = {}
        if batch:
            settings = {"SNESRECOMP_CHEAT_CONSOLE": "1", "SNESRECOMP_CHEAT_CONSOLE_COMMANDS": batch}
        proc, path = run_session(self.root / name, SCRIPT, extra_env=settings, capture_pixels=False)
        self.assertEqual(proc.returncode, 0, proc.stderr[-1000:])
        outputs(path, SCRIPT.encode())
        check_timing(path, FRAMES)
        log = (path / "run.log").read_text()
        self.assertIn("exit: script quit after 60 frames", log)
        commands = re.findall(r"^\[cheat\] (\S+)$", log, re.M)
        expected = batch.split(";close")[0].split(";") + ["close"] if batch else []
        self.assertEqual(commands, [cmd.split()[0] for cmd in expected])
        events = re.findall(r"practice cheat console (OPEN|CLOSED)", log)
        self.assertEqual(events, ["OPEN", "CLOSED"] if batch else [])
        if batch:
            self.assertLess(log.index("dump before"), log.index("practice cheat console OPEN"))
            self.assertLess(log.index("practice cheat console CLOSED"), log.index("dump closed"))
        return {tag: (path / f"{tag}.wram.bin").read_bytes() for tag in FRAMES}

    def test_commands_and_resume_against_normal_boot(self):
        self.root = ROOT / "local/captures" / f"{TARGET}-console-{uuid.uuid4().hex[:12]}"
        control = self.capture("control")
        self.assertNotEqual(control["closed"], control["boot"])
        writes = {0x0DBE: 37, 0x0DDA: 0x2A, 0x1DFB: 0x2A}
        held = {0x1490: 0x40}
        cases = {
            "lives 37;music 2A;close;lives 99": {"closed": writes, "resumed": writes},
            "music 2a;music off;close": {},
            "invincible;close": {"resumed": held, "boot": held},
            "invincible;invincible;close": {},
            "help;lives;music;unknown;close": {},
        }
        for index, (batch, changes) in enumerate(cases.items()):
            with self.subTest(batch=batch):
                actual = self.capture(f"batch{index}", batch)
                for tag, baseline in control.items():
                    expected = bytearray(baseline)
                    for addr, value in changes.get(tag, {}).items():
                        expected[addr] = value
                    if actual[tag] != expected:
                        addr = next(i for i, v in enumerate(expected) if actual[tag][i] != v)
                        self.fail(f"{tag} WRAM ${addr:05X} expected {expected[addr]:02X}, "
                                  f"got {actual[tag][addr]:02X}")
