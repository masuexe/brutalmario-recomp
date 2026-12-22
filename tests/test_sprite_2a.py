#!/usr/bin/env python3
"""Review gates for the sprite 2A gap recipe and target."""
import unittest

from sprite_gap_fixtures import SpriteGapChecks
import prepare_sprite_module as sprite


class Sprite2AModuleTests(SpriteGapChecks, unittest.TestCase):
    slot = "2a"
    source = "7hero"
    offset = 1606930
    raw = "0136000035a299440f80228d80220000"
    native_raw = "0136000035a299440f80a98d80a90000"
    rooms = ["0FF"]

    def test_review_pins(self):
        code, audit = sprite.build_code(self.donor, self.base, self.recipe)
        self.assertEqual(len(code), 28478)
        self.assertEqual(len(audit["reviewed_dispatch_tables"]), 3)
        self.assertEqual([table["count"] for table in audit["reviewed_dispatch_tables"]],
                         [35, 23, 21])
        self.assertEqual(len(audit["source_bank_jsl_sites"]), 39)
        self.assertEqual(audit["outside_calls"], self.recipe["external_calls"])

    def test_patches_keep_low_bits(self):
        self.assertEqual(len(self.recipe["code_patches"]), 39)
        for patch in self.recipe["code_patches"]:
            self.assertEqual(patch["before"][:6], patch["after"][:6])
            self.assertEqual(patch["before"][6:], "22")
            self.assertEqual(patch["after"][6:], "a9")
        self.assertEqual(self.recipe["code"]["native_address"], "A98000")

    def test_qualification_report(self):
        report = self.report()
        self.assertTrue(report["samples"]["r1"]["rows_equal"])
        self.assertEqual(report["native_address"], "A98000")
        self.assertEqual(report["code_patches"], 39)
        self.assertEqual(report["dispatch_tables"], 3)
        self.assertGreater(report["module_view"]["page_instructions"], 10000)
        for row in report["samples"]["r1"]["native"]:
            self.assertEqual(row["custom"], 0x2A)
            self.assertEqual(row["sprite"], 0x36)


if __name__ == "__main__":
    unittest.main()
