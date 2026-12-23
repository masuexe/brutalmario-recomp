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
import native_sprite_gap
from audit_star_boss_donors import sprite_table
from prepare_rom import verify
from restore_star_world_1 import lorom, sha


@unittest.skipUnless(all(gaps.rom_path(name).is_file() for name in (*type3.DONORS, gaps.RECIPIENT)),
                     'requires pinned local donor and recipient assets')
class SpriteType3Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = type3.audit()
        cls.seven = gaps.verified_rom('7hero')
        cls.base = gaps.verified_rom(gaps.RECIPIENT)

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
        boss = gaps.verified_rom('boss')
        blocks = {'C0': (0x986D7, 0x987A4), 'C1': (0x9AE08, 0x9AEDD), 'C2': (0xADD21, 0xADE48)}
        for slot, (start, end) in blocks.items():
            self.assertEqual(sha(self.seven[start:end]),
                             self.report['donors']['7hero']['records'][slot]['block_sha256'])
            self.assertEqual(boss[start:end], self.seven[start:end])

    def test_constructor_relocates_only_the_five_table_reads(self):
        start = lorom(0x10B0C0)
        donor = self.seven[start:start + 40]
        entry = lorom(0x3181D1)
        self.assertEqual(self.base[entry:entry + 32].hex(),
                         'c220b97a828500e220b97c828502b980829f28ab7fb981829f34ab7f28ab7a6b')
        # LDA table,Y keeps the opcode and takes the recipient table operand.
        read = bytes.fromhex('b95db1')
        self.assertEqual(donor.count(read), 5)
        expected = donor.replace(read, bytes.fromhex('b97282'))
        recipe = json.loads((ROOT / 'config/native-content/type3-constructor.json').read_text())
        self.assertEqual(bytes.fromhex(recipe['code']['raw_payload']), expected)
        self.assertEqual(recipe['code']['native_address'], 'CE8000')
        verify(expected, recipe['code'], 'relocated constructor')

    def check_patch(self, expected, recipe, offset, after):
        before = self.base[offset:offset + len(after)]
        change, = recipe['unapplied_rom_patches']
        self.assertEqual((change['offset'], change['before'], change['after']),
                         (offset, before.hex(), after.hex()), recipe['id'])
        expected[offset:offset + len(after)] = after

    def check_install(self, target, *, constructor):
        cfg, pairs = native_sprite_gap.settings(target)
        self.assertEqual(cfg['base_restoration'], gaps.RECIPIENT)
        verify(self.base, cfg['base_output'], target + ' base')
        banks = {0xC0: 0xCB, 0xC1: 0xCC, 0xC2: 0xCD}
        names = [f'type3-{slot:02x}-block' for slot in banks]
        if constructor:
            names.insert(0, 'type3-constructor')
        self.assertEqual(cfg['native_sprite_gap'], {
            'manifests': [f'config/native-content/{name}.json' for name in names]})
        recipes = {recipe['id']: recipe for _, recipe in pairs}
        self.assertEqual(list(recipes), names)

        # Derive the only permitted edits independently of the recipe patches.
        expected = bytearray(self.base)
        if constructor:
            self.check_patch(expected, recipes['type3-constructor'],
                             lorom(0x3181D1), bytes.fromhex('5c0080ce'))
        table = sprite_table(self.base)[2]
        for slot, bank in banks.items():
            recipe = recipes[f'type3-{slot:02x}-block']
            row = self.report['donors']['7hero']['records'][f'{slot:02X}']
            record = bytearray.fromhex(row['raw'])
            record[10] = record[13] = bank  # Init and main bank bytes.
            self.check_patch(expected, recipe, lorom(table) + slot * 16, record)

            start, end = int(row['block_start'], 16), int(row['block_end'], 16)
            address = (bank << 16) | (type3.file_address(start) & 0xffff)
            code = recipe['code']
            self.assertEqual(code['native_address'], f'{address:06X}')
            self.assertEqual(bytes.fromhex(code['raw_payload']), self.seven[start:end])
            verify(self.seven[start:end], code, recipe['id'])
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

    def test_first_install_with_constructor_redirect(self):
        self.check_install('demo11-native-type3', constructor=True)

    def test_records_only_install_preserves_constructor(self):
        self.check_install('demo11-native-type3b', constructor=False)


if __name__ == '__main__':
    unittest.main()
