#!/usr/bin/env python3
"""Review gates for the 35-record gap target."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import audit_room_lists as lists
import audit_sprite_gaps as gaps
import native_sprite_gap as gap
from prepare_rom import verify
from restore_star_world_1 import lorom
import replay_sprite_full as replay
import replay_sprite_state as state
from sprite_gap_checks import actors, wram
import sprite_replay
import qualify_emu_freeze as freeze
import qualify_gap_regression as regression

REPLAY = ROOT / 'local/sprite-full-replay'
requires_replay = unittest.skipUnless(REPLAY.exists(), "run tools/replay_sprite_full.py local/sprite-full-replay")


class SpriteListReaderTests(unittest.TestCase):
    def test_entry_boundary_and_terminator_limit(self):
        rom = bytearray(lorom(0x0EF100) + 1)
        pointer = lorom(0x05EC00)
        rom[pointer:pointer + 2] = bytes.fromhex("0080")
        # Room zero points to file offset zero. FF inside an entry is data.
        data = b"\x00" + bytes.fromhex("08ff10") * 120 + b"\xff"
        rom[:len(data)] = data
        self.assertEqual(gaps.list_bytes(rom, 0), data)
        rom[len(data) - 1] = 0
        with self.assertRaisesRegex(ValueError, "terminator"):
            gaps.list_bytes(rom, 0)


@unittest.skipUnless(all(gaps.rom_path(name).is_file() for name in ("cheap-demo", "mazo", gaps.RECIPIENT)),
                     "requires the two official donors and the sprite 9E recipient")
class RoomListTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = lists.compare()
        cls.rooms = cls.report["rooms"]

    def test_all_donor_slot_room_pairs_are_retained(self):
        self.assertEqual(self.report["schema"], 2)
        self.assertEqual(self.report["slot_count"], 35)
        self.assertEqual(self.report["pair_count"], 63)
        self.assertEqual(len(self.rooms), 51)
        donors = {name: gaps.slots_of(gaps.verified_rom(name)) for name in ("cheap-demo", "mazo")}
        expected = []
        for _, recipe in gap.settings(lists.TARGET)[1]:
            slot = recipe["record"]["slot"]
            name = Path(recipe["donor_manifest"]).stem.removesuffix("-donor")
            expected.extend((f"{room:03X}", name, slot) for room in donors[name][int(slot, 16)])
        actual = [(room, row["donor"], row["slot"]) for room, rows in self.rooms.items() for row in rows]
        self.assertCountEqual(actual, expected)
        self.assertEqual(len(actual), 63)
        self.assertEqual({room: [row["slot"] for row in rows]
                          for room, rows in self.rooms.items() if len(rows) > 1}, {
            "155": ["11", "12", "31"], "156": ["10", "11"], "157": ["10", "12", "13", "14"],
            "159": ["11", "12"], "15B": ["10", "12"], "15C": ["10", "12", "13", "14"],
            "15D": ["13", "2D"],
        })

    def test_room_differences_and_historical_overlap(self):
        different = ["001", "075", "086", "15E"]
        self.assertEqual(self.report["different_rooms"], different)
        self.assertEqual(self.report["equal_rooms"], sorted(self.rooms.keys() - set(different)))
        for room, rows in self.rooms.items():
            self.assertEqual(all(row["equal"] for row in rows), room not in different, room)
        self.assertEqual(self.rooms["05B"][0]["slot"], "2C")
        self.assertEqual(self.rooms["0A5"][0]["slot"], "7F")

        # Both optional archives use the original single-row format.
        for suffix, digest in (
            ("lists", "028e7bb586ade29b6a18b0d4e8a8cb3963e8f7e61255b4902993a2a29ba425dd"),
            ("final", "1a04206364c2cdbf53fb8abefa7aa743f011dff4ee42fe8059d82a9c938d929e"),
        ):
            path = ROOT / f"local/reports/native-sprite-full-{suffix}.json"
            if path.is_file():
                body = path.read_bytes()
                self.assertEqual(replay.sha(body), digest, path)
                archive = json.loads(body)
                old = archive["room_lists"] if suffix == "final" else archive
                self.assertEqual(old["different_rooms"], different)
                self.assertEqual(old["rooms"].keys(), self.rooms.keys() - {"05B", "0A5"})
                for room, row in old["rooms"].items():
                    self.assertIn(row, self.rooms[room], room)

    def test_stale_recipe_room_is_rejected(self):
        cfg, pairs = gap.settings(lists.TARGET)
        pairs[0][1]["record"]["rooms"].remove("157")
        with patch.object(gap, "settings", return_value=(cfg, pairs)):
            with self.assertRaisesRegex(ValueError, "room list differs"):
                lists.compare()


@unittest.skipUnless((ROOT / "local/restoration/demo11-native-sprite-full/rom.sfc").exists(),
                     "requires the built 35-record target")
class FullGapTargetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if REPLAY.exists():
            cls.report = replay.check(REPLAY)
        cls.cfg = json.loads((ROOT / "config/restorations/demo11-native-sprite-full.json").read_text())
        cls.pairs = gap.settings("demo11-native-sprite-full")[1]
        cls.rom = (ROOT / "local/restoration/demo11-native-sprite-full/rom.sfc").read_bytes()

    def test_records_are_admitted(self):
        self.assertEqual(len(self.pairs), 35)
        slots = [recipe["record"]["slot"] for _, recipe in self.pairs]
        self.assertEqual(slots[:11], ["10", "11", "12", "13", "14",
                                      "0F", "19", "22", "3B", "55", "92"])
        self.assertEqual(len(set(slots)), 35)
        self.assertEqual(slots[-4:], ["9B", "9C", "2C", "7F"])

    def test_pack_layout_holds_thirty_five_packs(self):
        packs = gap.packs("demo11-native-sprite-full")
        self.assertEqual(len(packs), 37)
        banks = [int(pack["address"], 16) >> 16 for pack in packs]
        self.assertEqual(len(set(banks)), 37)
        self.assertEqual(packs[-1]["variable"], "BM_NATIVE_GRAPHICS_PACK")

    def test_every_record_is_installed(self):
        verify(self.rom, self.cfg["output"], "35-record target ROM")
        for _, recipe in self.pairs:
            record = bytes.fromhex(recipe["record"]["native_raw"])
            offset = recipe["unapplied_rom_patches"][0]["offset"]
            self.assertEqual(self.rom[offset:offset+len(record)], record)

    def test_every_recipe_keeps_low_bits(self):
        for _, recipe in self.pairs:
            self.assertEqual(int(recipe["code"]["native_address"], 16) & 0xffff,
                             int(recipe["code"]["source_address"], 16) & 0xffff)
            for patch in recipe["code_patches"]:
                if len(patch["before"]) == 8:
                    self.assertEqual(patch["before"][:6], patch["after"][:6])
                else:
                    self.assertEqual(len(patch["before"]), 6)

    @requires_replay
    def test_qualification_report(self):
        report = self.report
        self.assertEqual(report["records"], 35)
        self.assertEqual(report["packs"], 37)
        self.assertEqual(sorted(report["exact_rooms"]),
                         ["00D", "05D", "083", "087", "08B", "0AF", "142",
                          "147", "155", "15D", "160"])
        self.assertGreaterEqual(report["module_views"], 37)
        self.assertEqual(sorted(report["open_rooms"]),
                         ["001", "05B", "075", "096", "0A3", "0A5", "0B1",
                          "0B3", "0B5", "0B6", "110", "13C", "13F", "14E",
                          "151", "15E", "162", "163", "164", "190"])
        self.assertEqual(sorted(report["stalled_rooms"]),
                         ["085", "091", "0A2", "0BA", "0BB", "0F3"])
        for room, entry in report["stalled_rooms"].items():
            self.assertTrue(entry["native_frozen"], room)
            self.assertEqual(entry["native"]["mode"], 0x12, room)
            self.assertEqual(entry["donor"]["mode"], 0x14, room)
            self.assertFalse(entry["donor"]["frozen"], room)
        self.assertFalse(report["open_rooms"]["151"]["rows_equal"])
        self.assertEqual(len(report["receipt_sha256"]), 86)
        self.assertEqual(sum(room["checked"] for room in report["rooms"].values()), 22)
        self.assertEqual(set(report["later_samples"]), {"083", "087"})
        self.assertEqual(report["rom_sha256"], self.cfg["output"]["sha256"])
        self.assertEqual(report["rooms"]["155"]["matched"], 4)

    @unittest.skipUnless((regression.DIRECTORY / regression.GAP / "report.json").exists(),
                         "requires the verified unchanged-route replay")
    def test_unchanged_routes_match_the_baseline(self):
        report = regression.check(regression.DIRECTORY, regression.GAP)
        self.assertEqual(report["baseline"], regression.BASE)
        self.assertEqual(report["gap"], regression.GAP)
        self.assertEqual((report["equal"], report["total"]), (32, 32))
        self.assertEqual([route["total"] for route in report["routes"].values()], [1, 11, 20])

    @unittest.skipUnless(freeze.DIRECTORY.exists(), "run tools/qualify_emu_freeze.py")
    def test_the_fixture_freezes_the_unmodified_rom(self):
        report = freeze.check(freeze.DIRECTORY)
        self.assertEqual(report["target"], "demo11-base")
        self.assertEqual(sorted(report["rooms"]), ["085", "091", "0A2", "0BA", "0BB", "0F3"])
        for room, entry in report["rooms"].items():
            self.assertEqual((entry["mode"], entry["counter"]), (0x12, 62981), room)
            self.assertEqual(entry["frames"], [3783, 3883], room)
        self.assertEqual(report["fine_0BB"]["frames"], list(range(3663, 3874, 10)))

    def test_pea_operands_are_values_not_addresses(self):
        import prepare_sprite_module as sprite
        recipe = sprite.read_recipe(ROOT / "config/native-content/sprite2c-module.json")
        self.assertEqual(len(recipe["ignored_operands"]), 1)
        entry = recipe["ignored_operands"][0]
        self.assertEqual(entry["address"], "2193D2")
        self.assertEqual(entry["operand"], "C6C0")
        appendix = sprite.read_recipe(ROOT / "config/native-content/sprite7f-module.json")
        self.assertEqual(appendix["code"]["data_appendix"]["size"], 128)
        self.assertEqual(len(appendix["relocated_operands"]), 2)
        donor = sprite.prepare_donor(ROOT / appendix["donor_manifest"])
        base = (ROOT / "local/restoration/demo11-native-sprite9e/rom.sfc").read_bytes()
        payload, _ = sprite.build_code(donor, base, appendix)
        self.assertEqual(len(payload), 1641)


    @requires_replay
    def test_oneframe_phase_of_room_0a5(self):
        report = self.report
        phase = report["oneframe_phase"]["0A5"]
        self.assertEqual(phase["offset"], -29)
        self.assertEqual(phase["residual"], 3)
        self.assertEqual(phase["mismatch_frames"], [489, 490, 491])
        self.assertGreaterEqual(phase["equal"], 25)


    @requires_replay
    def test_oneframe_phase_of_room_091(self):
        report = self.report
        phase = report["oneframe_phase"]["091"]
        self.assertEqual(phase["offset"], -28)
        self.assertEqual(phase["residual"], 0)
        self.assertEqual(phase["mismatch_frames"], [])
        self.assertEqual(phase["equal"], phase["checked"])

    @requires_replay
    def test_oneframe_phase_of_room_190(self):
        report = self.report
        phase = report["oneframe_phase"]["190"]
        self.assertEqual(phase["offset"], 18)
        self.assertEqual(phase["residual"], 5)

    @requires_replay
    def test_oneframe_phase_of_three_more_rooms(self):
        report = self.report
        phase = report["oneframe_phase"]
        self.assertEqual(sorted(phase), ["091", "0A2", "0A5", "0B5", "151", "190"])
        self.assertEqual(phase["0A2"]["residual"], 0)
        self.assertEqual(phase["0A2"]["equal"], phase["0A2"]["checked"])
        self.assertEqual(phase["0B5"]["mismatch_frames"][0], 189)
        self.assertEqual(phase["151"]["offset"], -1)
        self.assertGreaterEqual(phase["151"]["residual"], 10)

    def test_mazo_main_loads_indexed_state_in_both_banks(self):
        donor = gaps.verified_rom("mazo")
        recipes = {recipe["record"]["slot"]: recipe for _, recipe in self.pairs}
        for slot, source, native, call, prefix in (
            ("9B", 0x1EEFAE, 0xC8EFAE, 0xEFF7, b""),
            ("9C", 0x228000, 0xC98000, 0x8093, bytes.fromhex("9c9f14")),
        ):
            recipe = recipes[slot]
            code = recipe["code"]
            self.assertEqual(int(code["source_address"], 16), source)
            self.assertEqual(int(code["native_address"], 16), native)
            main = int(recipe["record"]["main"], 16) - source
            routine = call - (source & 0xffff)
            pack = (ROOT / "local/restoration" / replay.TARGET / code["pack_file"]).read_bytes()
            verify(pack, dict(size=code["size"], sha256=code["adapted_sha256"]), slot)
            stub = bytes.fromhex("8b4bab20") + call.to_bytes(2, "little") + bytes.fromhex("ab6b")
            load = prefix + bytes.fromhex("bd0415")  # LDA $1504,X
            for body in (donor[lorom(source):lorom(source) + code["size"]], pack):
                self.assertEqual(body[main:main + len(stub)], stub, slot)
                self.assertEqual(body[routine:routine + len(load)], load, slot)

    def check_mazo_sample(self, body, custom, children, *, donor, status=8, phase=0):
        self.assertEqual((body[0x1504], body[0xC2]), (2 if donor else 0, 0))
        active = {a["slot"]: a["custom"] for a in actors(body)}
        self.assertEqual(active, dict.fromkeys([9, *children], custom))
        self.assertEqual({i: body[0x1504 + i] for i in active}, {9: 0, **children})
        self.assertEqual(body[0x14C8 + 9], status)
        self.assertEqual(body[0xC2 + 9], phase)
        for i in children:
            self.assertEqual(body[0x14C8 + i], 8)

    @requires_replay
    def test_mazo_first_children_in_one_frame_series(self):
        frames = dict(map=2108, castle_idle=3613, **{f"h{i}": 3503 + i for i in range(160, 241)})
        for room, custom, ready, first, children, mode in (
            ("151", 0x9C, (161, 160), 230, {7: 5}, 0x12),
            ("190", 0x9B, (163, 181), 229, {6: 3, 7: 1}, 0x14),
        ):
            reference, native, *_ = replay.full.PHASE_ROOMS[room]
            for name, donor, start in ((reference, True, ready[0]), (native, False, ready[1])):
                sprite_replay.check_timing(REPLAY / name, frames)
                for i in range(160, 241):
                    with self.subTest(run=name, tag=i):
                        body = wram(REPLAY / name, f"h{i}")
                        expected = children if donor and i >= first else {}
                        self.check_mazo_sample(body, custom, expected, donor=donor, status=1 if i < start else 8)
                        if i == first:
                            self.assertEqual(body[0x100], mode if donor else 0x13)

    @requires_replay
    def test_mazo_children_in_gameplay(self):
        for room, custom, r1, r2 in (
            ("151", 0x9C, {7: 5}, {6: 3, 7: 5}),
            ("190", 0x9B, {6: 3, 7: 1}, {4: 2, 5: 2, 6: 3, 7: 1}),
        ):
            reference, native = replay.full.OPEN_ROOMS[room]
            for name, donor in ((reference, True), (native, False)):
                sprite_replay.check_timing(REPLAY / name, dict(map=2108, castle_idle=3613, r1=3783, r2=3883))
                for tag, children in (("r1", r1), ("r2", r2)):
                    with self.subTest(run=name, tag=tag):
                        body = wram(REPLAY / name, tag)
                        self.assertEqual(body[0x100], 0x14)
                        self.check_mazo_sample(body, custom, children if donor else {}, donor=donor,
                                               phase=1 if room == "190" and not donor else 0)

    @unittest.skipUnless((ROOT / "local/sprite-state-replay").exists(),
                         "run tools/replay_sprite_state.py local/sprite-state-replay")
    def test_mazo_forced_writes_against_equal_wait(self):
        report = state.check(ROOT / "local/sprite-state-replay")
        self.assertEqual(len(report["receipt_sha256"]), 6)
        self.assertEqual(report["rooms"], {
            "151": dict(custom="9C", samples_per_run=85, post_write_per_run=16),
            "190": dict(custom="9B", samples_per_run=85, post_write_per_run=16),
        })


class ReplayEvidenceTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.directory = Path(tmp.name)
        self.script = b'dump r1\nquit\n'
        self.identity = dict(host=replay.TARGET, identity_sha256='reviewed',
                             script='route.script', script_sha256=replay.sha(self.script))
        (self.directory / 'input.script').write_bytes(self.script)
        (self.directory / 'run.log').write_text('script f=160 quit\n')
        self.dump = self.directory / 'r1.wram.bin'
        self.dump.write_bytes(bytes(131072))
        receipt = dict(self.identity, outputs=sprite_replay.outputs(self.directory, self.script))
        (self.directory / 'receipt.json').write_text(json.dumps(receipt))

    def test_mixed_hosts_and_script_substitution_are_rejected(self):
        sprite_replay.check_capture(self.directory, self.script, self.identity)
        for field in ('identity_sha256', 'host', 'script_sha256'):
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, 'receipt differs'):
                sprite_replay.check_capture(self.directory, self.script, dict(self.identity, **{field: 'old'}))
        (self.directory / 'input.script').write_bytes(b'quit\n')
        with self.assertRaisesRegex(ValueError, 'script differs'):
            sprite_replay.check_capture(self.directory, self.script, self.identity)

    def test_missing_wrong_room_and_changed_dumps_are_rejected(self):
        with self.assertRaisesRegex(ValueError, 'did not enter'):
            replay.check_room(self.directory, '083', ('r1',))
        self.dump.write_bytes(b'x' + bytes(131071))
        with self.assertRaisesRegex(ValueError, 'WRAM differs'):
            sprite_replay.check_capture(self.directory, self.script, self.identity)
        self.dump.unlink()
        with self.assertRaises(FileNotFoundError):
            sprite_replay.check_capture(self.directory, self.script, self.identity)

    def test_loading_donor_is_not_a_live_reference(self):
        body = bytearray(131072)
        body[0x10B:0x10D] = bytes.fromhex('5101')
        body[0x100] = 0x11
        path = self.directory / 'r2.wram.bin'
        path.write_bytes(body)
        with self.assertRaisesRegex(ValueError, 'did not reach gameplay'):
            replay.check_room(self.directory, '151', ('r2',), require_live=True)
        body[0x100] = 0x14
        path.write_bytes(body)
        replay.check_room(self.directory, '151', ('r2',), require_live=True)

    def test_incomplete_and_brk_logs_are_rejected(self):
        for log in ('script f=0 turbo on', 'BRK\nscript f=160 quit\n'):
            (self.directory / 'run.log').write_text(log)
            with self.assertRaisesRegex(ValueError, 'finish cleanly'):
                sprite_replay.outputs(self.directory, self.script)

    def test_replay_routes_cover_distinct_captures_and_official_donors(self):
        cases = list(replay.routes())
        self.assertEqual(len(cases), 43)
        self.assertEqual(len({n for d, n, *_ in cases} | {d for d, *_ in cases}), 86)
        self.assertEqual({p.name for _, _, donor, p, *_ in cases if donor == 'mazo'},
                         {'room151-shared.script', 'room190-shared.script',
                          'room151-one.script', 'room190-one.script'})
        self.assertTrue(all(p.is_file() for _, _, _, p, *_ in cases))


if __name__ == "__main__":
    unittest.main()