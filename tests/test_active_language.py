#!/usr/bin/env python3
"""Check active language switching, fallback and countdown graphics."""
import hashlib
from pathlib import Path
import struct
import tempfile
import unittest

from active_host import BINARY, ROOT, ROM_PATH, run_with_release_config
from practice_script import FAST_STARTUP
from restore_star_world_1 import graphics_pointer, lz2


class ActiveLanguageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not BINARY.is_file() or not ROM_PATH.is_file():
            raise unittest.SkipTest("active native binary not built yet")
        cls.bmlg = (ROM_PATH.parent / "lang-r47-data.bin").read_bytes()
        if hashlib.sha256(cls.bmlg).hexdigest() != "1fe91ec2d233cb300251461b93ca869fe3a6f5a641e32894f92e6c026a7cca3f":
            raise ValueError("active language pack differs from reviewed banner and font reference")

    def test_headless_en_ja_title_vram(self):
        bmlg = self.bmlg
        ja_028_off, ja_02a_off, ja_02b_off = struct.unpack_from("<HHH", bmlg, 0x0C)
        en_028_off, en_02a_off, en_02b_off = struct.unpack_from("<HHH", bmlg, 0x12)
        expected_ja_028 = bmlg[ja_028_off : ja_028_off + 2048]
        expected_ja_02a = bmlg[ja_02a_off : ja_02a_off + 2048]
        expected_ja_02b = bmlg[ja_02b_off : ja_02b_off + 2048]
        expected_en_028 = bmlg[en_028_off : en_028_off + 2048]
        expected_en_02a = bmlg[en_02a_off : en_02a_off + 2048]
        expected_en_02b = bmlg[en_02b_off : en_02b_off + 2048]

        with tempfile.TemporaryDirectory(prefix="bm-active-smoke-") as tmp:
            tmp_path = Path(tmp)
            script = (
                "turbo on\nwait 600\ndump title\npress start 2\nwait 180\npress start 2\nwait 180\ndump intro\nquit\n"
            )
            for lang, exp_028, exp_02a, exp_02b in (
                ("en", expected_en_028, expected_en_02a, expected_en_02b),
                ("ja", expected_ja_028, expected_ja_02a, expected_ja_02b),
            ):
                dump_dir = tmp_path / f"dump_{lang}"
                run_with_release_config(dump_dir, script, language=lang, timeout=30)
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
        bmlg = self.bmlg
        ja_02a_off = struct.unpack_from("<H", bmlg, 0x0E)[0]
        en_02a_off = struct.unpack_from("<H", bmlg, 0x14)[0]
        ja_ow_off, en_ow_off, ow_flags_off = struct.unpack_from("<HHH", bmlg, 0x18)
        expected_ja_02a = bmlg[ja_02a_off : ja_02a_off + 2048]
        expected_en_02a = bmlg[en_02a_off : en_02a_off + 2048]

        for en_slot in (0x28, 0x2A, 0x13, 0x5E):
            self.assertEqual(bmlg[ow_flags_off + en_slot], 0)
        self.assertEqual(bmlg[ow_flags_off + 0x10], 1)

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
            # 1. EN run across 0x28, 0x2A, 0x13, 0x10 (JP auto-fallback), and 0x5E (EN recovery)
            en_dir = tmp_path / "dump_en"
            run_with_release_config(en_dir, ow_probe_script, language="en", timeout=60)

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
            run_with_release_config(ja_dir, ja_script, language="ja", timeout=60)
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
        rom = ROM_PATH.read_bytes()
        exp_12a, _ = lz2(rom, graphics_pointer(rom, 0x12A), limit=0x10000)
        exp_031, _ = lz2(rom, graphics_pointer(rom, 0x31), limit=0x10000)

        with tempfile.TemporaryDirectory(prefix="bm-active-room116-") as tmp:
            tp = Path(tmp) / "session"
            script = (
                FAST_STARTUP
                + "poke 1ea2 " + ("9f" * 0x60) + "\n"
                + "poke 1f11 0606\npoke 1f17 2801e8012801e801\npoke 1f1f 12001e0012001e00\n"
                + "poke 0100 0b\nuntil 0100 == 0e 1600\npoke d7e2 6a\npress y 2\nuntil 0100 == 14 1200\n"
                + "poke 19b8 16\npoke 19d8 05\npoke 88 0000\npoke 71 06\n"
                + "until16 10b == 116 1600\nuntil 0100 == 14 600\nwait 10\ndump f1\nquit\n"
            )
            run_with_release_config(tp, script, timeout=60)
            f1_wram = (tp / "f1.wram.bin").read_bytes()
            f1_vram = (tp / "f1.vram.bin").read_bytes()
            self.assertEqual(f1_wram[0x010B] | (f1_wram[0x010C] << 8), 0x116)
            self.assertEqual(f1_wram[0x1F01], 0x9F)
            self.assertEqual(f1_vram[0x6800 * 2 : 0x7000 * 2], exp_12a)
            self.assertNotEqual(f1_vram[0x6800 * 2 : 0x6800 * 2 + 2048], exp_031)


if __name__ == "__main__":
    unittest.main()
