#!/usr/bin/env python3
"""Review gates for the sprite 12 gap recipe and target."""
import unittest

from sprite_gap_fixtures import SpriteGapChecks


class Sprite12ModuleTests(SpriteGapChecks, unittest.TestCase):
    slot = "12"
    source = "cheap-demo"
    offset = 1606546
    raw = "01361080388101046292168092160000"
    native_raw = "01361080388101046292ab8092ab0000"
    rooms = ["155", "157", "159", "15B", "15C"]

    def test_review_pins(self):
        audit = self.check_code(size=1358, states=17, variants=584)
        self.assertEqual(audit["source_bank_jsl_sites"], [])

    def test_mapping_keeps_low_bits(self):
        self.check_mapping("AB9253")

    def test_qualification_report(self):
        report = self.report()
        self.assertEqual(report["exact_room"], "155")
        for tag in ("r1", "r2", "r3", "r4"):
            self.assertTrue(report["samples"][tag]["rows_equal"], tag)
            for row in report["samples"][tag]["native"]:
                self.assertEqual(row["custom"], 0x12)
        self.assertEqual(sorted(report["rooms"]), ["155", "157", "159", "15B", "15C"])
        self.assertGreater(report["module_view"]["page_instructions"], 1000)


if __name__ == "__main__":
    unittest.main()
