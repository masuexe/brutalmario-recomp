#!/usr/bin/env python3
"""Review gates for the sprite 10 gap recipe and target."""
import unittest

from sprite_gap_fixtures import SpriteGapChecks
import prepare_sprite_module as sprite
from capture_fixtures import capture_dir


class Sprite10ModuleTests(SpriteGapChecks, unittest.TestCase):
    slot = "10"
    source = "cheap-demo"
    offset = 1606514
    raw = "01360080398391002ea61ad1a61a0000"
    native_raw = "01360080398391002ea6a4d1a6a40000"
    rooms = ["12D", "156", "157", "15B", "15C"]

    def test_review_pins(self):
        self.check_code(size=2589, states=21, variants=963)

    def test_only_the_bank_byte_changes(self):
        self.check_mapping("A4A61F")

    def test_mapping_must_keep_low_bits(self):
        import copy
        recipe = copy.deepcopy(self.recipe)
        recipe["code"]["native_address"] = "A4E61F"
        recipe["record"]["native_raw"] = "01360080398391002ee6a4d1e6a40000"
        with self.assertRaisesRegex(ValueError, "low 16 address bits"):
            sprite.build_code(self.donor, self.base, recipe)

    @unittest.skipUnless((capture_dir("sprite10-12d-base-v1") / "s0.wram.bin").exists(),
                         "requires the sprite 10 baseline capture")
    def test_baseline_holds_the_placeholder(self):
        wram = (capture_dir("sprite10-12d-base-v1") / "s0.wram.bin").read_bytes()
        rows = [wram[0x9E+slot] for slot in range(12) if wram[0x14C8+slot]]
        self.assertTrue(rows)
        self.assertTrue(all(sprite == 0x00 for sprite in rows))

    def test_donor_parity_report(self):
        report = self.report()
        exact = report["exact_rooms"]
        self.assertEqual(sorted(exact), ["12d", "15B"])
        for room, samples in exact.items():
            self.assertTrue(samples["r2"]["rows_equal"], room)
            self.assertTrue(samples["r3"]["rows_equal"], room)
        self.assertTrue(exact["12d"]["r1"]["rows_equal"])
        dependent = report["dependent_rooms"]
        self.assertEqual(sorted(dependent), ["156", "157", "15C"])
        self.assertEqual(dependent["156"]["requires_slots"], [17])
        self.assertEqual(dependent["157"]["requires_slots"], [18, 19])
        self.assertEqual(dependent["15C"]["requires_slots"], [19, 20])
        self.assertGreater(report["module_view"]["page_instructions"], 10000)


if __name__ == "__main__":
    unittest.main()
