#!/usr/bin/env python3
"""Review gates for the type-3 SpriteTool records."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import audit_sprite_gaps as gaps
import audit_sprite_type3 as type3


@unittest.skipUnless(all(gaps.rom_path(name).is_file() for name in (*type3.DONORS, gaps.RECIPIENT)),
                     'requires pinned local donor and recipient assets')
class SpriteType3Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = type3.audit()

    def test_changed_rom_is_rejected(self):
        original = gaps.rom_path
        with tempfile.TemporaryDirectory() as tmp:
            changed = Path(tmp) / 'rom.sfc'
            for name in (*type3.DONORS, gaps.RECIPIENT):
                with self.subTest(name=name):
                    body = bytearray(original(name).read_bytes())
                    body[0] ^= 1
                    changed.write_bytes(body)
                    with patch.object(gaps, 'rom_path', lambda n: changed if n == name else original(n)):
                        with self.assertRaisesRegex(ValueError, name):
                            type3.audit()

    def test_records_are_type_3(self):
        archive = ROOT / 'local/reports/native-sprite-type3.json'
        if archive.is_file():
            self.assertEqual(self.report, json.loads(archive.read_text()))
        for name in ('7hero', 'boss'):
            for slot in ('C0', 'C1', 'C2'):
                record = self.report['donors'][name]['records'][slot]
                self.assertEqual(record['type'], 3)
                self.assertEqual(record['raw'][:2], '03')
                self.assertEqual(record['raw'][2:16], 'ff' * 7)
                self.assertEqual(record['raw'][-4:], 'ffff')

    def test_donor_records_match(self):
        self.assertTrue(self.report['donor_records_identical'])
        self.assertTrue(self.report['donor_block_identical'])
        for slot in ('C0', 'C1', 'C2'):
            self.assertEqual(self.report['donors']['7hero']['records'][slot]['raw'],
                             self.report['donors']['boss']['records'][slot]['raw'])
            self.assertEqual(self.report['donors']['7hero']['records'][slot]['block_sha256'],
                             self.report['donors']['boss']['records'][slot]['block_sha256'])

    def test_main_label_precedes_the_stub(self):
        for slot in ('C0', 'C1', 'C2'):
            record = self.report['donors']['7hero']['records'][slot]
            label = int(record['label'], 16)
            stub = int(record['stub'], 16)
            self.assertEqual(stub - label, 4)
            self.assertEqual(record['init_field'], record['label_address'])
            self.assertEqual(record['main_field'], record['stub_address'])
            self.assertTrue(record['same_block'])

    def test_recipient_slots_are_placeholders(self):
        for slot in ('C0', 'C1', 'C2'):
            record = self.report['placements'][slot]['recipient_record']
            self.assertEqual(record, '0000ffffffffffff218001218001ffff')
            self.assertEqual(self.report['placements'][slot]['donor'],
                             self.report['placements'][slot]['recipient_slots'])
        self.assertEqual(self.report['placement_differences'], [])

    def test_room_placements_and_dependencies(self):
        placements = self.report['placements']
        self.assertEqual({key: [entry['room'] for entry in row['donor']]
                          for key, row in placements.items()},
                         {'C0': ['16B'] * 2, 'C1': ['16B'] * 4, 'C2': ['170']})
        dependencies = self.report['room_dependencies']
        self.assertEqual({
            room: [(row['slot'], row['donor_type'], row['recipient_type'], row['recipient_placeholder'])
                   for row in rows]
            for room, rows in dependencies.items()
        }, {
            '16B': [('8C', 1, 1, False), ('95', 1, 0, True), ('C0', 3, 0, True), ('C1', 3, 0, True)],
            '170': [('C2', 3, 0, True)],
        })

    def test_block_hashes_are_stable(self):
        from restore_star_world_1 import sha
        seven = gaps.rom_path('7hero').read_bytes()
        boss = gaps.rom_path('boss').read_bytes()
        blocks = {'C0': (0x986D7, 0x987A4), 'C1': (0x9AE08, 0x9AEDD), 'C2': (0xADD21, 0xADE48)}
        for slot, (start, end) in blocks.items():
            self.assertEqual(sha(seven[start:end]),
                             self.report['donors']['7hero']['records'][slot]['block_sha256'])
            self.assertEqual(boss[start:end], seven[start:end])

    def test_constructor_patch_plan_is_recorded(self):
        doc = (ROOT / "docs/native-sprite-type3.md").read_text()
        self.assertIn("## Constructor patch plan", doc)
        self.assertIn("b95db18500c8b95db18501c8b95db18502c8c8c8c8", doc)
        self.assertIn("c220b97a828500e220b97c828502b980829f28ab7fb981829f34ab7f28ab7a6b",
                      doc)

    @unittest.skipUnless((ROOT / "config/native-content/type3-constructor.json").exists(),
                         "requires the type-3 constructor recipe")
    def test_constructor_recipe_and_target_are_recorded(self):
        recipe = json.loads((ROOT / "config/native-content/type3-constructor.json").read_text())
        self.assertEqual(recipe["code"]["size"], 40)
        self.assertEqual(recipe["code"]["native_address"], "CE8000")
        self.assertEqual(recipe["unapplied_rom_patches"][0]["before"], "c220b97a")
        self.assertEqual(recipe["unapplied_rom_patches"][0]["after"], "5c0080ce")
        doc = (ROOT / "docs/native-sprite-type3.md").read_text()
        self.assertIn("## First install attempt", doc)
        self.assertIn("8 `BRK` entries", doc)

    @unittest.skipUnless((ROOT / "config/restorations/demo11-native-type3b.json").exists(),
                         "requires the records-only target config")
    def test_records_only_target_is_recorded(self):
        cfg = json.loads((ROOT / "config/restorations/demo11-native-type3b.json").read_text())
        self.assertEqual(len(cfg["native_sprite_gap"]["manifests"]), 3)
        doc = (ROOT / "docs/native-sprite-type3.md").read_text()
        self.assertIn("## Records-only install", doc)
        self.assertIn("d568f18f77692babfbac898b93f5e72d18e656408be918039285a36c02870b3c", doc)


if __name__ == '__main__':
    unittest.main()
