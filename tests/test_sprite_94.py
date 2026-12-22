#!/usr/bin/env python3
"""Review gates for the sprite 94 gap recipe and target."""
import unittest

from sprite_gap_fixtures import SpriteGapChecks


class Sprite94ModuleTests(SpriteGapChecks, unittest.TestCase):
    slot = "94"
    source = "7hero"
    offset = 1608626
    raw = "013600073f8319645cb31771b3170000"
    native_raw = "013600073f8319645cb3a671b3a60000"
    rooms = ["0EF"]

    def test_review_pins(self):
        self.check_code(size=2096, states=25, variants=898)

    def test_mapping_keeps_low_bits(self):
        self.check_mapping("A6B34D")

    def test_qualification_report(self):
        report = self.report()
        self.assertTrue(report["samples"]["r2"]["rows_equal"])
        self.assertTrue(report["samples"]["r3"]["rows_equal"])
        self.assertEqual(report["native_address"], "A6B34D")
        self.assertGreater(report["module_view"]["page_instructions"], 10000)
        for row in report["samples"]["r2"]["native"]:
            self.assertEqual(row["custom"], 0x94)
            self.assertEqual(row["sprite"], 0x36)


if __name__ == "__main__":
    unittest.main()
