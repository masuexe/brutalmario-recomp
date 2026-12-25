#!/usr/bin/env python3
"""Tests for demo11-native-product-r53 custom sprite 7F ChangeMap16 fix (room 0A5)."""
import hashlib
import json
from pathlib import Path
import re
import sys
import tempfile
import unittest

TESTS_DIR = Path(__file__).resolve().parent
if str(TESTS_DIR) not in sys.path:
    sys.path.insert(0, str(TESTS_DIR))

from active_host import BINARY, ROOT, ROM_PATH, TARGET, run_session
import product_history as product
from practice_script import build_script
from sprite_replay import outputs

R51_SHA = "be82cf49edd22a975fbce35ac7d570260494fc7812715fd2862f497504ce5948"
SPRITE7F_FIXED_SHA = "7e39a5ed61fc97a9136341b086b65670699321b3835611353bfd00f598a59993"
SPRITE7F_FIXED_SIZE = 1513
BANK00_BEA8_BYTES = bytes.fromhex("a8bde8bd28be68be")


def _count_map16_tile(wram: bytes, tile: int) -> int:
    lo = tile & 0xFF
    hi = (tile >> 8) & 0xFF
    return sum(1 for off in range(0xC800, 0x10000) if wram[off] == lo and wram[0x10000 + off] == hi)


class ProductR53Sprite7FStaticTests(unittest.TestCase):
    def test_r53_config_replaces_sprite7f_manifest_and_preserves_rom(self):
        r52 = json.loads((ROOT / "config/restorations/demo11-native-product-r52.json").read_text())
        r53 = json.loads((ROOT / "config/restorations/demo11-native-product-r53.json").read_text())

        self.assertEqual(r53["id"], "demo11-native-product-r53")
        self.assertEqual(r53["target"], "Brutal Mario Demo11 Product R53")
        self.assertEqual(r53["base_restoration"], "demo11-native-product-r52")
        self.assertEqual(r53["parent_restoration"], "demo11-native-product-r52")
        self.assertEqual(r53["base_output"], {"size": 4194304, "sha256": R51_SHA})
        self.assertEqual(r53["output"], {"size": 4194304, "sha256": R51_SHA})
        self.assertEqual(r53["native_sprite_gap"]["extra_packs"], r52["native_sprite_gap"]["extra_packs"])
        self.assertEqual(r53["native_sprite_gap"]["frozen_manifests"], r53["native_sprite_gap"]["manifests"])

        old_m = r52["native_sprite_gap"]["manifests"]
        new_m = r53["native_sprite_gap"]["manifests"]
        self.assertEqual(len(new_m), len(old_m))
        changed = [i for i in range(len(old_m)) if old_m[i] != new_m[i]]
        self.assertEqual(changed, [34])
        self.assertEqual(old_m[34], "config/native-content/sprite7f-module.json")
        self.assertEqual(new_m[34], "config/native-content/sprite7f-map16-fix-module.json")

        r52_sym = (ROOT / "recomp/targets/demo11-native-product-r52/symbols.toml").read_text()
        r53_sym = (ROOT / "recomp/targets/demo11-native-product-r53/symbols.toml").read_text()
        self.assertEqual(r53_sym.replace("Product R53.", "Product R52.", 1), r52_sym)

    def test_active_product_carries_fixed_sprite7f_pack_and_bank00_table(self):
        cfg = json.loads((ROOT / "config/restorations" / f"{TARGET}.json").read_text())
        self.assertIn("config/native-content/sprite7f-map16-fix-module.json", cfg["native_sprite_gap"]["manifests"])
        self.assertNotIn("config/native-content/sprite7f-module.json", cfg["native_sprite_gap"]["manifests"])

        pack_path = ROOT / "local/restoration" / TARGET / "sprite7f-code.bin"
        if not pack_path.is_file() or not ROM_PATH.is_file():
            self.skipTest(f"Missing prepared {TARGET} assets")

        pack = pack_path.read_bytes()
        self.assertEqual(len(pack), SPRITE7F_FIXED_SIZE)
        self.assertEqual(hashlib.sha256(pack).hexdigest(), SPRITE7F_FIXED_SHA)
        # B4:A7AF..A7B3 sets DB=$00; B4:A7EF and B4:A7F4 must read $00:BEA8/$00:BEA9.
        base = 0xB4A2F1
        self.assertEqual(pack[0xB4A7AF - base : 0xB4A7B4 - base], bytes.fromhex("8ba90048ab"))
        self.assertEqual(pack[0xB4A7EF - base : 0xB4A7F2 - base], bytes.fromhex("bda8be"))
        self.assertEqual(pack[0xB4A7F4 - base : 0xB4A7F7 - base], bytes.fromhex("bda9be"))

        rom = ROM_PATH.read_bytes()
        self.assertEqual(rom[0x3EA8:0x3EB0], BANK00_BEA8_BYTES)

    def test_r52_to_r53_history_replay_and_drift_rejection(self):
        plan = product.Preparation("demo11-native-product-r53", "demo11-native-product-r52")
        self.assertEqual([cfg["id"] for _, cfg in plan.steps], ["demo11-native-product-r53"])
        self.assertEqual(len(plan.modules[53]), 1)
        self.assertEqual(plan.modules[53][0]["pack_file"], "sprite7f-code.bin")
        self.assertEqual(plan.modules[53][0]["sha256"], SPRITE7F_FIXED_SHA)

        # Drift in the pinned sprite7f-map16-fix-module recipe must be rejected.
        r52 = json.loads((ROOT / "config/restorations/demo11-native-product-r52.json").read_text())
        r53 = json.loads((ROOT / "config/restorations/demo11-native-product-r53.json").read_text())
        _, pairs = product.native_sprite_gap.settings("demo11-native-product-r53")
        bad_pairs = list(pairs)
        bad_path, bad_recipe = bad_pairs[34]
        bad_recipe = json.loads(json.dumps(bad_recipe))
        bad_recipe["code_patches"] = [{"address": "24A7EF", "before": "bda8be", "after": "bda8da"}]
        bad_pairs[34] = (bad_path, bad_recipe)
        with self.assertRaisesRegex(ValueError, "updated sprite recipe differs"):
            product.check_recipe(53, r53, r52, bad_pairs)


class ActiveSprite7FTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        if not BINARY.is_file():
            raise unittest.SkipTest(f"Missing active binary at {BINARY}")

    def test_room0a5_sprite7f_changemap16_creates_04ba_tiles(self):
        # Assisted room-transfer fixture: exercises sprite 7F's ChangeMap16 routine
        # in room 0A5, not ordinary unassisted traversal.
        script = (
            build_script(room=0x0A5, fast=True)
            + "dump entered\nwait 120\ndump f120\nwait 120\ndump f240\nquit\n"
        )
        with tempfile.TemporaryDirectory(prefix="bm-r53-sprite7f-") as tmp:
            proc, session = run_session(Path(tmp) / "room0a5", script, timeout=90)
            self.assertEqual(proc.returncode, 0, proc.stderr[-1000:])
            outputs(session, script.encode())
            log = (session / "run.log").read_text(encoding="utf-8", errors="replace")
            match = re.search(r"\[native-seven\] bank=B4 resolutions=(\d+) executed_page_instructions=(\d+)", log)
            self.assertIsNotNone(match, "bank B4 summary missing from run.log")
            self.assertGreater(int(match.group(1)), 0)
            self.assertGreater(int(match.group(2)), 0)

            counts = {}
            for tag in ("entered", "f120", "f240"):
                wram = (session / f"{tag}.wram.bin").read_bytes()
                self.assertEqual(wram[0x100], 0x14, f"{tag} left gameplay mode")
                self.assertEqual(int.from_bytes(wram[0x10B:0x10D], "little"), 0x0A5, f"{tag} wrong room")
                counts[tag] = _count_map16_tile(wram, 0x04BA)

            self.assertEqual(counts["entered"], 6)
            self.assertEqual(counts["f120"], 10)
            self.assertEqual(counts["f240"], 14)


if __name__ == "__main__":
    unittest.main()
