"""Check launch arguments and WSL forwarding without a Windows installation."""
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import host_launch as host


class HostLaunchTests(unittest.TestCase):
    def test_wsl_converts_guest_files_only(self):
        with patch.object(sys, "platform", "linux"), \
             patch.object(host.subprocess, "check_output", side_effect=["config win\n", "rom win\n", "script win\n"]) as convert:
            command = host.host_command("windows", "/game dir/host.exe", config="cfg", rom="rom", script="input")
        self.assertEqual(command, ["/game dir/host.exe", "--no-launcher", "--config", "config win",
                                   "--rom", "rom win", "--script", "script win"])
        self.assertEqual([call.args[0] for call in convert.call_args_list],
                         [["wslpath", "-w", name] for name in ("cfg", "rom", "input")])

    def test_interactive_preserves_unrelated_forwarding(self):
        existing = {"WSLENV": "USER_PATH/p:BM_PACK/p:FLAG/u:BM_PACK", "BM_LANG": "ja"}
        with patch.object(sys, "platform", "linux"), patch.dict(os.environ, existing, clear=True):
            env = host.host_environment("windows", {"BM_PACK": "converted path"})
            self.assertEqual(dict(os.environ), existing)
        self.assertEqual(env["WSLENV"], "USER_PATH/p:FLAG/u:BM_PACK")
        self.assertEqual(env["BM_LANG"], "ja")
        self.assertEqual(env["BM_PACK"], "converted path")

    def test_headless_does_not_inherit_player_settings(self):
        existing = {"WSLENV": "OLD/p:BM_PACK/p", "BM_LANG": "ja", "SNESRECOMP_FORCE_FILE": "live",
                    "M1_DEBUG": "1", "SDL_RENDER_DRIVER": "old"}
        with patch.object(sys, "platform", "linux"), patch.dict(os.environ, existing, clear=True), \
             patch.object(host.subprocess, "check_output", return_value="win dir\n"):
            env = host.host_environment("windows", {"BM_PACK": "data"}, dump_dir=Path("dump"),
                                        settings={"SNESRECOMP_HOST_PROFILE": "1"})
        self.assertFalse(set(existing).difference({"WSLENV"}) & env.keys())
        self.assertEqual(env["SNESRECOMP_DUMP_DIR"], "win dir")
        self.assertEqual(env["WSLENV"].split(":"), sorted(env.keys() - {"WSLENV"}))
        self.assertEqual(env["SDL_VIDEODRIVER"], "dummy")
        self.assertEqual(env["SNESRECOMP_HOST_PROFILE"], "1")

    def test_native_hosts_leave_paths_and_wslenv_alone(self):
        with patch.dict(os.environ, WSLENV="PATH/p"), patch.object(host.subprocess, "check_output") as convert:
            for platform, system in (("linux", "linux"), ("windows", "win32")):
                with patch.object(sys, "platform", system):
                    env = host.host_environment(platform, {}, dump_dir=Path("dump"))
                    self.assertEqual(env["SNESRECOMP_DUMP_DIR"], "dump")
                    self.assertEqual(env["WSLENV"], "PATH/p")
            convert.assert_not_called()
