#!/usr/bin/env python3
"""Tests for demo11-native-product-r47 bilingual recipe, packs, launchers, and packaging."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import audit_localization
import build_smw_delta
import native_sprite_gap
import package_public_beta as ppb
import prepare_product_r47 as r47
import prepare_product_r49 as r49
from restoration_targets import ACTIVE_PRODUCT, RESTORATIONS


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


class ProductR47MultilangTests(unittest.TestCase):
    def test_r47_config_descends_cleanly_from_r46_with_pinned_packs(self):
        cfg_path = ROOT / "config/restorations/demo11-native-product-r47.json"
        self.assertTrue(cfg_path.is_file(), "missing tracked r47 recipe")
        cfg = json.loads(cfg_path.read_text())
        self.assertEqual(cfg["id"], "demo11-native-product-r47")
        self.assertEqual(cfg["parent_restoration"], "demo11-native-product-r46")
        self.assertEqual(cfg["base_restoration"], "demo11-native-product-r46")
        self.assertEqual(cfg["base_output"]["sha256"], r47.R46_SHA)

        extra = {p["variable"]: p for p in cfg["native_sprite_gap"]["extra_packs"]}
        self.assertIn("BM_LANG_R47_DATA_PACK", extra)
        self.assertIn("BM_LANG_R47_CODE_PACK", extra)
        self.assertEqual(extra["BM_LANG_R47_DATA_PACK"]["address"], "D58000")
        self.assertEqual(extra["BM_LANG_R47_DATA_PACK"]["source"], r47.PACK_SOURCE)
        self.assertEqual(r47.PACK_SOURCE, "local/native-modules/lang-r47-v1")
        self.assertFalse(extra["BM_LANG_R47_DATA_PACK"]["executable"])
        self.assertEqual(extra["BM_LANG_R47_DATA_PACK"]["size"], r47.EXPECTED_BMLG_SIZE)
        self.assertEqual(extra["BM_LANG_R47_DATA_PACK"]["sha256"], r47.EXPECTED_BMLG_SHA)

        self.assertEqual(extra["BM_LANG_R47_CODE_PACK"]["address"], "908000")
        self.assertTrue(extra["BM_LANG_R47_CODE_PACK"]["executable"])
        self.assertEqual(extra["BM_LANG_R47_CODE_PACK"]["size"], r47.CODE_PACK_SIZE)

        code_blob, entrypoints = r47.build_code_pack_and_entrypoints()
        self.assertEqual(len(code_blob), 4096)
        self.assertEqual(sha(code_blob), extra["BM_LANG_R47_CODE_PACK"]["sha256"])
        self.assertEqual(code_blob[0x0FF0:0x1000], b"\x00" * 16)
        self.assertEqual(len(cfg["code_patches"]), 8)
        patched_addrs = {p["address"] for p in cfg["code_patches"]}
        self.assertEqual(
            patched_addrs,
            {"0005D4", "003A28", "01BB20", "01BB90", "01BBC9", "02B11D", "1FE296", "1FE44D"},
        )
        self.assertTrue(set(entrypoints).issuperset({
            "nmi_upload_ja_gfx02a",
            "nmi_upload_en_gfx02a",
            "hook_ow_level_name",
            "hook_msg_entry",
            "hook_msg_render",
            "hook_msg_close",
            "hook_room1c5_init",
            "hook_room14d_exit",
            "hook_gfx_decompress",
            "hook_title_stripe",
        }))

    def test_code_pack_uses_nmi_vblank_dma_never_midframe_420b(self):
        code_blob, entrypoints = r47.build_code_pack_and_entrypoints()
        nmi_start = entrypoints["nmi_upload_ja_gfx02a"] - r47.CODE_PACK_ADDRESS
        # Find the single LDA #$04; STA $420B inside the NMI VBlank helper only.
        dma_seq = bytes.fromhex("a9048d0b42")
        hits = []
        pos = 0
        while True:
            idx = code_blob.find(dma_seq, pos)
            if idx < 0:
                break
            hits.append(idx)
            pos = idx + 1
        self.assertEqual(len(hits), 1)
        self.assertGreaterEqual(hits[0], nmi_start)
        self.assertLess(hits[0], entrypoints["hook_ow_level_name"] - r47.CODE_PACK_ADDRESS)
        # Ensure $10:D8D0 NMI queue helper is referenced twice (ja + en).
        self.assertEqual(code_blob.count(bytes.fromhex("22d0d810")), 2)

        # Verify Mazo hook_msg_entry matches 0x191 -> $1426==2 (hdr+0x2E) and 0x192 -> $1426==1 (hdr+0x2C).
        msg_entry_off = entrypoints["hook_msg_entry"] - r47.CODE_PACK_ADDRESS
        msg_render_off = entrypoints["hook_msg_render"] - r47.CODE_PACK_ADDRESS
        msg_entry_slice = code_blob[msg_entry_off:msg_render_off]
        idx_191_cmp = msg_entry_slice.index(bytes.fromhex("e220ad2614c902"))
        idx_191_hdr = msg_entry_slice.index(bytes.fromhex("af2e80d5"))
        idx_192_cmp = msg_entry_slice.index(bytes.fromhex("e220ad2614c901"))
        idx_192_hdr = msg_entry_slice.index(bytes.fromhex("af2c80d5"))
        self.assertLess(idx_191_cmp, idx_191_hdr)
        self.assertLess(idx_191_hdr, idx_192_cmp)
        self.assertLess(idx_192_cmp, idx_192_hdr)

    def test_native_sprite_gap_header_and_lle_only_forbidden_bank_handling(self):
        r47_hdr = native_sprite_gap.header("demo11-native-product-r47")
        self.assertIn("#define BM_LANG_R47_SUPPORT 1", r47_hdr)
        self.assertIn("BM_LANG_R47_DATA_PACK", r47_hdr)
        self.assertIn("BM_LANG_R47_CODE_PACK", r47_hdr)

        r46_hdr = native_sprite_gap.header("demo11-native-product-r46")
        self.assertNotIn("BM_LANG_R47_SUPPORT", r46_hdr)

        # Verify configure() allows lle_only nodes in bank $90 (e.g. 9083B7:M1X1)
        # while still rejecting AOT-compiled nodes in mapped banks ($90, $D5).
        feature = native_sprite_gap.identity("demo11-native-product-r47")
        forged = {int(pack["address"], 16) >> 16 for pack in feature["packs"]}
        self.assertIn(0x90, forged)
        self.assertIn(0xD5, forged)
        with tempfile.TemporaryDirectory(prefix="bm-r47-aot-") as folder:
            exp = Path(folder)
            manifest = exp / "src/gen/program_manifest.json"
            manifest.parent.mkdir(parents=True)
            manifest.write_text(json.dumps({
                "nodes": {
                    "908000:M1X1": {"disposition": "aot"},
                }
            }))
            with self.assertRaisesRegex(ValueError, "forbids AOT"):
                native_sprite_gap.configure(exp, "Synthetic", "demo11-native-product-r47")

    def test_collect_r47_packs_covers_71_unique_variables(self):
        r47_rom = ROOT / "local/restoration/demo11-native-product-r47/rom.sfc"
        if not r47_rom.is_file():
            self.skipTest("demo11-native-product-r47 restoration files not present")
        packs = build_smw_delta.collect_target_packs("demo11-native-product-r47")
        self.assertEqual(len(packs), 71)
        variables = {p["variable"] for p in packs}
        self.assertEqual(len(variables), 71)
        self.assertIn("BM_LANG_R47_DATA_PACK", variables)
        self.assertIn("BM_LANG_R47_CODE_PACK", variables)

    def test_target_promoted_and_launchers_expose_lang_flags(self):
        self.assertIn("demo11-native-product-r47", RESTORATIONS)
        self.assertEqual(
            RESTORATIONS["demo11-native-product-r47"]["binary"],
            "BrutalMarioDemo11ProductR47SNESRecomp",
        )
        self.assertIn("demo11-native-product-r48", RESTORATIONS)
        self.assertEqual(
            RESTORATIONS["demo11-native-product-r48"]["binary"],
            "BrutalMarioDemo11ProductR48SNESRecomp",
        )
        self.assertIn("demo11-native-product-r49", RESTORATIONS)
        self.assertEqual(
            RESTORATIONS["demo11-native-product-r49"]["binary"],
            "BrutalMarioDemo11ProductR49SNESRecomp",
        )
        self.assertIn("demo11-native-product-r50", RESTORATIONS)
        self.assertEqual(
            RESTORATIONS["demo11-native-product-r50"]["binary"],
            "BrutalMarioDemo11ProductR50SNESRecomp",
        )
        self.assertIn("demo11-native-product-r51", RESTORATIONS)
        self.assertEqual(
            RESTORATIONS["demo11-native-product-r51"]["binary"],
            "BrutalMarioDemo11ProductR51SNESRecomp",
        )
        launchers = ("launch_native.py", "play_native_target.py", "play_native_cheats.py")
        for script in (*launchers, "build_smw_delta.py", "package_public_beta.py"):
            res = subprocess.run(
                [sys.executable, str(ROOT / "tools" / script), "--help"],
                cwd=ROOT,
                capture_output=True,
                text=True,
                check=True,
            )
            self.assertIn(f"(default {ACTIVE_PRODUCT})", " ".join(res.stdout.split()), script)
            if script in launchers:
                self.assertIn("--lang {en,ja,auto}", res.stdout, script)

    def test_public_beta_config_and_bilingual_readme(self):
        for plat in ("linux", "windows"):
            ini = ppb.format_config_ini(plat)
            self.assertIn("[General]", ini)
            self.assertIn("Language=auto", ini)

        readme = ppb.format_readme("demo11-native-product-r47")
        self.assertIn("全部 71 个原生扩展资源包", readme)
        self.assertIn("all 71 native content packs", readme)
        self.assertIn("lang [en|ja|auto|toggle]", readme)
        self.assertIn("GAME SETTINGS", readme)
        self.assertIn("--lang en|ja|auto", readme)
        self.assertIn("Language=auto", readme)


class ProductR49Demo7OwTests(unittest.TestCase):
    """Verify cumulative r49 target (r48 Room 0x116 fix + 71 Demo 7 EN Overworld names)."""

    def test_r49_config_lineage_symbols_and_lang_v2_packs(self):
        r48_cfg = json.loads((ROOT / "config/restorations/demo11-native-product-r48.json").read_text())
        r49_cfg = json.loads((ROOT / "config/restorations/demo11-native-product-r49.json").read_text())
        self.assertEqual(r49_cfg["id"], "demo11-native-product-r49")
        self.assertEqual(r49_cfg["target"], "Brutal Mario Demo11 Product R49")
        self.assertEqual(r49_cfg["parent_restoration"], "demo11-native-product-r48")
        self.assertEqual(r49_cfg["base_restoration"], "demo11-native-product-r48")
        self.assertEqual(r49_cfg["base_output"], {"size": 4194304, "sha256": r49.R48_SHA})
        self.assertEqual(r49_cfg["output"], {"size": 4194304, "sha256": r49.R48_SHA})
        self.assertEqual(
            r49_cfg["native_sprite_gap"]["frozen_manifests"],
            r49_cfg["native_sprite_gap"]["manifests"],
        )
        self.assertEqual(r49_cfg["native_sprite_gap"]["extra_patches"], [])
        self.assertEqual(r49_cfg["code_patches"], [])

        extra = {p["variable"]: p for p in r49_cfg["native_sprite_gap"]["extra_packs"]}
        self.assertEqual(extra["BM_LANG_R47_DATA_PACK"]["source"], "local/native-modules/lang-r47-v2")
        self.assertEqual(extra["BM_LANG_R47_DATA_PACK"]["size"], r49.EXPECTED_BMLG_SIZE)
        self.assertEqual(extra["BM_LANG_R47_DATA_PACK"]["sha256"], r49.EXPECTED_BMLG_SHA)
        self.assertEqual(extra["BM_LANG_R47_CODE_PACK"]["source"], "local/native-modules/lang-r47-v2")
        self.assertEqual(extra["BM_LANG_R47_CODE_PACK"]["sha256"], r49.EXPECTED_CODE_SHA)

        # Every non-localization pack in r49 must remain identical to r48.
        r48_other = [p for p in r48_cfg["native_sprite_gap"]["extra_packs"] if not p["variable"].startswith("BM_LANG_R47_")]
        r49_other = [p for p in r49_cfg["native_sprite_gap"]["extra_packs"] if not p["variable"].startswith("BM_LANG_R47_")]
        self.assertEqual(r49_other, r48_other)

        r49_hdr = native_sprite_gap.header("demo11-native-product-r49")
        self.assertIn("#define BM_LANG_R47_SUPPORT 1", r49_hdr)
        self.assertIn(",".join(str(b) for b in bytes.fromhex(r49.EXPECTED_BMLG_SHA)), r49_hdr)

        r48_sym = (ROOT / "recomp/targets/demo11-native-product-r48/symbols.toml").read_text()
        r49_sym = (ROOT / "recomp/targets/demo11-native-product-r49/symbols.toml").read_text()
        self.assertEqual(r49_sym.replace("Product R49", "Product R48", 1), r48_sym)

        packs = build_smw_delta.collect_target_packs("demo11-native-product-r49")
        self.assertEqual(len(packs), 71)
        self.assertEqual(len({p["variable"] for p in packs}), 71)


if __name__ == "__main__":
    unittest.main()
