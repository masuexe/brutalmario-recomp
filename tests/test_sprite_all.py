#!/usr/bin/env python3
"""Review gates for the eleven-record gap target."""
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import native_sprite_gap as gap
import replay_sprite_entries as entries
import qualify_phase_alignment as alignment
from prepare_rom import verify


@unittest.skipUnless((ROOT / "local/restoration/demo11-native-sprite-all/rom.sfc").exists(),
                     "requires the built eleven-record target")
class AllGapTargetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cfg = json.loads((ROOT / "config/restorations/demo11-native-sprite-all.json").read_text())
        cls.pairs = gap.settings("demo11-native-sprite-all")[1]
        cls.rom = (ROOT / "local/restoration/demo11-native-sprite-all/rom.sfc").read_bytes()

    def test_eleven_recipes_are_admitted(self):
        self.assertEqual(len(self.pairs), 11)
        slots = [recipe["record"]["slot"] for _, recipe in self.pairs]
        self.assertEqual(slots, ["10", "11", "12", "13", "14",
                                 "0F", "19", "22", "3B", "55", "92"])

    def test_pack_layout_holds_thirteen_packs(self):
        packs = gap.packs("demo11-native-sprite-all")
        self.assertEqual(len(packs), 13)
        self.assertEqual(packs[0]["variable"], "BM_SEVEN_CODE_PACK")
        self.assertEqual(packs[10]["variable"], "BM_SEVEN_CODE_PACK_11")
        self.assertEqual(packs[-1]["variable"], "BM_NATIVE_GRAPHICS_PACK")
        banks = [int(pack["address"], 16) >> 16 for pack in packs]
        self.assertEqual(len(set(banks)), 13)
        self.assertEqual(banks[0], 0xA4)
        self.assertEqual(banks[-1], 0xB6)

    def test_every_record_is_installed(self):
        verify(self.rom, self.cfg["output"], "eleven-record target ROM")
        for _, recipe in self.pairs:
            record = bytes.fromhex(recipe["record"]["native_raw"])
            offset = recipe["unapplied_rom_patches"][0]["offset"]
            self.assertEqual(self.rom[offset:offset+len(record)], record)

    def test_every_recipe_keeps_low_bits(self):
        for _, recipe in self.pairs:
            self.assertEqual(int(recipe["code"]["native_address"], 16) & 0xffff,
                             int(recipe["code"]["source_address"], 16) & 0xffff)
            self.assertEqual(recipe["dispatch_tables"], [])
            self.assertEqual(recipe["code_patches"], [])

    @unittest.skipUnless(entries.REPLAY.exists(),
                         "run tools/replay_sprite_entries.py local/sprite-entry-replay")
    def test_qualification_report(self):
        replay = entries.check(entries.REPLAY)
        self.assertEqual(len(replay["receipt_sha256"]), 24)
        report = replay["targets"]["demo11-native-sprite-all"]
        self.assertEqual(len(report["records"]), 11)
        self.assertEqual(len(report["module_views"]), 13)
        self.assertEqual(report["exact_rooms"], ["12D", "155", "158", "15C"])
        self.assertEqual({room: (r["exact"], r["checked"]) for room, r in report["rooms"].items()}, {
            "12D": (3, 3), "155": (4, 4), "156": (1, 3), "157": (2, 3),
            "158": (3, 3), "159": (2, 3), "15B": (2, 3), "15C": (3, 3),
        })
        history = ROOT / "local/reports/native-sprite-all-final.json"
        if history.exists():
            self.assertEqual(report["rooms"], json.loads(history.read_text())["rooms"])

    @unittest.skipUnless(alignment.REPLAY.exists(),
                         "run tools/qualify_phase_alignment.py --replay local/sprite-phase-replay")
    def test_phase_offsets_are_measured(self):
        report = alignment.check(alignment.REPLAY)
        self.assertEqual(len(report["receipt_sha256"]), 8)
        phase = report["rooms"]
        expected = {"156": -22, "157": -18, "159": -26, "15B": -24}
        self.assertEqual(set(phase), set(expected))
        for room, offset in expected.items():
            entry = phase[room]
            self.assertEqual(entry["offset"], offset, room)
            self.assertEqual(entry["steady_frames"], 20, room)
            self.assertEqual(entry["phase_exact"], room != "157", room)
            self.assertEqual(entry["mismatch_frames"], [302] if room == "157" else [], room)
        donor, native = alignment.CAPTURES["157"]
        donor_mode, donor_rows = alignment.series(alignment.REPLAY / donor)[302]
        native_mode, native_rows = alignment.series(alignment.REPLAY / native)[302 + phase["157"]["offset"]]
        self.assertEqual((donor_mode, native_mode), (0x12, 0x13))
        self.assertEqual(donor_rows, native_rows)
        for name, field in (("phase", "rooms"), ("all-final", "phase")):
            path = ROOT / "local/reports" / f"native-sprite-{name}.json"
            if path.exists():
                self.assertEqual(phase, json.loads(path.read_text())[field])


if __name__ == "__main__":
    unittest.main()