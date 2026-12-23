#!/usr/bin/env python3
"""Review gates for the mazo 9B/9C relocation finding."""
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import audit_sprite_gaps as gaps
import native_runtime
import replay_mazo_relocation as replay
from prepare_sprite_module import build_code, check_record
from restore_star_world_1 import lorom

REPLAY = ROOT / "local/mazo-relocation-replay"
TARGETS = {label for mounts in replay.MOUNTS.values() for label in mounts}

class MazoRelocationTests(unittest.TestCase):
    def test_product_mounts_9b_and_9c_off_the_source_bank(self):
        cfg = json.loads((ROOT / "config/restorations/demo11-native-product.json").read_text())
        recipes = {}
        for manifest in cfg["native_sprite_gap"]["manifests"]:
            recipe = json.loads((ROOT / manifest).read_text())
            slot = recipe.get("record", {}).get("slot")
            if slot in ("9B", "9C"):
                recipes[slot] = recipe
        self.assertEqual(set(recipes), {"9B", "9C"})
        self.assertEqual(recipes["9B"]["code"]["native_address"], "9EEFAE")
        self.assertEqual(recipes["9C"]["code"]["native_address"], "9F8000")

    def test_a2_probe_config_is_pinned(self):
        cfg = json.loads((ROOT / "config/restorations/demo11-native-sprite9c-a2-probe.json").read_text())
        manifest = cfg["native_sprite_gap"]["manifests"][0]
        recipe = json.loads((ROOT / manifest).read_text())
        self.assertEqual(recipe["code"]["native_address"], "A28000")

    def test_equal_actor_counts_do_not_mask_motion_or_missing_samples(self):
        row = {"fight180": {"mode": 0x14, "actors": [{"slot": 9, "x": 128}]}}
        runs = dict.fromkeys(["donor", *replay.MOUNTS["9b"]], row)
        runs["product"] = {"fight180": {"mode": 0x14, "actors": [{"slot": 9, "x": 129}]}}
        with self.assertRaisesRegex(ValueError, "product fight180 differs"):
            replay.compare("9b", runs)
        runs["product"] = {}
        with self.assertRaisesRegex(ValueError, "missing native sample"):
            replay.compare("9b", runs)

    @unittest.skipUnless(gaps.rom_path("mazo").exists() and gaps.rom_path(gaps.RECIPIENT).exists()
                         and all((ROOT / f"local/restoration/demo11-native-{t}/rom.sfc").exists()
                                 for t in TARGETS),
                         "requires the historical native targets and official Mazo donor")
    def test_installed_records_and_programs_change_only_reviewed_bank_bytes(self):
        donor, base = gaps.verified_rom("mazo"), gaps.verified_rom(gaps.RECIPIENT)
        for slot, mounts in replay.MOUNTS.items():
            recipe = replay.read(ROOT / f"config/native-content/sprite{slot}-module.json")
            record = bytearray.fromhex(check_record(donor, recipe)["raw"])
            program, _ = build_code(donor, base, recipe)
            source = int(recipe["code"]["source_address"], 16)
            sites = {int(p["address"], 16) - source + 3 for p in recipe["code_patches"]}
            self.assertEqual(len(sites), 72 if slot == "9c" else 0)
            for label, bank in mounts.items():
                target = "demo11-native-" + label
                with self.subTest(target=target, slot=slot):
                    directory = ROOT / "local/restoration" / target
                    rom = (directory / "rom.sfc").read_bytes()
                    offset = lorom(gaps.sprite_table(base)[2]) + int(slot, 16) * 16
                    record[10] = record[13] = int(bank, 16)
                    self.assertEqual(rom[offset:offset + 16], record)
                    if label not in ("product", "sprite-full"):
                        self.assertEqual(rom[:offset] + rom[offset + 16:], base[:offset] + base[offset + 16:])
                    address = bank + f"{source & 0xffff:04X}"
                    pack, = [p for p in native_runtime.provider(target).packs(target) if p["address"] == address]
                    expected = bytearray(program)
                    for site in sites:
                        expected[site] = int(bank, 16)
                    self.assertEqual((directory / pack["pack_file"]).read_bytes(), expected)


@unittest.skipUnless(REPLAY.exists(), "run tools/replay_mazo_relocation.py local/mazo-relocation-replay")
class MazoReplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = replay.check(REPLAY)
        cls.rooms = cls.report["rooms"]

    def test_execution_counts_by_mount(self):
        self.assertEqual(len(self.report["receipt_sha256"]), 12)
        self.assertEqual(len(self.report["mounts"]), 10)
        counters = {
            "9b": {"C8": (12627004, 1787755), "A2": (17534396, 2738710), "9E": (17534396, 2738710)},
            "9c": {"C9": (422392, 66559), "A2": (1227003, 196398), "9F": (1227003, 196398)},
        }
        for name, row in self.report["mounts"].items():
            self.assertEqual((row["resolutions"], row["page_instructions"]),
                             counters[name[:2]][row["address"][:2]], name)

    def test_historical_build_retains_only_slot_nine(self):
        for slot, series in self.rooms.items():
            for tag, sample in series["historical"].items():
                self.assertEqual([a["slot"] for a in sample["actors"]], [9], (slot, tag))
            self.assertEqual(series["historical"]["fight1200"]["mode"], 0x14)

    def test_product_actor_counts_and_map_return(self):
        for slot, counts in (
            ("9b", [1, 1, 1, 3, 3, 4, 4, 5, 5, 6, 7, 7, 8, 9, 9, 9, 8, 9, 3, 0, 0]),
            ("9c", [1, 1, 1, 2, 2, 2, 3, 3, 3, 3, 3, 3, 3, 0, 0, 0, 0, 0, 0, 0]),
        ):
            product = self.rooms[slot]["product"]
            self.assertEqual([len(sample["actors"]) for sample in product.values()], counts)
            self.assertEqual(product["fight1200"], dict(mode=0x0E, actors=[]))
        self.assertEqual(self.rooms["9c"]["product"]["fight570"]["mode"], 0x0E)
        self.assertEqual(self.rooms["9b"]["product"]["fight2400"]["mode"], 0x0E)

    def test_direct_donor_matches_are_bounded(self):
        self.assertEqual(self.rooms["9b"]["donor_equal"], ["fight150", "fight600", "fight1200", "fight2400"])
        self.assertEqual(self.rooms["9c"]["donor_equal"], ["fight060", "fight090", "fight180", "fight1200"])
        for slot, tag, expected in (
            ("9b", "fight150", [(6, 96, 208), (7, 120, 120), (9, 128, 8)]),
            ("9c", "fight180", [(7, 168, 272), (9, 144, 320)]),
        ):
            sample = self.rooms[slot]["donor"][tag]
            self.assertEqual(sample["mode"], 0x14)
            self.assertEqual([(a["slot"], a["x"], a["y"]) for a in sample["actors"]], expected)


if __name__ == "__main__":
    unittest.main()
