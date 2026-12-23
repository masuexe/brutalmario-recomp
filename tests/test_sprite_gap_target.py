#!/usr/bin/env python3
"""Review gates for the sprite 95 gap target."""
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import native_sprite_gap as gap
import replay_sprite95 as replay
from prepare_rom import verify


@unittest.skipUnless((ROOT / "local/content-versions/7hero/rom.sfc").exists() and
                     (ROOT / "local/restoration/demo11-native-sprite95/rom.sfc").exists(),
                     "requires the pinned donor and the built target")
class SpriteGapTargetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cfg = json.loads((ROOT / "config/restorations/demo11-native-sprite95.json").read_text())
        cls.recipe = json.loads((ROOT / cls.cfg["native_sprite_gap"]["manifest"]).read_text())
        cls.rom = (ROOT / "local/restoration/demo11-native-sprite95/rom.sfc").read_bytes()

    def test_identity_line_admits_the_recipe(self):
        pair = gap.settings("demo11-native-sprite95")
        self.assertIsNotNone(pair)
        cfg, pairs = pair
        self.assertEqual(cfg["id"], "demo11-native-sprite95")
        self.assertEqual(len(pairs), 1)
        path, recipe = pairs[0]
        self.assertEqual(recipe["id"], "sprite95-module")
        self.assertEqual(path, "config/native-content/sprite95-module.json")

    def test_pack_names_are_stable(self):
        names = [pack["variable"] for pack in gap.packs("demo11-native-sprite95")]
        self.assertEqual(names, ["BM_SEVEN_CODE_PACK", "BM_NATIVE_SPRITE_PACK",
                                 "BM_NATIVE_GRAPHICS_PACK"])
        banks = [int(pack["address"], 16) >> 16 for pack in gap.packs("demo11-native-sprite95")]
        self.assertEqual(banks, [0xA3, 0xA5, 0xB6])

    def test_target_rom_carries_the_installed_record(self):
        verify(self.rom, self.cfg["output"], "sprite 95 target ROM")
        patch = self.recipe["unapplied_rom_patches"][0]
        record = bytes.fromhex(self.recipe["record"]["native_raw"])
        offset = patch["offset"]
        self.assertEqual(record.hex(), patch["after"])
        self.assertEqual(self.rom[offset:offset+len(record)], record)

    def test_other_points_keep_the_type1_layout(self):
        donor = self.recipe["record"]["raw"]
        native = self.recipe["record"]["native_raw"]
        self.assertEqual(len(donor), len(native))
        self.assertEqual(donor[:16], native[:16])
        self.assertEqual(donor[28:], native[28:])
        self.assertEqual(donor[16:22], "1ae420")
        self.assertEqual(native[16:22], "1ae4a3")
        self.assertEqual(donor[22:28], "39e520")
        self.assertEqual(native[22:28], "39e5a3")

    @unittest.skipUnless(replay.REPLAY.exists(), "run tools/replay_sprite95.py local/sprite95-replay")
    def test_room_and_walk_report(self):
        verified = replay.check(replay.REPLAY)
        self.assertEqual(len(verified["receipt_sha256"]), 16)
        report = verified["report"]
        rooms = report["rooms"]
        self.assertEqual(sorted(rooms), ["16B", "16C", "16D", "16F", "172", "1CC"])
        self.assertEqual([name for name, room in rooms.items() if not room["slot_rows_equal"]], ["16C"])
        self.assertEqual([(s["mode"], s["room"], s["player_x"]) for s in report["walk_samples"]],
                         [(0x14, 0x16B, 16), (0x14, 0x16B, 94), (0x0B, 0x16B, 94)] + [(0x0E, 0x16B, 13)] * 6)
        phase = report["load_phase"]
        self.assertEqual((phase["mode_onset_donor"], phase["mode_onset_native"]), (168, 162))
        self.assertEqual((phase["first_move_donor"], phase["first_move_native"]), (170, 164))
        self.assertEqual((phase["frame_gap"], phase["actor_pixels_per_frame"]), (6, -0.5))
        self.assertEqual((phase["sample_frame"], phase["observed_offset"]), (198, 3))
        history = ROOT / "local/reports/native-sprite95-final.json"
        if history.exists():
            self.assertEqual(report, json.loads(history.read_text()))


if __name__ == "__main__":
    unittest.main()
