#!/usr/bin/env python3
"""Review gates for the sprite 11 gap recipe and target."""
import unittest

from sprite_gap_fixtures import SpriteGapChecks


class Sprite11ModuleTests(SpriteGapChecks, unittest.TestCase):
    slot = "11"
    source = "cheap-demo"
    offset = 1606530
    raw = "01360000f8a22d454bb01a06b11a0000"
    native_raw = "01360000f8a22d454bb0aa06b1aa0000"
    rooms = ["155", "156", "158", "159"]

    def test_review_pins(self):
        audit = self.check_code(size=5032, states=54, variants=2037)
        self.assertEqual(audit["source_bank_jsl_sites"], [])

    def test_mapping_keeps_low_bits(self):
        self.check_mapping("AAB03C")

    def test_qualification_report(self):
        report = self.report()
        self.assertEqual(report["exact_room"], "158")
        for tag in ("r1", "r2", "r3"):
            self.assertTrue(report["samples"][tag]["rows_equal"], tag)
            for row in report["samples"][tag]["native"]:
                self.assertEqual(row["custom"], 0x11)
                self.assertEqual(row["sprite"], 0x36)
        self.assertEqual(sorted(report["dependent_rooms"]), ["156", "158"])
        self.assertGreater(report["module_view"]["page_instructions"], 10000)


if __name__ == "__main__":
    unittest.main()
