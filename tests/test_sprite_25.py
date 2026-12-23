#!/usr/bin/env python3
"""Review gates for the sprite 25 gap recipe and target."""
import unittest

from sprite_gap_fixtures import SpriteGapChecks


class Sprite25ModuleTests(SpriteGapChecks, unittest.TestCase):
    slot = "25"
    source = "7hero"
    offset = 1606850
    raw = "012800073f019944acab2002ac200000"
    native_raw = "012800073f019944acaba802aca80000"
    rooms = ["154"]

    def test_review_pins(self):
        self.check_code(size=8801, states=69, variants=3040)

    def test_mapping_keeps_low_bits(self):
        self.check_mapping("A8AB9D")

    def test_qualification_report(self):
        report = self.report()
        self.assertEqual(report["native_address"], "A8AB9D")
        self.assertGreater(report["module_view"]["page_instructions"], 10000)
        self.assertEqual(report["fine"]["mode_onset_donor"], 240)
        self.assertEqual(report["fine"]["mode_onset_native"], 230)
        self.assertEqual(report["fine"]["onset_gap"], 10)
        self.assertEqual(report["fine"]["max_abs_y_lag"], 1)
        for tag in ("r1", "r2", "r3"):
            for row in report["samples"][tag]["native"]:
                self.assertEqual(row["custom"], 0x25)
                self.assertEqual(row["sprite"], 0x28)


if __name__ == "__main__":
    unittest.main()
