"""Common checks for historical sprite targets built on sprite 9E."""
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import native_sprite_gap
import prepare_sprite_module as sprite
from prepare_rom import verify
from restore_star_world_1 import sha


class SpriteInstallChecks:
    """Compare each historical installation with a ROM derived from the 9E base."""

    def check_patch(self, expected, recipe, offset, after):
        before = self.base[offset:offset + len(after)]
        change, = recipe['unapplied_rom_patches']
        self.assertEqual((change['offset'], change['before'], change['after']),
                         (offset, before.hex(), after.hex()), recipe['id'])
        expected[offset:offset + len(after)] = after

    def check_installation(self, cfg, expected):
        target = cfg['id']
        verify(expected, cfg['output'], target + ' reconstructed ROM')

        directory = ROOT / 'local/restoration' / target
        if not directory.exists():
            self.skipTest('requires the historical install of ' + target)
        installed = (directory / 'rom.sfc').read_bytes()
        self.assertTrue(installed == expected, f'{target} installed ROM differs ({sha(installed)})')
        receipt = json.loads((directory / 'input-manifest.json').read_text())
        self.assertEqual(receipt['config'], cfg)
        packs = native_sprite_gap.packs(target)
        self.assertEqual(receipt['content']['packs'], packs)
        for pack in packs:
            path = directory / pack['pack_file']
            verify(path.read_bytes(), pack, str(path))


class SpriteGapChecks:
    @classmethod
    def setUpClass(cls):
        donor = ROOT / f"local/content-versions/{cls.source}/rom.sfc"
        cls.name = f"demo11-native-sprite{cls.slot}"
        target = ROOT / f"local/restoration/{cls.name}/rom.sfc"
        if not donor.exists() or not target.exists():
            raise unittest.SkipTest(f"requires the pinned {cls.source} donor and the built target")
        cls.recipe = sprite.read_recipe(ROOT / f"config/native-content/sprite{cls.slot}-module.json")
        cls.donor = sprite.prepare_donor(ROOT / f"config/{cls.source}-donor.json")
        cls.base = (ROOT / "local/restoration/demo11-native-sprite9e/rom.sfc").read_bytes()
        cls.target = target.read_bytes()

    def report(self):
        import replay_sprite_slots as replay

        path = ROOT / f"local/reports/native-sprite{self.slot}-final.json"
        if not replay.REPLAY.exists():
            self.skipTest("run tools/replay_sprite_slots.py local/sprite-slot-replay")
        report = replay.check(replay.REPLAY, self.slot)
        self.assertEqual(report["target"], self.name)
        if path.exists():
            self.assertEqual(report, json.loads(path.read_text()))
        return report

    def check_code(self, size, states, variants):
        code, audit = sprite.build_code(self.donor, self.base, self.recipe)
        self.assertEqual(len(code), size)
        self.assertEqual(audit["local_entry_states"], states)
        self.assertEqual(audit["instruction_variants"], variants)
        self.assertEqual(audit["reviewed_dispatch_tables"], [])
        self.assertEqual(audit["outside_calls"], self.recipe["external_calls"])
        return audit

    def test_record_and_native_adaptation(self):
        record = sprite.check_record(self.donor, self.recipe)
        self.assertEqual(record["raw"], self.raw)
        self.assertEqual(record["native_raw"], self.native_raw)
        self.assertEqual(record["rooms"], self.rooms)

    def check_mapping(self, address):
        donor = self.recipe["record"]["raw"]
        native = self.recipe["record"]["native_raw"]
        self.assertEqual(len(donor), len(native))
        self.assertEqual(donor[:16], native[:16])
        self.assertEqual(donor[28:], native[28:])
        self.assertEqual(donor[16:22], self.raw[16:22])
        self.assertEqual(native[16:22], self.native_raw[16:22])
        self.assertEqual(self.recipe["code"]["native_address"], address)

    def test_target_carries_the_record(self):
        cfg = json.loads((ROOT / f"config/restorations/{self.name}.json").read_text())
        verify(self.target, cfg["output"], f"sprite {self.slot} target ROM")
        offset = self.recipe["unapplied_rom_patches"][0]["offset"]
        self.assertEqual(offset, self.offset)
        record = bytes.fromhex(self.recipe["record"]["native_raw"])
        self.assertEqual(self.target[offset:offset+len(record)], record)
