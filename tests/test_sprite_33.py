#!/usr/bin/env python3
"""Review gates for the sprite 33 gap recipe and target."""
import unittest

from sprite_gap_fixtures import SpriteGapChecks


class Sprite33ModuleTests(SpriteGapChecks, unittest.TestCase):
    slot = "33"
    source = "7hero"
    offset = 1607074
    raw = "0136000035a299440dae151dae150000"
    native_raw = "0136000035a299440daea71daea70000"
    rooms = ["0FE"]

    def test_review_pins(self):
        self.check_code(size=1328, states=10, variants=504)

    def test_mapping_keeps_low_bits(self):
        self.check_mapping("A7ADFE")

    def test_qualification_report(self):
        report = self.report()
        self.assertTrue(report["samples"]["r1"]["rows_equal"])
        self.assertTrue(report["samples"]["r3"]["rows_equal"])
        self.assertEqual(report["native_address"], "A7ADFE")
        self.assertGreater(report["module_view"]["page_instructions"], 10000)
        for row in report["samples"]["r1"]["native"]:
            self.assertEqual(row["custom"], 0x33)
            self.assertEqual(row["sprite"], 0x36)


if __name__ == "__main__":
    unittest.main()
