#!/usr/bin/env python3
"""Unit tests for BMPT v1 delta patching, bm_launcher, and Public Beta packaging."""
import hashlib
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import build_smw_delta as delta
import package_public_beta as package
from restoration_targets import ACTIVE_PRODUCT


# Each revision adds to the preceding set of required runtime bindings.
R43_PACKS = {"BM_NATIVE_CONTENT_PACK", "BM_SPRITE_GRAPHICS_PACK",
             "BM_SPRITE_GRAPHICS_PACK_2", "BM_SEVEN_CODE_PACK_50"}
R44_PACKS = R43_PACKS | {"BM_EXGFX_1B2_PACK"}
R45_PACKS = R44_PACKS | {"BM_EXGFX_R45_PACK"}
R46_PACKS = R45_PACKS | {"BM_ROOM1C5_R46_DATA_PACK", "BM_ROOM1C5_R46_CODE_PACK"}
BILINGUAL_PACKS = R46_PACKS | {"BM_LANG_R47_DATA_PACK", "BM_LANG_R47_CODE_PACK"}
R47_LANGUAGE_SHA = "dc88751479e1342c31da4fd292a8c371b4c792179de547439b258ee24f7b819a"
R49_LANGUAGE_SHA = "1fe91ec2d233cb300251461b93ca869fe3a6f5a641e32894f92e6c026a7cca3f"
R51_ROM_SHA = "be82cf49edd22a975fbce35ac7d570260494fc7812715fd2862f497504ce5948"


class PublicBetaPackageTests(unittest.TestCase):
    def test_synthetic_bmpt_round_trip_and_smc_header_strip(self):
        fake_base = bytes((i * 37 + 13) & 0xFF for i in range(delta.BASE_SIZE))
        # Patch BASE_SHA256 temporarily for synthetic test
        orig_sha = delta.BASE_SHA256
        delta.BASE_SHA256 = hashlib.sha256(fake_base).hexdigest()
        try:
            idx = delta.build_base_index(fake_base)
            # Construct a target containing: base slice + zero run + literal + another base slice
            target = (
                b"HEADER_LIT_"
                + fake_base[1000:5000]
                + (b"\x00" * 512)
                + b"MID_CUSTOM_BYTES_12345"
                + fake_base[200000:202048]
            )
            ops = delta.encode_stream(target, fake_base, idx)
            kinds = [op[0] for op in ops]
            self.assertIn(delta.OP_COPY, kinds)
            self.assertIn(delta.OP_ZERO, kinds)
            self.assertIn(delta.OP_LITERAL, kinds)

            # Build mini BMPT packet manually using the encoder output
            import struct
            pkt = bytearray()
            pkt += delta.MAGIC
            pkt += struct.pack("<I", delta.BASE_SIZE)
            pkt += bytes.fromhex(delta.BASE_SHA256)
            pkt += struct.pack("<I", 1)
            rel = b"data/rom.sfc"
            pkt += struct.pack("<H", len(rel)) + rel
            pkt += struct.pack("<I", len(target))
            pkt += hashlib.sha256(target).digest()
            pkt += struct.pack("<I", len(ops))
            for op in ops:
                if op[0] == delta.OP_COPY:
                    pkt += struct.pack("<BII", delta.OP_COPY, op[1], op[2])
                elif op[0] == delta.OP_ZERO:
                    pkt += struct.pack("<BI", delta.OP_ZERO, op[1])
                else:
                    pkt += struct.pack("<BI", delta.OP_LITERAL, len(op[1])) + op[1]
            pkt += hashlib.sha256(pkt).digest()

            # Verify headerless and 512-byte SMC headered inputs produce identical output
            out_raw = delta.apply_patch_bytes(fake_base, bytes(pkt))
            out_smc = delta.apply_patch_bytes(b"\xAA" * 512 + fake_base, bytes(pkt))
            self.assertEqual(out_raw["data/rom.sfc"], target)
            self.assertEqual(out_smc["data/rom.sfc"], target)

            # Corrupt 1 byte in patch -> must raise ValueError
            bad = bytearray(pkt)
            bad[60] ^= 0xFF
            with self.assertRaisesRegex(ValueError, "integrity"):
                delta.apply_patch_bytes(fake_base, bytes(bad))
        finally:
            delta.BASE_SHA256 = orig_sha

    def check_packs(self, target, count, required):
        path = ROOT / "local/restoration" / target / "rom.sfc"
        if not path.is_file():
            self.skipTest(f"{target} restoration files not present")
        packs = delta.collect_target_packs(target)
        self.assertEqual(len(packs), count)
        variables = {p["variable"] for p in packs}
        self.assertEqual(len(variables), count)
        self.assertTrue(required <= variables, f"missing packs: {required - variables}")
        readme = package.format_readme(target)
        self.assertIn(target, readme)
        self.assertIn(f"全部 {count} 个原生扩展资源包", readme)
        self.assertIn(f"all {count} native content packs", readme)
        return path.read_bytes(), packs, readme

    def test_collect_r43_packs_covers_all_65_runtime_variables(self):
        self.check_packs("demo11-native-product-r43", 65, R43_PACKS)

    def test_collect_r44_packs_covers_all_66_runtime_variables(self):
        self.check_packs("demo11-native-product-r44", 66, R44_PACKS)

    def test_collect_r45_packs_covers_all_67_runtime_variables(self):
        self.check_packs("demo11-native-product-r45", 67, R45_PACKS)

    def test_collect_r46_packs_covers_all_69_runtime_variables(self):
        self.check_packs("demo11-native-product-r46", 69, R46_PACKS)

    def test_bm_launcher_c_synthesizes_and_verifies_on_unicode_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            pkg = Path(tmp) / "鬼畜马里奥 LauncherTest"
            (pkg / "bin").mkdir(parents=True)
            (pkg / "config").mkdir()
            (pkg / "patch").mkdir()

            launcher = pkg / "bin/bm_launcher"
            subprocess.run(
                [
                    "gcc", "-O2", "-Wall", "-Wextra", "-Werror", "-std=c11",
                    f"-I{ROOT / 'local/upstream/snesrecomp/runner/src'}",
                    str(ROOT / "recomp/bm_release_launcher.c"),
                    str(ROOT / "local/upstream/snesrecomp/runner/src/sha256.c"),
                    "-o", str(launcher),
                ],
                check=True,
            )

            fake_base = bytes(((i * 73) ^ (i >> 3)) & 0xFF for i in range(delta.BASE_SIZE))
            fake_sha = hashlib.sha256(fake_base).hexdigest()
            rom_target = b"SYNTH_ROM_HEADER" + fake_base[4096:16384] + b"\x00" * 1024
            pack_target = b"SYNTH_PACK" + fake_base[32768:36864]

            idx = delta.build_base_index(fake_base)
            import struct
            pkt = bytearray()
            pkt += delta.MAGIC
            pkt += struct.pack("<I", delta.BASE_SIZE)
            pkt += bytes.fromhex(fake_sha)
            pkt += struct.pack("<I", 2)
            for rel_str, content in (("data/rom.sfc", rom_target), ("data/packs/p1.bin", pack_target)):
                ops = delta.encode_stream(content, fake_base, idx)
                rel_b = rel_str.encode()
                pkt += struct.pack("<H", len(rel_b)) + rel_b
                pkt += struct.pack("<I", len(content))
                pkt += hashlib.sha256(content).digest()
                pkt += struct.pack("<I", len(ops))
                for op in ops:
                    if op[0] == delta.OP_COPY:
                        pkt += struct.pack("<BII", delta.OP_COPY, op[1], op[2])
                    elif op[0] == delta.OP_ZERO:
                        pkt += struct.pack("<BI", delta.OP_ZERO, op[1])
                    else:
                        pkt += struct.pack("<BI", delta.OP_LITERAL, len(op[1])) + op[1]
            pkt += hashlib.sha256(pkt).digest()
            (pkg / "patch/brutalmario.bmpatch").write_bytes(bytes(pkt))
            (pkg / "config/packs.manifest").write_text(
                f"ROM\tdata/rom.sfc\t{len(rom_target)}\t{hashlib.sha256(rom_target).hexdigest()}\n"
                f"BM_TEST_PACK\tdata/packs/p1.bin\t{len(pack_target)}\t{hashlib.sha256(pack_target).hexdigest()}\n",
                encoding="utf-8",
            )

            # Without base ROM -> exit code 2
            r_miss = subprocess.run([str(launcher), "--setup-only"], capture_output=True, text=True)
            self.assertEqual(r_miss.returncode, 2)

            # With 512-byte SMC headered base ROM -> exit code 0 & exact bytes synthesized
            (pkg / "any_name_smw.smc").write_bytes(b"\x55" * 512 + fake_base)
            r_ok = subprocess.run([str(launcher), "--setup-only"], capture_output=True, text=True)
            self.assertEqual(r_ok.returncode, 0, r_ok.stderr)
            self.assertEqual((pkg / "data/rom.sfc").read_bytes(), rom_target)
            self.assertEqual((pkg / "data/packs/p1.bin").read_bytes(), pack_target)

            r_ver = subprocess.run([str(launcher), "--verify"], capture_output=True, text=True)
            self.assertEqual(r_ver.returncode, 0, r_ver.stderr)

            game = pkg / "bin/BrutalMario"
            game.write_text("#!/bin/sh\nexit 0\n")
            game.chmod(0o755)
            (pkg / "scripts").mkdir()
            (pkg / "saves").mkdir(exist_ok=True)
            save = pkg / "saves/save.srm"
            save.write_bytes(b"current")
            backup = pkg / "saves/save.srm.before-cheat"
            backup.write_bytes(b"previous")
            cmd = [str(launcher), "--complete-all"]
            self.assertNotEqual(subprocess.run(cmd, capture_output=True).returncode, 0)
            self.assertEqual(save.read_bytes(), b"current")
            (pkg / "scripts/cheat-complete-all.script").write_text("quit\n")
            subprocess.run(cmd, check=True, capture_output=True)
            self.assertFalse(save.exists())
            self.assertEqual(backup.read_bytes(), b"previous")
            self.assertEqual(Path(f"{backup}.1").read_bytes(), b"current")
            save.mkdir()
            self.assertNotEqual(subprocess.run(cmd, capture_output=True).returncode, 0)
            self.assertTrue(save.is_dir())

    def check_bilingual_package(self, target, *, expected_sha=None, language_sha=R49_LANGUAGE_SHA):
        rom, packs, readme = self.check_packs(target, 71, BILINGUAL_PACKS)
        digest = hashlib.sha256(rom).hexdigest()
        if expected_sha:
            self.assertEqual(digest, expected_sha)
        by_var = {p["variable"]: p for p in packs}
        self.assertEqual(by_var["BM_LANG_R47_DATA_PACK"]["sha256"], language_sha)
        expected = [f"ROM\tdata/rom.sfc\t{len(rom)}\t{digest}"]
        expected.extend(f"{p['variable']}\t{p['rel_path']}\t{p['size']}\t{p['sha256']}" for p in packs)
        lines = package.format_manifest_text(target).splitlines()
        self.assertCountEqual([line for line in lines if line and not line.startswith("#")], expected)
        return rom, packs, readme

    def check_roundtrip(self, target, rom, packs):
        base_name = "roms/Super Mario World (U) [!].smc"
        candidates = [ROOT.parent / base_name, (ROOT / "local").resolve().parent.parent / base_name]
        base = next((p for p in candidates if p.is_file()), None)
        if base is None:
            self.skipTest("US Super Mario World base ROM not present for live BMPT roundtrip")

        patch, stats = delta.build_patch_bytes(target, base)
        paths = {p["rel_path"] for p in packs}
        self.assertNotIn("data/rom.sfc", paths)
        paths.add("data/rom.sfc")
        self.assertEqual(stats["file_count"], len(paths))
        decoded = delta.apply_patch_bytes(base.read_bytes(), patch)
        self.assertEqual(set(decoded), paths)
        self.assertEqual(decoded["data/rom.sfc"], rom)
        for p in packs:
            self.assertEqual(decoded[p["rel_path"]], p["source_path"].read_bytes(), p["variable"])

    def check_initial_save(self, rom):
        self.assertEqual(rom[0x1EF0:0x1F06], bytes.fromhex("00000200020068009801680098010600190006001900"))

    def check_overworld_music(self, rom):
        for offset in (0x20D8A, 0x25BC8):
            self.assertEqual(rom[offset:offset + 7], bytes.fromhex("1e232225292726"))

    def test_r48_delta_patch_roundtrip_and_manifest(self):
        target = "demo11-native-product-r48"
        rom, packs, _ = self.check_bilingual_package(target, language_sha=R47_LANGUAGE_SHA)
        self.check_roundtrip(target, rom, packs)

    def test_r49_delta_patch_roundtrip_and_manifest(self):
        target = "demo11-native-product-r49"
        rom, packs, _ = self.check_bilingual_package(target)
        self.check_roundtrip(target, rom, packs)

    def test_r50_delta_patch_roundtrip_and_manifest(self):
        target = "demo11-native-product-r50"
        rom, packs, _ = self.check_bilingual_package(
            target, expected_sha="81ef0720233c18a2fa687f3d0d69768ce7c94904e21f00cceaed5379e88909a4",
        )
        self.check_initial_save(rom)
        self.check_roundtrip(target, rom, packs)

    def test_r51_delta_patch_roundtrip_and_manifest(self):
        target = "demo11-native-product-r51"
        rom, packs, _ = self.check_bilingual_package(target, expected_sha=R51_ROM_SHA)
        self.check_initial_save(rom)
        self.check_overworld_music(rom)
        self.check_roundtrip(target, rom, packs)

    def test_active_delta_patch_roundtrip_and_manifest(self):
        rom, packs, readme = self.check_bilingual_package(ACTIVE_PRODUCT, expected_sha=R51_ROM_SHA)
        self.check_initial_save(rom)
        self.check_overworld_music(rom)
        self.assertIn("widescreen", readme)
        self.assertIn("mods/preloaded/packages/", readme)
        self.check_roundtrip(ACTIVE_PRODUCT, rom, packs)


if __name__ == "__main__":
    unittest.main()
