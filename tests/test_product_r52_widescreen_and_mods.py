#!/usr/bin/env python3
"""Verify active native 16:9 widescreen and SNESRecomp mod runtime."""
from pathlib import Path
import unittest
import uuid

from active_host import BINARY, ROOT, ROM_PATH, TARGET, run_session
from fb_to_png import read_bmp, write_png
from sprite_replay import outputs

CAPTURE_ROOT = ROOT / "local/captures" / f"{TARGET}-widescreen-mods-verify-{uuid.uuid4().hex[:12]}"
REPORTS_DIR = CAPTURE_ROOT / "reports"

# Boot -> Title -> File Select -> skip 4-scene intro -> Overworld -> walk left to 1-1 -> enter 1-1 -> run right
WIDESCREEN_TOUR_SCRIPT = (
    "turbo on\n"
    "until 0100 == 07 4000\n"
    "wait 30\n"
    "dump title\n"
    "press start 2\n"
    "until 0100 == 08 900\n"
    "wait 180\n"
    "press start 2\n"
    "until16 010b == 01c5 900\n"
    "until 0100 == 14 600\n"
    "wait 60\n"
    "dump intro1c5\n"
    "press a 2\n"
    "until16 010b == 014b 900\n"
    "until 0100 == 14 600\n"
    "wait 60\n"
    "press b 2\n"
    "until16 010b == 014c 900\n"
    "until 0100 == 14 600\n"
    "wait 60\n"
    "press a 2\n"
    "until16 010b == 014d 900\n"
    "until 0100 == 14 600\n"
    "wait 60\n"
    "press b 2\n"
    "until 0100 == 0e 2400\n"
    "wait 60\n"
    "dump overworld\n"
    "press left 10\n"
    "wait 40\n"
    "press b 4\n"
    "until16 010b == 0105 1200\n"
    "until 0100 == 14 1200\n"
    "wait 30\n"
    "dump course105_start\n"
    "press right 120\n"
    "wait 10\n"
    "dump course105_scrolled\n"
    "quit\n"
)

SHORT_TITLE_SCRIPT = (
    "turbo on\n"
    "until 0100 == 07 4000\n"
    "wait 20\n"
    "dump title\n"
    "quit\n"
)


def _count_nonblack_in_rect(rows: list[bytes], x0: int, x1: int, y0: int, y1: int) -> int:
    return sum(row[x:x + 3] != b"\0\0\0"
               for row in rows[y0:y1] for x in range(x0 * 3, x1 * 3, 3))


def _find_presented_bmp(sdir: Path, tag: str) -> tuple[int, int, list[bytes]]:
    return read_bmp(sdir / "ws_dumps" / f"{tag}.bmp", widescreen=True)


class ProductR52WidescreenAndModsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        if not BINARY.is_file():
            raise unittest.SkipTest(f"Missing active binary at {BINARY}")

    def _run(self, name: str, script: str = SHORT_TITLE_SCRIPT, *,
             title_width: int | None = None, **options) -> tuple[str, Path]:
        proc, session = run_session(CAPTURE_ROOT / name, script, **options)
        self.assertEqual(proc.returncode, 0, proc.stderr[-1000:])
        outputs(session, script.encode())
        if title_width is not None:
            width, height, _ = _find_presented_bmp(session, "title")
            self.assertEqual((width, height), (title_width, 224), name)
        return (session / "run.log").read_text(encoding="utf-8"), session

    def test_01_stock_default_is_256x224_zero_regression(self) -> None:
        log, _ = self._run("stock_default", title_width=256)
        self.assertIn("[native-mods] installed=2 active=0 widescreen=0", log)
        self.assertIn("[native-widescreen] enabled=0 extra=0 width=256", log)

    def test_02_widescreen_tour_env_and_visual_policies(self) -> None:
        log, sdir = self._run(
            "widescreen_tour",
            WIDESCREEN_TOUR_SCRIPT,
            extra_env={"BM_WIDESCREEN": "1"},
        )
        self.assertIn("[native-widescreen] enabled=1 extra=72 width=400", log)

        REPORTS_DIR.mkdir(parents=True)
        frames: dict[str, list[bytes]] = {}
        for tag in ("title", "intro1c5", "overworld", "course105_start", "course105_scrolled"):
            w, h, rows = _find_presented_bmp(sdir, tag)
            self.assertEqual((w, h), (400, 224), f"{tag} presented size mismatch")
            frames[tag] = rows
            write_png(REPORTS_DIR / f"{TARGET}-ws-{tag}.png", w, h, rows, compression=6)

        # Title, intro cutscene 0x1C5, and framed Overworld (mode 0x0E) must be cleanly centered 4:3.
        for centered_tag in ("title", "intro1c5", "overworld"):
            rows = frames[centered_tag]
            self.assertEqual(_count_nonblack_in_rect(rows, 0, 72, 0, 224), 0, f"{centered_tag} left margin not black")
            self.assertEqual(_count_nonblack_in_rect(rows, 328, 400, 0, 224), 0, f"{centered_tag} right margin not black")
            self.assertGreater(_count_nonblack_in_rect(rows, 72, 328, 0, 224), 5000, f"{centered_tag} center empty")

        # At the start of 1-1 only the right margin can widen.
        c_start = frames["course105_start"]
        wram_start = (sdir / "course105_start.wram.bin").read_bytes()
        cam_x_start = int.from_bytes(wram_start[0x1A:0x1C], "little")
        self.assertEqual(cam_x_start, 0, f"expected cam_x=0 at course 1-1 start, got {cam_x_start}")
        self.assertEqual(_count_nonblack_in_rect(c_start, 0, 72, 0, 224), 0, "course 1-1 start left edge not clamped")
        self.assertGreater(_count_nonblack_in_rect(c_start, 328, 400, 48, 216), 2000, "course 1-1 start right margin not widened")

        # Once the camera moves 72 pixels, both margins should widen.
        # Map16 BG1 prefill must avoid misses and east raw fallbacks.
        c_scroll = frames["course105_scrolled"]
        wram_scroll = (sdir / "course105_scrolled.wram.bin").read_bytes()
        cam_x_scroll = int.from_bytes(wram_scroll[0x1A:0x1C], "little")
        self.assertGreaterEqual(cam_x_scroll, 72, f"expected cam_x>=72 after running right, got {cam_x_scroll}")
        self.assertGreater(_count_nonblack_in_rect(c_scroll, 0, 72, 48, 216), 2000, "course 1-1 scrolled left margin not widened")
        self.assertGreater(_count_nonblack_in_rect(c_scroll, 328, 400, 48, 216), 2000, "course 1-1 scrolled right margin not widened")
        self.assertIn("westMiss=0", log)
        self.assertIn("eastMiss=0", log)
        self.assertIn("eastRawFallback=0", log)

    def test_03_mod_runtime_activates_widescreen_and_no_sprite_limits(self) -> None:
        state_toml = (
            'format_version = 1\n\n'
            '[[package]]\n'
            'id = "brutalmario.display"\n'
            'version = "1.0.0"\n\n'
            '[[feature]]\n'
            'package_id = "brutalmario.display"\n'
            'id = "widescreen"\n'
            'enabled = true\n\n'
            '[[feature]]\n'
            'package_id = "brutalmario.display"\n'
            'id = "no_sprite_limits"\n'
            'enabled = true\n'
        )
        log, _ = self._run(
            "mod_display_active", title_width=400,
            state_toml=state_toml,
            mod_overrides={
                ("brutalmario.display", "1.0.0", "BM_LANG_R47_DATA_PACK.bin"):
                    (ROM_PATH.parent / "lang-r47-data.bin").read_bytes()
            },
        )
        self.assertNotIn("[native-mods] override pack=", log)
        self.assertIn("[native-mods] plugin activated: brutalmario.widescreen", log)
        self.assertIn("[native-mods] plugin activated: brutalmario.no_sprite_limits", log)
        self.assertIn("[native-mods] installed=2 active=1 widescreen=1 no_sprite_limits=1", log)
        self.assertIn("[native-widescreen] enabled=1 extra=72 width=400", log)

    def test_04_mod_package_overrides_non_executable_data_pack(self) -> None:
        original = (ROM_PATH.parent / "lang-r47-data.bin").read_bytes()
        mod_bytes = bytearray(original)
        mod_bytes[-1] ^= 1
        self.assertNotEqual(mod_bytes, original)

        state_toml = (
            'format_version = 1\n\n'
            '[[package]]\n'
            'id = "brutalmario.data_overlay"\n'
            'version = "1.0.0"\n\n'
            '[[feature]]\n'
            'package_id = "brutalmario.data_overlay"\n'
            'id = "pack_overrides"\n'
            'enabled = true\n'
        )
        log, _ = self._run(
            "mod_data_override",
            state_toml=state_toml,
            mod_overrides={
                ("brutalmario.data_overlay", "1.0.0", "BM_LANG_R47_DATA_PACK.bin"): bytes(mod_bytes)
            },
            capture_pixels=False,
        )
        self.assertIn("[native-mods] plugin activated: brutalmario.pack_overrides", log)
        self.assertRegex(log, rf"\[native-mods\] override pack=BM_LANG_R47_DATA_PACK .* bytes={len(mod_bytes)}\b")

    def test_05_in_game_settings_and_console_hot_toggle_widescreen_and_mods(self) -> None:
        # 1. Test GAME SETTINGS modal hot-toggling widescreen ON and persisting config.ini.
        overlay_ppm = CAPTURE_ROOT / "settings_hot_toggle" / "settings-menu.ppm"
        log, sdir = self._run(
            "settings_hot_toggle", title_width=400,
            extra_env={
                "SNESRECOMP_SETTINGS_MENU": "1",
                "SNESRECOMP_SETTINGS_COMMANDS": "widescreen on;close",
                "SNESRECOMP_OVERLAY_DUMP": str(overlay_ppm),
            },
        )
        self.assertTrue(overlay_ppm.is_file(), "GAME SETTINGS overlay PPM was not dumped")
        self.assertIn("[native-widescreen] enabled=1 extra=72 width=400", log)
        cfg_after = (sdir / "config.ini").read_text(encoding="utf-8")
        self.assertIn("Widescreen = 1", cfg_after)

        # 2. Test ~ console `mods` and `widescreen on` commands.
        log2, _ = self._run(
            "console_ws_mods", title_width=400,
            extra_env={
                "SNESRECOMP_CHEAT_CONSOLE": "1",
                "SNESRECOMP_CHEAT_CONSOLE_COMMANDS": "mods;widescreen on;close",
            },
        )
        self.assertIn("[cheat] mods", log2)
        self.assertIn("[cheat] widescreen", log2)
        self.assertIn("[native-widescreen] enabled=1 extra=72 width=400", log2)

    def test_06_default_square_pixels_and_crt_option(self) -> None:
        # 1. Default config persists DisplayAspect = 8:7 (1:1 square pixels) and
        #    hot-toggling `aspect 4:3` in GAME SETTINGS switches to CRT 7:6 pixels
        #    and adjusts widescreen width to 342x224 (342*7/6 / 224 ~= 16:9).
        log, sdir = self._run(
            "settings_aspect_crt", title_width=342,
            extra_env={
                "SNESRECOMP_SETTINGS_MENU": "1",
                "SNESRECOMP_SETTINGS_COMMANDS": "widescreen on;aspect 4:3;close",
            },
        )
        self.assertIn("[settings] display_aspect=4:3", log)
        self.assertIn("[native-widescreen] enabled=1 extra=43 width=342", log)
        cfg_after = (sdir / "config.ini").read_text(encoding="utf-8")
        self.assertIn("DisplayAspect = 4:3", cfg_after)

        # 2. Console `aspect square` switches back to 8:7 (1:1 square pixels) -> 400x224.
        log2, sdir2 = self._run(
            "console_aspect_square", title_width=400,
            extra_env={
                "SNESRECOMP_CHEAT_CONSOLE": "1",
                "SNESRECOMP_CHEAT_CONSOLE_COMMANDS": "widescreen on;aspect 4:3;aspect square;close",
            },
        )
        self.assertIn("[cheat] aspect", log2)
        self.assertIn("[settings] display_aspect=8:7", log2)
        self.assertIn("[native-widescreen] enabled=1 extra=72 width=400", log2)
        cfg_after2 = (sdir2 / "config.ini").read_text(encoding="utf-8")
        self.assertIn("DisplayAspect = 8:7", cfg_after2)


if __name__ == "__main__":
    unittest.main()
