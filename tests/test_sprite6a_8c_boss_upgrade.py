import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from capture_fixtures import capture_dir
from sprite_fixtures import SpriteChecks

R43_ROM = ROOT / "local/restoration/demo11-native-product-r43/rom.sfc"


class TestSprite6A8CBossUpgrade(SpriteChecks, unittest.TestCase):
    def test_sprite6a_boss_module_manifest_and_audit(self):
        self.check_module(
            "sprite6a-boss-module", donor="boss", parent=42, slot="6A",
            raw="013610003bab18401dc21e65c21e0000", native="013610003bab18401dc28765c2870000",
            source="1EC20E", address="87C20E", size=3385,
            calls="00F5B7 01802A 0187A7 01A7DC 01AB99 01B7B3 02A9DE 07F7D2 27FAF4",
        )

    def test_sprite8c_boss_module_manifest_and_audit(self):
        self.check_module(
            "sprite8c-boss-module", donor="boss", parent=42, slot="8C",
            raw="013600003503194448ac1362ac130000", native="013600003503194448ac8862ac880000",
            source="13AC37", address="88AC37", size=465,
            calls="01801A 019138 01A7DC 01B7B3 0285DF 27FAF4",
        )

    def test_product_r43_recipe_and_rom_derivation(self):
        self.check_records(
            43, {0x6A: "sprite6a-boss-module", 0x8C: "sprite8c-boss-module"},
            [
                {
                    "address": "188912",
                    "before": "013610003b8b1840f4be203fbf200000",
                    "after": "013610003bab18401dc28765c2870000",
                    "role": "Upgrade custom sprite slot 6A from older cheap-demo ROM copy ($20:BEF4 / $20:BF3F) to the 7hero/boss program in native bank 87 ($87:C21D / $87:C265).",
                },
                {
                    "address": "188B32",
                    "before": "0136000035031944a79a23c39a230000",
                    "after": "013600003503194448ac8862ac880000",
                    "role": "Upgrade custom sprite slot 8C from older cheap-demo ROM copy ($23:9AA7 / $23:9AC3) to the 7hero/boss program in native bank 88 ($88:AC48 / $88:AC62).",
                },
            ],
        )

    def test_runtime_captures_for_r43_6a_8c_and_0a(self):
        cap_0d8 = capture_dir("r43-room0d8-sprite6a")
        cap_16b = capture_dir("r43-room16b-sprite8c")
        cap_081 = capture_dir("r43-room081-sprite0a")
        donor_16b = capture_dir("type3-room16b-7hero-v1")
        old_16b = capture_dir("type3-room16b-native-v1")
        for directory in (cap_0d8, cap_16b, cap_081, donor_16b, old_16b):
            if not directory.is_dir():
                self.skipTest(f"missing historical capture {directory.name}")

        log_0d8 = (cap_0d8 / "run.log").read_text()
        self.assertIn("bank=87 resolutions=656004 executed_page_instructions=102017", log_0d8)
        w_later = (cap_0d8 / "existing_later.wram.bin").read_bytes()
        self.assertEqual(w_later[0x010B] | (w_later[0x010C] << 8), 0x0D8)
        self.assertEqual(w_later[0x14C8 + 2], 0x08)
        self.assertEqual(w_later[0x1AB9E + 2], 0x6A)
        self.assertEqual(w_later[0xC2 + 2], 0x10)

        log_16b = (cap_16b / "run.log").read_text()
        self.assertIn("bank=88 resolutions=248515 executed_page_instructions=41399", log_16b)
        w_r2 = (cap_16b / "r2.wram.bin").read_bytes()
        self.assertEqual(w_r2[0x010B] | (w_r2[0x010C] << 8), 0x16B)
        self.assertEqual(w_r2[0x14C8 + 6], 0x08)
        self.assertEqual(w_r2[0x1AB9E + 6], 0x8C)
        # With the 7hero/boss 8C program, actor 6 stops at ceiling Y=0x00C9 in state C2=0x01
        y_r43 = w_r2[0xD8 + 6] | (w_r2[0x14D4 + 6] << 8)
        self.assertEqual(y_r43, 0x00C9)
        self.assertEqual(w_r2[0xC2 + 6], 0x01)
        self.assertEqual(w_r2[0xAA + 6], 0x00)
        self.assertGreater(w_r2[0x15AC + 6], 0)

        w_donor = (donor_16b / "r2.wram.bin").read_bytes()
        y_donor = w_donor[0xD8 + 6] | (w_donor[0x14D4 + 6] << 8)
        self.assertEqual(y_r43, y_donor)
        self.assertEqual(w_r2[0xC2 + 6], w_donor[0xC2 + 6])
        self.assertEqual(w_r2[0xAA + 6], w_donor[0xAA + 6])

        w_old = (old_16b / "r2.wram.bin").read_bytes()
        y_old = w_old[0xD8 + 6] | (w_old[0x14D4 + 6] << 8)
        self.assertEqual(y_old, 0xFEE9)
        self.assertEqual(w_old[0xC2 + 6], 0x00)

        log_081 = (cap_081 / "run.log").read_text()
        self.assertIn("bank=86 resolutions=216495 executed_page_instructions=33952", log_081)

    def test_launchers_mount_product_r43_env(self):
        import subprocess
        import launch_native

        r43_bin = (
            ROOT
            / "local/build/demo11-native-product-r43"
            / "BrutalMarioDemo11ProductR43SNESRecomp"
        )
        if R43_ROM.is_file() and r43_bin.is_file():
            result = subprocess.run(
                [
                    sys.executable,
                    "tools/play_native_target.py",
                    "--target",
                    "demo11-native-product-r43",
                    "--print-env",
                ],
                cwd=ROOT,
                capture_output=True,
                text=True,
                check=True,
            )
            env_map = dict(
                line.split("=", 1)
                for line in result.stdout.splitlines()
                if line.startswith("BM_")
            )
            values = set(env_map.values())
            for expected_file in (
                "sprite6a-boss-code.bin",
                "sprite8c-boss-code.bin",
                "sprite0a-code.bin",
                "music-pack.bin",
            ):
                self.assertTrue(
                    any(val.endswith("/" + expected_file) for val in values),
                    f"missing {expected_file} in default launcher env",
                )
            launch_env = {
                k: v
                for k, v in launch_native.environment("demo11-native-product-r43").items()
                if k.startswith("BM_")
            }
            self.assertEqual(env_map, launch_env)


if __name__ == "__main__":
    unittest.main()
