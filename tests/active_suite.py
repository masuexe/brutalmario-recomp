"""Run the active native regressions without loading historical recipe tests."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import native_build
from restoration_targets import ACTIVE_PRODUCT, RESTORATIONS

CASES = (
    "test_active_preparation",
    "test_host_launch",
    "test_active_language",
    "test_cheat_console",
    "test_play_native_cheats.PracticeEntryTests",
    "test_play_native_cheats.LiveConsoleTests",
    "test_completion_cheat.ActiveCompletionCheatTests",
    "test_room116_countdown_gfx.ActiveRoom116Tests",
    "test_product_r50_yoshi_start.ActiveSaveTests",
    "test_product_r51_overworld_music.ActiveMusicTests",
    "test_fb_to_png",
    "test_product_r52_widescreen_and_mods",
    "test_product_r53_sprite7f",
    "test_product_r54_sprite_music",
    "test_public_beta_package.PublicBetaPackageTests.test_active_delta_patch_roundtrip_and_manifest",
)


if __name__ == "__main__":
    binary = ROOT / "local/build" / ACTIVE_PRODUCT / RESTORATIONS[ACTIVE_PRODUCT]["binary"]
    try:
        native_build.verify_binary(ACTIVE_PRODUCT, binary)
    except (OSError, KeyError, ValueError) as exc:
        sys.exit(f"Build {ACTIVE_PRODUCT} before running the active suite: {exc}")
    suite = unittest.defaultTestLoader.loadTestsFromNames(CASES)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    if result.skipped:
        print("Active checks require all fixtures and a prepared native build.", file=sys.stderr)
    sys.exit(not result.wasSuccessful() or bool(result.skipped) or not result.testsRun)
