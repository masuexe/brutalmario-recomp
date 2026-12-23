#!/usr/bin/env python3
"""Verify r51 and active product World 4 & World 6 Overworld map BGM restoration."""
import hashlib
import json
from pathlib import Path
import struct
import unittest
import uuid

from active_host import BINARY, ROOT, ROM_PATH, TARGET, run_with_release_config
from practice_script import FAST_STARTUP
from restore_star_world_1 import lorom

EXPECTED_R50_INITIAL_SAVE_DATA = bytes.fromhex(
    "00000200020068009801680098010600190006001900"
)
EXPECTED_R51_ROM_SHA = "be82cf49edd22a975fbce35ac7d570260494fc7812715fd2862f497504ce5948"
CAPTURE_ROOT = ROOT / "local/captures" / f"{TARGET}-overworld-music-verify-{uuid.uuid4().hex[:12]}"

EXPECTED_TABLE = bytes.fromhex("1e232225292726")
TABLE_A_OFF = lorom(0x048D8A)
TABLE_B_OFF = lorom(0x04DBC8)
SONG_TABLE_OFF = lorom(0x0FE000)

SUBMAP_CASES = [
    (1, 0x23, "World 6 Sky"),
    (2, 0x22, "World 4 Cave"),
    (3, 0x25, "World 7"),
    (4, 0x29, "Star World"),
    (5, 0x27, "Special Zone"),
    (6, 0x26, "World 5"),
]


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _extract_song_payload(rom: bytes, slot: int) -> tuple[int, int, bytes]:
    ptr_off = SONG_TABLE_OFF + slot * 3
    snes_addr = int.from_bytes(rom[ptr_off : ptr_off + 3], "big")
    file_off = lorom(snes_addr)
    size, dest = struct.unpack_from("<HH", rom, file_off)
    payload = rom[file_off + 4 : file_off + 4 + size]
    return snes_addr, dest, payload


def _run_submap_session(session_dir: Path, submap: int) -> dict:
    """Boot the active product to Overworld, transfer to `submap`, and capture 1DFB + APU RAM."""
    probe_lines = "".join(f"wait 3\ndump d{i:02d}\n" for i in range(30))
    script_text = (
        FAST_STARTUP
        + f"poke 1f11 {submap:02x}{submap:02x}\n"
        + "poke 0100 0b\n"
        + "until 0100 == 0c 600\n"
        + probe_lines
        + "until 0100 == 0e 600\n"
        + "wait 30\n"
        + "dump settled\n"
        + "quit\n"
    )
    apu_dump_path = session_dir / "apu-ram.bin"
    script_sha = run_with_release_config(session_dir, script_text, apu_dump=apu_dump_path)
    if not apu_dump_path.is_file():
        raise AssertionError(f"submap {submap} missing apu-ram.bin dump")

    requests = []
    for i in range(30):
        wram = (session_dir / f"d{i:02d}.wram.bin").read_bytes()
        if wram[0x1DFB] != 0:
            requests.append(wram[0x1DFB])
    settled_wram = (session_dir / "settled.wram.bin").read_bytes()
    apu_ram = apu_dump_path.read_bytes()
    return {
        "submap": submap,
        "requests": requests,
        "unique_requests": sorted(set(requests)),
        "settled_mode": settled_wram[0x0100],
        "settled_map": settled_wram[0x1F11],
        "apu_ram": apu_ram,
        "script_sha256": script_sha,
    }


class ProductR51RecipeTests(unittest.TestCase):
    def test_rom_diff_tables_payloads_and_save_data(self):
        r51_rom_path = ROOT / "local/restoration/demo11-native-product-r51/rom.sfc"
        r50_rom_path = ROOT / "local/restoration/demo11-native-product-r50/rom.sfc"
        do1_rom_path = ROOT / "local/content-versions/demo-only-1/rom.sfc"
        if not r51_rom_path.is_file() or not r50_rom_path.is_file() or not do1_rom_path.is_file():
            self.skipTest("required r50/r51/demo-only-1 ROMs not present")

        r50_rom = r50_rom_path.read_bytes()
        r51_rom = r51_rom_path.read_bytes()
        do1_rom = do1_rom_path.read_bytes()

        self.assertEqual(_sha256(r51_rom), EXPECTED_R51_ROM_SHA)
        diffs = [i for i, (a, b) in enumerate(zip(r50_rom, r51_rom)) if a != b]
        self.assertEqual(diffs, [0x20D8B, 0x20D8C, 0x25BC9, 0x25BCA])
        self.assertEqual((r50_rom[0x20D8B], r51_rom[0x20D8B]), (0x22, 0x23))
        self.assertEqual((r50_rom[0x20D8C], r51_rom[0x20D8C]), (0x27, 0x22))
        self.assertEqual((r50_rom[0x25BC9], r51_rom[0x25BC9]), (0x22, 0x23))
        self.assertEqual((r50_rom[0x25BCA], r51_rom[0x25BCA]), (0x27, 0x22))

        self.assertEqual(r51_rom[TABLE_A_OFF : TABLE_A_OFF + 7], EXPECTED_TABLE)
        self.assertEqual(r51_rom[TABLE_B_OFF : TABLE_B_OFF + 7], EXPECTED_TABLE)
        self.assertEqual(r51_rom[TABLE_A_OFF : TABLE_A_OFF + 7], do1_rom[TABLE_A_OFF : TABLE_A_OFF + 7])
        self.assertEqual(r51_rom[TABLE_B_OFF : TABLE_B_OFF + 7], do1_rom[TABLE_B_OFF : TABLE_B_OFF + 7])

        # Verify r50 Yoshi's House InitialSaveData remains preserved.
        self.assertEqual(
            r51_rom[0x1EF0 : 0x1EF0 + 22],
            EXPECTED_R50_INITIAL_SAVE_DATA,
        )

        # Verify intact $0F:E000 upload headers and payloads for all 7 Overworld slots.
        for slot in (0x1E, 0x22, 0x23, 0x25, 0x26, 0x27, 0x29):
            snes_addr, dest, payload = _extract_song_payload(r51_rom, slot)
            self.assertNotEqual(snes_addr, 0, f"slot {slot:#04x} pointer is zero")
            self.assertEqual(dest, 0x5400, f"slot {slot:#04x} dest != 0x5400")
            self.assertGreater(len(payload), 0, f"slot {slot:#04x} empty payload")
            self.assertEqual(
                (snes_addr, dest, payload),
                _extract_song_payload(r50_rom, slot),
                f"slot {slot:#04x} payload drifted from r50",
            )


class ActiveMusicTests(unittest.TestCase):
    _captures: dict[int, dict] | None = None

    @classmethod
    def _ensure_captures(cls) -> dict[int, dict]:
        if cls._captures is not None:
            return cls._captures
        if not BINARY.is_file() or not ROM_PATH.is_file():
            raise unittest.SkipTest(f"{TARGET} binary or ROM not built yet")

        CAPTURE_ROOT.mkdir(parents=True, exist_ok=True)
        rom = ROM_PATH.read_bytes()
        results: dict[int, dict] = {}
        receipt_submaps = []

        for submap, expected_slot, label in SUBMAP_CASES:
            session_dir = CAPTURE_ROOT / f"submap{submap}_{expected_slot:02x}"
            res = _run_submap_session(session_dir, submap)
            results[submap] = res

            _, _, expected_payload = _extract_song_payload(rom, expected_slot)
            aram_slice = res["apu_ram"][0x5400 : 0x5400 + len(expected_payload)]
            receipt_submaps.append(
                {
                    "submap": submap,
                    "label": label,
                    "expected_slot": f"0x{expected_slot:02x}",
                    "observed_1dfb_requests": [f"0x{x:02x}" for x in res["unique_requests"]],
                    "settled_mode": f"0x{res['settled_mode']:02x}",
                    "settled_map": f"0x{res['settled_map']:02x}",
                    "expected_payload_bytes": len(expected_payload),
                    "expected_payload_sha256": _sha256(expected_payload),
                    "aram_5400_sha256": _sha256(aram_slice),
                    "aram_5400_match": aram_slice == expected_payload,
                    "script_sha256": res["script_sha256"],
                }
            )

        receipt = {
            "target": TARGET,
            "rom_sha256": _sha256(rom),
            "binary_sha256": _sha256(BINARY.read_bytes()),
            "submaps": receipt_submaps,
        }
        (CAPTURE_ROOT / "receipt.json").write_text(
            json.dumps(receipt, indent=2) + "\n", encoding="utf-8"
        )
        cls._captures = results
        return cls._captures

    def test_active_music_tables(self):
        # Permanent active-target regression guard so future r52+ merges cannot lose this fix.
        if not ROM_PATH.is_file():
            self.skipTest(f"requires {TARGET} ROM")
        active_rom = ROM_PATH.read_bytes()
        self.assertEqual(
            active_rom[TABLE_A_OFF : TABLE_A_OFF + 7],
            EXPECTED_TABLE,
            f"active target {TARGET} regressed OverworldMusic ($04:8D8A)",
        )
        self.assertEqual(
            active_rom[TABLE_B_OFF : TABLE_B_OFF + 7],
            EXPECTED_TABLE,
            f"active target {TARGET} regressed OverworldMusic2 ($04:DBC8)",
        )

    def test_native_overworld_submaps_1dfb_and_aram_5400(self):
        captures = self._ensure_captures()
        rom = ROM_PATH.read_bytes()

        for submap, expected_slot, label in SUBMAP_CASES:
            res = captures[submap]
            self.assertEqual(
                res["settled_mode"],
                0x0E,
                f"submap {submap} ({label}) did not settle to Overworld mode 0x0E",
            )
            self.assertEqual(
                res["settled_map"],
                submap,
                f"submap {submap} ({label}) settled on wrong submap",
            )
            self.assertEqual(
                res["unique_requests"],
                [expected_slot],
                f"submap {submap} ({label}) $1DFB={res['unique_requests']}, expected {[expected_slot]}",
            )

            _, _, expected_payload = _extract_song_payload(rom, expected_slot)
            aram = res["apu_ram"]
            self.assertEqual(len(aram), 65536)
            self.assertEqual(
                aram[0x5400 : 0x5400 + len(expected_payload)],
                expected_payload,
                f"submap {submap} ({label}) ARAM $5400 did not match slot {expected_slot:#04x}",
            )


if __name__ == "__main__":
    unittest.main()
