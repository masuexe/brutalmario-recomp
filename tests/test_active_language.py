#!/usr/bin/env python3
"""Check active language switching, fallback and countdown graphics."""
import hashlib
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import native_sprite_gap
import package_public_beta as ppb
from restore_star_world_1 import graphics_pointer, lz2
from restoration_targets import ACTIVE_PRODUCT, RESTORATIONS


class ActiveLanguageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.binary = ROOT / "local/build" / ACTIVE_PRODUCT / RESTORATIONS[ACTIVE_PRODUCT]["binary"]
        cls.rom = ROOT / "local/restoration" / ACTIVE_PRODUCT / "rom.sfc"
        if not cls.binary.is_file() or not cls.rom.is_file():
            raise unittest.SkipTest("active native binary not built yet")
        cls.bmlg = (cls.rom.parent / "lang-r47-data.bin").read_bytes()
        if hashlib.sha256(cls.bmlg).hexdigest() != "1fe91ec2d233cb300251461b93ca869fe3a6f5a641e32894f92e6c026a7cca3f":
            raise ValueError("active language pack differs from reviewed banner and font reference")

    def test_headless_en_ja_title_vram(self):
        binary, rom = self.binary, self.rom
        bmlg = self.bmlg
        ja_028_off, ja_02a_off, ja_02b_off = struct.unpack_from("<HHH", bmlg, 0x0C)
        en_028_off, en_02a_off, en_02b_off = struct.unpack_from("<HHH", bmlg, 0x12)
        expected_ja_028 = bmlg[ja_028_off : ja_028_off + 2048]
        expected_ja_02a = bmlg[ja_02a_off : ja_02a_off + 2048]
        expected_ja_02b = bmlg[ja_02b_off : ja_02b_off + 2048]
        expected_en_028 = bmlg[en_028_off : en_028_off + 2048]
        expected_en_02a = bmlg[en_02a_off : en_02a_off + 2048]
        expected_en_02b = bmlg[en_02b_off : en_02b_off + 2048]

        env_base = os.environ.copy()
        env_base.update(SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy", SNESRECOMP_REWIND="0")
        native_sprite_gap.environment(ACTIVE_PRODUCT, env_base)

        with tempfile.TemporaryDirectory(prefix="bm-active-smoke-") as tmp:
            tmp_path = Path(tmp)
            script = tmp_path / "title.script"
            # Boot 600 frames to settle on Title Screen, dump VRAM/WRAM, then start New Game -> 0x1C5.
            script.write_text(
                "turbo on\nwait 600\ndump title\npress start 2\nwait 180\npress start 2\nwait 180\ndump intro\nquit\n"
            )
            cfg = tmp_path / "config.ini"
            cfg.write_text(ppb.format_config_ini("linux"))

            for lang, exp_028, exp_02a, exp_02b in (
                ("en", expected_en_028, expected_en_02a, expected_en_02b),
                ("ja", expected_ja_028, expected_ja_02a, expected_ja_02b),
            ):
                dump_dir = tmp_path / f"dump_{lang}"
                dump_dir.mkdir()
                env = dict(env_base)
                env["BM_LANG"] = lang
                env["SNESRECOMP_DUMP_DIR"] = str(dump_dir)
                res = subprocess.run(
                    [
                        str(binary),
                        "--no-launcher",
                        "--config",
                        str(cfg),
                        "--rom",
                        str(rom),
                        "--script",
                        str(script),
                    ],
                    cwd=dump_dir,
                    env=env,
                    capture_output=True,
                    text=True,
                    timeout=30,
                )
                self.assertEqual(res.returncode, 0, f"{lang}: {res.stderr}\n{res.stdout}")
                title_vram_path = dump_dir / "title.vram.bin"
                self.assertTrue(title_vram_path.is_file(), f"missing title.vram.bin for {lang}")
                title_vram = title_vram_path.read_bytes()
                self.assertEqual(len(title_vram), 65536)
                # PPU VRAM byte offsets: word $4000 -> byte $8000, $4800 -> $9000, $4C00 -> $9800.
                self.assertEqual(title_vram[0x8000 : 0x8000 + 2048], exp_028, f"{lang} Title GFX 0x28 mismatch")
                self.assertEqual(title_vram[0x9000 : 0x9000 + 2048], exp_02a, f"{lang} Title GFX 0x2A mismatch")
                self.assertEqual(title_vram[0x9800 : 0x9800 + 2048], exp_02b, f"{lang} Title GFX 0x2B mismatch")

                # Verify Room 0x1C5 intro cutscene loads Japanese GFX 0x2A in BOTH EN and JA modes!
                intro_vram = (dump_dir / "intro.vram.bin").read_bytes()
                intro_wram = (dump_dir / "intro.wram.bin").read_bytes()
                room = intro_wram[0x010B] | (intro_wram[0x010C] << 8)
                self.assertIn(room, (0x01C5, 0x014B, 0x014C, 0x014D), f"{lang}: got 0x{room:03X}")
                self.assertEqual(intro_vram[0x9000 : 0x9000 + 2048], expected_ja_02a, f"{lang} 0x1C5 GFX 0x2A mismatch")

    def test_headless_demo7_ow_en_ja_and_jp_fallback(self):
        binary, rom, bmlg = self.binary, self.rom, self.bmlg
        ja_02a_off = struct.unpack_from("<H", bmlg, 0x0E)[0]
        en_02a_off = struct.unpack_from("<H", bmlg, 0x14)[0]
        ja_ow_off, en_ow_off, ow_flags_off = struct.unpack_from("<HHH", bmlg, 0x18)
        expected_ja_02a = bmlg[ja_02a_off : ja_02a_off + 2048]
        expected_en_02a = bmlg[en_02a_off : en_02a_off + 2048]

        for en_slot in (0x28, 0x2A, 0x13, 0x5E):
            self.assertEqual(bmlg[ow_flags_off + en_slot], 0)
        self.assertEqual(bmlg[ow_flags_off + 0x10], 1)

        env_base = os.environ.copy()
        env_base.update(SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy", SNESRECOMP_REWIND="0")
        native_sprite_gap.environment(ACTIVE_PRODUCT, env_base)

        ow_probe_script = (
            (ROOT / "recomp/inputs/cheat-complete-all.script").read_text()
            + "\nturbo on\n"
            + "dump ow28\n"
            + "poke 1f11 0000\npoke 1f17 5800d8015800d801\npoke 1f1f 05001d0005001d00\npoke 0100 0b\nwait 240\nuntil 0100 == 0e 600\nwait 30\ndump ow2a\n"
            + "poke 1f11 0101\npoke 1f17 1800680018006800\npoke 1f1f 0100060001000600\npoke 0100 0b\nwait 240\nuntil 0100 == 0e 600\nwait 30\ndump ow13\n"
            + "poke 1f11 0000\npoke 1f17 1800b8011800b801\npoke 1f1f 01001b0001001b00\npoke 0100 0b\nwait 240\nuntil 0100 == 0e 600\nwait 30\ndump ow10\n"
            + "poke 1f11 0000\npoke 1f17 a8010801a8010801\npoke 1f1f 1a0010001a001000\npoke 0100 0b\nwait 240\nuntil 0100 == 0e 600\nwait 30\ndump ow5e\n"
            + "turbo off\nquit\n"
        )
        ja_script = (ROOT / "recomp/inputs/cheat-complete-all.script").read_text() + "\ndump ow28\nquit\n"

        with tempfile.TemporaryDirectory(prefix="bm-active-ow-") as tmp:
            tmp_path = Path(tmp)
            cfg = tmp_path / "config.ini"
            cfg.write_text(ppb.format_config_ini("linux"))

            # 1. EN run across 0x28, 0x2A, 0x13, 0x10 (JP auto-fallback), and 0x5E (EN recovery)
            en_dir = tmp_path / "dump_en"
            en_dir.mkdir()
            (en_dir / "saves").mkdir()
            en_script_path = tmp_path / "ow_en.script"
            en_script_path.write_text(ow_probe_script)
            env_en = dict(env_base)
            env_en["BM_LANG"] = "en"
            env_en["SNESRECOMP_DUMP_DIR"] = str(en_dir)
            res_en = subprocess.run(
                [str(binary), "--no-launcher", "--config", str(cfg), "--rom", str(rom), "--script", str(en_script_path)],
                cwd=en_dir,
                env=env_en,
                capture_output=True,
                text=True,
                timeout=60,
            )
            self.assertEqual(res_en.returncode, 0, f"en: {res_en.stderr}\n{res_en.stdout}")

            for tag, slot, exp_02a in (
                ("ow28", 0x28, expected_en_02a),
                ("ow2a", 0x2A, expected_en_02a),
                ("ow13", 0x13, expected_en_02a),
                ("ow10", 0x10, expected_ja_02a),
                ("ow5e", 0x5E, expected_en_02a),
            ):
                ow_wram = (en_dir / f"{tag}.wram.bin").read_bytes()
                ow_vram = (en_dir / f"{tag}.vram.bin").read_bytes()
                self.assertEqual(ow_wram[0x0100], 0x0E, f"{tag}: mode 0x{ow_wram[0x0100]:02X}")
                self.assertEqual(ow_vram[0x9000 : 0x9000 + 2048], exp_02a, f"{tag} GFX 0x2A mismatch")
                banner_words = struct.unpack_from("<19H", ow_vram, 0x508B * 2)
                banner_tiles = bytes(w & 0xFF for w in banner_words)
                expected_banner = bmlg[en_ow_off + slot * 19 : en_ow_off + (slot + 1) * 19]
                self.assertEqual(banner_tiles, expected_banner, f"{tag} 0x{slot:02X} banner mismatch")
                self.assertTrue(all((w >> 8) == 0x39 for w in banner_words))

            # 2. JA run confirming 0x28 renders Japanese boss banner + ja_gfx02a
            ja_dir = tmp_path / "dump_ja"
            ja_dir.mkdir()
            (ja_dir / "saves").mkdir()
            ja_script_path = tmp_path / "ow_ja.script"
            ja_script_path.write_text(ja_script)
            env_ja = dict(env_base)
            env_ja["BM_LANG"] = "ja"
            env_ja["SNESRECOMP_DUMP_DIR"] = str(ja_dir)
            res_ja = subprocess.run(
                [str(binary), "--no-launcher", "--config", str(cfg), "--rom", str(rom), "--script", str(ja_script_path)],
                cwd=ja_dir,
                env=env_ja,
                capture_output=True,
                text=True,
                timeout=60,
            )
            self.assertEqual(res_ja.returncode, 0, f"ja: {res_ja.stderr}\n{res_ja.stdout}")
            ja_wram = (ja_dir / "ow28.wram.bin").read_bytes()
            ja_vram = (ja_dir / "ow28.vram.bin").read_bytes()
            self.assertEqual(ja_wram[0x0100], 0x0E)
            self.assertEqual(ja_vram[0x9000 : 0x9000 + 2048], expected_ja_02a)
            ja_words = struct.unpack_from("<19H", ja_vram, 0x508B * 2)
            self.assertEqual(
                bytes(w & 0xFF for w in ja_words),
                bmlg[ja_ow_off + 0x28 * 19 : ja_ow_off + 0x29 * 19],
            )
            self.assertTrue(all((w >> 8) == 0x39 for w in ja_words))

    def test_preserves_room116_countdown_gfx_when_1f01_bit7_set(self):
        binary, rom_path = self.binary, self.rom
        rom = rom_path.read_bytes()
        exp_12a, _ = lz2(rom, graphics_pointer(rom, 0x12A), limit=0x10000)
        exp_031, _ = lz2(rom, graphics_pointer(rom, 0x31), limit=0x10000)

        env = os.environ.copy()
        env.update(SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy", SNESRECOMP_REWIND="0", BM_LANG="en")
        native_sprite_gap.environment(ACTIVE_PRODUCT, env)

        with tempfile.TemporaryDirectory(prefix="bm-active-room116-") as tmp:
            tp = Path(tmp)
            (tp / "saves").mkdir()
            cfg = tp / "config.ini"
            cfg.write_text(ppb.format_config_ini("linux"))
            script = (
                "turbo on\nuntil 0100 == 07 4000\nwait 10\npress start 2\nuntil 0100 == 08 900\nwait 180\n"
                "press start 2\nuntil16 010b == 01c5 900\nuntil 0100 == 14 600\nwait 60\npress a 2\n"
                "until16 010b == 014b 900\nuntil 0100 == 14 600\nwait 60\npress b 2\n"
                "until16 010b == 014c 900\nuntil 0100 == 14 600\nwait 60\npress a 2\n"
                "until16 010b == 014d 900\nuntil 0100 == 14 600\nwait 60\npress b 2\n"
                "until 0100 == 0e 2400\n"
                + "poke 1ea2 " + ("9f" * 0x60) + "\n"
                + "poke 1f11 0606\npoke 1f17 2801e8012801e801\npoke 1f1f 12001e0012001e00\n"
                + "poke 0100 0b\nuntil 0100 == 0e 1600\npoke d7e2 6a\npress y 2\nuntil 0100 == 14 1200\n"
                + "poke 19b8 16\npoke 19d8 05\npoke 88 0000\npoke 71 06\n"
                + "until16 10b == 116 1600\nuntil 0100 == 14 600\nwait 10\ndump f1\nquit\n"
            )
            sc = tp / "room116.script"
            sc.write_text(script)
            env["SNESRECOMP_DUMP_DIR"] = str(tp)
            res = subprocess.run(
                [str(binary), "--no-launcher", "--config", str(cfg), "--rom", str(rom_path), "--script", str(sc)],
                cwd=tp,
                env=env,
                capture_output=True,
                text=True,
                timeout=60,
            )
            self.assertEqual(res.returncode, 0, f"active room 0x116 failed: {res.stderr}\n{res.stdout}")
            f1_wram = (tp / "f1.wram.bin").read_bytes()
            f1_vram = (tp / "f1.vram.bin").read_bytes()
            self.assertEqual(f1_wram[0x010B] | (f1_wram[0x010C] << 8), 0x116)
            self.assertEqual(f1_wram[0x1F01], 0x9F)
            self.assertEqual(f1_vram[0x6800 * 2 : 0x7000 * 2], exp_12a)
            self.assertNotEqual(f1_vram[0x6800 * 2 : 0x6800 * 2 + 2048], exp_031)


if __name__ == "__main__":
    unittest.main()
