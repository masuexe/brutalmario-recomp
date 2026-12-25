#!/usr/bin/env python3
"""Tests for demo11-native-product-r54 legacy $21..$24 custom sprite music remaps."""
import hashlib
import json
from pathlib import Path
import re
import struct
import sys
import tempfile
import unittest

TESTS_DIR = Path(__file__).resolve().parent
if str(TESTS_DIR) not in sys.path:
    sys.path.insert(0, str(TESTS_DIR))

from active_host import BINARY, ROOT, ROM_PATH, TARGET, run_session
import product_history as product
from practice_script import build_script
from restore_star_world_1 import lorom
from sprite_replay import outputs

R51_SHA = "be82cf49edd22a975fbce35ac7d570260494fc7812715fd2862f497504ce5948"

# (manifest_index, pack_file, source_base, expected_pack_sha256, [(src_addr, old_byte, new_byte), ...])
REMAP_SPECS = (
    (
        1, "sprite11-code.bin", 0x1AB03C,
        "01f68de9ef42041291f55d058d17223cd29769168a634ad63629dae27b3e7110",
        ((0x1AB4BB, 0x23, 0xA3),),
    ),
    (
        2, "sprite12-code.bin", 0x169253,
        "7b7964e8688dedc9e8dc513f205d926a8c40c74e6193a08bbe825defad423af9",
        ((0x1692C9, 0x23, 0xA3),),
    ),
    (
        4, "sprite14-code.bin", 0x1D8000,
        "65fc0ed662f9b9e7316b8a41bb60e05b4792fbcf5be93fc58d991096cbaf8ca8",
        (
            (0x1D8288, 0x24, 0x4F),
            (0x1D85FE, 0x24, 0x4F),
            (0x1D8769, 0x21, 0x4C),
            (0x1D8897, 0x24, 0x4F),
            (0x1D898B, 0x21, 0x4C),
            (0x1D8B7C, 0x24, 0x4F),
            (0x1D8C87, 0x21, 0x4C),
        ),
    ),
    (
        10, "sprite92-code.bin", 0x24DEB3,
        "7a780c606910ea2e0c752d5a4190e12f8917b4bf0832d3237a7e21a3a9b142ab",
        ((0x24E057, 0x24, 0x9C),),
    ),
    (
        11, "spritea0-code.bin", 0x259AD8,
        "d8583f83dc88ca978e7376d42437fbcf4ce2a47b2a802a0d2756463358e92f29",
        ((0x25B5F8, 0x23, 0x9F),),
    ),
    (
        20, "sprite3f-code.bin", 0x22AC7A,
        "7d58aad236e740dd3c996cce5b0284982e2d450542339b289378bc9675d75cf5",
        ((0x22AD37, 0x21, 0xA4),),
    ),
    (
        33, "sprite2c-code.bin", 0x218000,
        "9e16528a91884d6e4244eeb16e7e1a56e901341982e855697e263b98b9c8ba36",
        ((0x21803F, 0x24, 0x2F),),
    ),
    (
        39, "sprite25-code.bin", 0x20AB9D,
        "24fb6bfa351ecbbef6abbe9c451822e64c8afca0fa5f0ec1ee09232ac8cff12f",
        ((0x20B016, 0x21, 0xA0), (0x20B831, 0x24, 0x78)),
    ),
    (
        40, "sprite33-code.bin", 0x15ADFE,
        "e5031180017a1b165fb22ad85715fe6b7ebb8156a9127b613a9a63532a4d3341",
        ((0x15AEB8, 0x23, 0xAC),),
    ),
)

ROM_TARGET_SLOTS = (0x2F, 0x4C, 0x78, 0x9C, 0x9F, 0xA0, 0xA3, 0xA4, 0xAC)


class ProductR54SpriteMusicStaticTests(unittest.TestCase):
    def test_r54_config_replaces_nine_manifests_and_preserves_rom(self):
        r53 = json.loads((ROOT / "config/restorations/demo11-native-product-r53.json").read_text())
        r54 = json.loads((ROOT / "config/restorations/demo11-native-product-r54.json").read_text())

        self.assertEqual(r54["id"], "demo11-native-product-r54")
        self.assertEqual(r54["target"], "Brutal Mario Demo11 Product R54")
        self.assertEqual(r54["base_restoration"], "demo11-native-product-r53")
        self.assertEqual(r54["parent_restoration"], "demo11-native-product-r53")
        self.assertEqual(r54["base_output"], {"size": 4194304, "sha256": R51_SHA})
        self.assertEqual(r54["output"], {"size": 4194304, "sha256": R51_SHA})
        self.assertEqual(r54["native_sprite_gap"]["extra_packs"], r53["native_sprite_gap"]["extra_packs"])
        self.assertEqual(r54["native_sprite_gap"]["frozen_manifests"], r54["native_sprite_gap"]["manifests"])

        old_m = r53["native_sprite_gap"]["manifests"]
        new_m = r54["native_sprite_gap"]["manifests"]
        self.assertEqual(len(new_m), len(old_m))
        changed = [i for i in range(len(old_m)) if old_m[i] != new_m[i]]
        self.assertEqual(changed, [spec[0] for spec in REMAP_SPECS])

        r53_sym = (ROOT / "recomp/targets/demo11-native-product-r53/symbols.toml").read_text()
        r54_sym = (ROOT / "recomp/targets/demo11-native-product-r54/symbols.toml").read_text()
        self.assertEqual(r54_sym.replace("Product R54.", "Product R53.", 1), r53_sym)

    def test_active_product_packs_carry_all_sixteen_music_remaps_and_valid_targets(self):
        active_dir = ROOT / "local/restoration" / TARGET
        if not ROM_PATH.is_file() or not (active_dir / "music-pack.bin").is_file():
            self.skipTest(f"Missing prepared {TARGET} assets")

        for _, pack_file, src_base, expected_sha, patches in REMAP_SPECS:
            pack = (active_dir / pack_file).read_bytes()
            self.assertEqual(hashlib.sha256(pack).hexdigest(), expected_sha, pack_file)
            for src_addr, _, new_byte in patches:
                off = src_addr - src_base
                self.assertEqual(
                    pack[off - 1 : off + 4],
                    bytes((0xA9, new_byte, 0x8D, 0xFB, 0x1D)),
                    f"{pack_file} @ {src_addr:06X}",
                )

        # Deferred sprite 25 phase-2 site (20B510, unported legacy $5A) remains untouched.
        s25 = (active_dir / "sprite25-code.bin").read_bytes()
        off_deferred = 0x20B510 - 0x20AB9D
        self.assertEqual(s25[off_deferred - 1 : off_deferred + 4], bytes.fromhex("a9238dfb1d"))

        # Every remapped target slot in ROM ($0F:E000) must be a valid ARAM $5400 upload.
        rom = ROM_PATH.read_bytes()
        table = lorom(0x0FE000)
        for slot in ROM_TARGET_SLOTS:
            addr = int.from_bytes(rom[table + slot * 3 : table + slot * 3 + 3], "big")
            self.assertNotEqual(addr, 0, f"slot {slot:02X} is null")
            roff = lorom(addr)
            cnt, base = struct.unpack_from("<HH", rom, roff)
            self.assertEqual(base, 0x5400, f"slot {slot:02X} ARAM base")
            self.assertGreater(cnt, 64, f"slot {slot:02X} payload too small")

        # Slot $4F (X vs. Zero) is backed by music-pack.bin region 0 at 46:8008.
        addr_4f = int.from_bytes(rom[table + 0x4F * 3 : table + 0x4F * 3 + 3], "big")
        self.assertEqual(addr_4f, 0x468008)
        mp = (active_dir / "music-pack.bin").read_bytes()
        self.assertEqual(mp[:4], b"STAR")
        cnt_4f, base_4f = struct.unpack_from("<HH", mp, 8)
        self.assertEqual(base_4f, 0x5400)
        self.assertGreater(cnt_4f, 64)

    def test_r53_to_r54_history_replay_and_drift_rejection(self):
        plan = product.Preparation("demo11-native-product-r54", "demo11-native-product-r53")
        self.assertEqual([cfg["id"] for _, cfg in plan.steps], ["demo11-native-product-r54"])
        self.assertEqual(len(plan.modules[54]), len(REMAP_SPECS))
        self.assertEqual(
            [m["pack_file"] for m in plan.modules[54]],
            [spec[1] for spec in REMAP_SPECS],
        )
        self.assertEqual(
            [m["sha256"] for m in plan.modules[54]],
            [spec[3] for spec in REMAP_SPECS],
        )

        # Drift in either a cheap-demo or boss updated sprite recipe must be rejected.
        r53 = json.loads((ROOT / "config/restorations/demo11-native-product-r53.json").read_text())
        r54 = json.loads((ROOT / "config/restorations/demo11-native-product-r54.json").read_text())
        _, pairs = product.native_sprite_gap.settings("demo11-native-product-r54")
        for tamper_idx in (1, 39):
            bad_pairs = list(pairs)
            bad_path, bad_recipe = bad_pairs[tamper_idx]
            bad_recipe = json.loads(json.dumps(bad_recipe))
            bad_recipe["code_patches"] = []
            bad_pairs[tamper_idx] = (bad_path, bad_recipe)
            with self.assertRaisesRegex(ValueError, "updated sprite recipe differs"):
                product.check_recipe(54, r54, r53, bad_pairs)


class ActiveSpriteMusicTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        if not BINARY.is_file():
            raise unittest.SkipTest(f"Missing active binary at {BINARY}")

    def test_room05b_sprite2c_init_requests_remapped_song_2f(self):
        # Assisted room-transfer fixture: verifies sprite 2C init in room 05B runs
        # bank 98 and requests remapped song $2F instead of legacy $24.
        script = (
            build_script(room=0x05B, fast=True)
            + "wait 60\ndump entered\nquit\n"
        )
        with tempfile.TemporaryDirectory(prefix="bm-r54-sprite2c-") as tmp:
            proc, session = run_session(Path(tmp) / "room05b", script, timeout=90)
            self.assertEqual(proc.returncode, 0, proc.stderr[-1000:])
            outputs(session, script.encode())
            log = (session / "run.log").read_text(encoding="utf-8", errors="replace")
            match = re.search(r"\[native-seven\] bank=98 resolutions=(\d+) executed_page_instructions=(\d+)", log)
            self.assertIsNotNone(match, "bank 98 summary missing from run.log")
            self.assertGreater(int(match.group(1)), 0)
            self.assertGreater(int(match.group(2)), 0)

            wram = (session / "entered.wram.bin").read_bytes()
            self.assertEqual(wram[0x100], 0x14, "left gameplay mode")
            self.assertEqual(int.from_bytes(wram[0x10B:0x10D], "little"), 0x05B, "wrong room")
            # Modern Demo 1-1 music driver uploads custom song $2F ($7E:C110) and plays slot $20 ($1DFF).
            self.assertEqual(wram[0xC110], 0x2F, f"expected custom song 0x2F in $7E:C110, got 0x{wram[0xC110]:02X}")
            self.assertEqual(wram[0x1DFF], 0x20, f"expected SPC command 0x20 in $1DFF, got 0x{wram[0x1DFF]:02X}")
            self.assertEqual(wram[0x1DFB], 0x00, "expected $1DFB to be consumed")


if __name__ == "__main__":
    unittest.main()
