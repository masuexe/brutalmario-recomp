#!/usr/bin/env python3
"""Review gates for the custom sprite gap inventory."""
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import audit_sprite_gaps as gaps
import native_sprite_gap
import prepare_sprite_module as sprite
from audit_room_lists import list_bytes
from audit_star_boss_donors import sprite_table
from prepare_rom import verify
from restore_star_world_1 import lorom
from sprite_gap_fixtures import SpriteInstallChecks

FULL = "demo11-native-sprite-full"
SINGLES = {slot: f"demo11-native-sprite{slot.lower()}" for slot in ("25", "2A", "33", "94", "95")}
SLOT_80 = "demo11-native-sprite80"


@unittest.skipUnless(all(gaps.rom_path(name).is_file() for name in (*gaps.DONORS, gaps.RECIPIENT)),
                     "requires pinned local donor and recipient assets")
class SpriteGapTests(SpriteInstallChecks, unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = gaps.inventory()
        cls.base = gaps.verified_rom(gaps.RECIPIENT)
        cls.donors = {name: gaps.verified_rom(name) for name in gaps.DONORS}
        cls.rows = {row["slot"]: row for row in cls.report["rows"]}
        cls.type1 = {s for s in cls.report["gap_slots"]
                     if any(d["type"] == 1 for d in cls.rows[s]["donors"].values())}

    def test_gap_counts(self):
        archive = ROOT / "local/reports/native-sprite-gaps.json"
        if archive.is_file():
            self.assertEqual(self.report, json.loads(archive.read_text()))
        self.assertEqual(self.report["slot_count"], 163)
        self.assertEqual(len(self.report["gap_slots"]), 54)
        self.assertEqual(self.report["gap_room_placements"], 94)

    def test_every_gap_slot_is_a_placeholder(self):
        for slot in self.report["gap_slots"]:
            self.assertTrue(self.rows[slot]["recipient_placeholder"])
            self.assertEqual(self.rows[slot]["recipient_record"], gaps.PLACEHOLDER)

    def test_non_gap_slots_are_not_placeholders(self):
        for slot, row in self.rows.items():
            if slot not in self.report["gap_slots"]:
                self.assertFalse(row["recipient_placeholder"])

    def test_type_counts(self):
        type3 = [s for s in self.report["gap_slots"]
                 if s not in self.type1
                 and any(d["type"] == 3 for d in self.rows[s]["donors"].values())]
        none = [s for s in self.report["gap_slots"]
                if not any(d["type"] in (1, 3) for d in self.rows[s]["donors"].values())]
        self.assertEqual((len(self.type1), len(type3), len(none)), (40, 3, 11))
        self.assertEqual(sorted(type3), ["C0", "C1", "C2"])
        self.assertEqual({slot: self.rows[slot]["rooms"] for slot in type3},
                         {"C0": ["16B"], "C1": ["16B"], "C2": ["170"]})

    def test_slot_95_uses_the_newest_donor(self):
        row = self.rows["95"]
        self.assertEqual(row["room_count"], 7)
        self.assertEqual(row["donors"]["7hero"]["type"], 1)
        self.assertEqual(row["donors"]["cheap-demo"]["type"], 0)
        self.assertEqual(row["donors"]["mazo"]["type"], 0)

    def check_target(self, target, slots):
        cfg, pairs = native_sprite_gap.settings(target)
        self.assertEqual(cfg["base_restoration"], gaps.RECIPIENT)
        verify(self.base, cfg["base_output"], target + " base")
        self.assertCountEqual([recipe["record"]["slot"] for _, recipe in pairs], slots)
        table = sprite_table(self.base)[2]
        expected = bytearray(self.base)
        for path, recipe in pairs:
            slot = recipe["record"]["slot"]
            self.assertEqual(path, f"config/native-content/sprite{slot.lower()}-module.json")
            self.assertEqual(recipe["base_restoration"], gaps.RECIPIENT)
            self.assertEqual(recipe["base_output"], cfg["base_output"])
            if slot == "80":
                source = "cheap-demo"
                self.assertEqual(recipe["code"]["native_address"], "A0A8DA")
            else:
                # Newest available type-1 record within this three-donor inventory.
                source = next(name for name in ("7hero", "mazo", "cheap-demo")
                              if self.rows[slot]["donors"][name]["type"] == 1)
            self.assertEqual(recipe["donor_manifest"], f"config/{source}-donor.json")
            record = sprite.check_record(self.donors[source], recipe)
            native = bytearray.fromhex(record["raw"])
            native[10] = native[13] = int(recipe["code"]["native_address"], 16) >> 16
            self.assertEqual(native.hex(), record["native_raw"], slot)
            self.check_patch(expected, recipe, lorom(table) + int(slot, 16) * 16, native)
        self.check_installation(cfg, expected)

    def test_type1_gap_installations(self):
        self.assertTrue(SINGLES.keys() <= self.type1)
        with self.subTest(target=FULL):
            self.check_target(FULL, self.type1 - SINGLES.keys())
        for slot, target in SINGLES.items():
            with self.subTest(target=target):
                self.check_target(target, [slot])

    def test_room_0a6_slot_80_records_and_installation(self):
        # The recipient has a non-placeholder record, so 80 is outside the 40 gaps.
        self.assertNotIn("80", self.report["gap_slots"])
        self.assertEqual(self.rows["80"]["rooms"], ["0A6"])
        self.assertEqual(self.rows["80"]["recipient_record"], "012800003f039944e92822002a220000")
        room = list_bytes(self.base, 0x0A6)
        self.assertEqual(len(room), 1 + 12 * 3 + 1)
        self.assertEqual([entry[2] for entry in gaps.custom_entries(self.base, 0x0A6)], [0x80] * 12)
        for name, donor in self.donors.items():
            self.assertEqual(list_bytes(donor, 0x0A6), room, name)
            record = gaps.record(donor, sprite_table(donor)[2], 0x80)
            expected = "012800003f039944e9a82400aa240000" if name == "cheap-demo" else gaps.PLACEHOLDER
            self.assertEqual(record.hex(), expected, name)
        self.check_target(SLOT_80, ["80"])

    @unittest.skipUnless((ROOT / "local/upstream/snesrecomp/recompiler/v2/decoder.py").is_file(),
                         "requires the local instruction decoder")
    def test_code_packs_rebuild_from_official_donors(self):
        sources = {f"config/{name}-donor.json": rom for name, rom in self.donors.items()}
        for target in (FULL, *SINGLES.values(), SLOT_80):
            _, pairs = native_sprite_gap.settings(target)
            packs = {pack["pack_file"]: pack for pack in native_sprite_gap.packs(target)}
            self.assertEqual(len(packs), len(pairs) + 2)  # Includes inherited 9E code and graphics.
            for _, recipe in pairs:
                with self.subTest(target=target, slot=recipe["record"]["slot"]):
                    code, _ = sprite.build_code(sources[recipe["donor_manifest"]], self.base, recipe)
                    verify(code, packs[recipe["code"]["pack_file"]], recipe["id"])
                    if target == SLOT_80:
                        start = lorom(0x24A8DA)
                        expected = bytearray(self.donors["cheap-demo"][start:start + 919])
                        operand = lorom(0x24AC27) - start
                        self.assertEqual(expected[operand:operand + 2].hex(), "2a29")
                        expected[operand:operand + 2] = bytes.fromhex("2aa9")
                        self.assertEqual(code, expected)


if __name__ == "__main__":
    unittest.main()
