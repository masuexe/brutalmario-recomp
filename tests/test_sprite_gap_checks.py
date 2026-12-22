"""Regression tests for the historical sprite report formats and acceptance rules."""
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import capture_fixtures
import qualify_phase_alignment
import qualify_sprite_gap
import sprite_gap_checks as gap


class SpriteGapTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.local = Path(tmp.name)
        self.enterContext(patch.object(capture_fixtures, 'LOCAL', self.local))
        self.donor = self.local / 'captures/donor'
        self.native = self.local / 'recovered-captures/native'
        for directory in (self.donor, self.native):
            directory.mkdir(parents=True)
        self.body = bytearray(131072)
        self.body[0x14C8] = 8
        self.body[0x9E] = 36
        self.body[0x1AB9E] = 0x12
        self.body[0xE4], self.body[0x14E0] = 2, 1
        self.body[0xD8], self.body[0x14D4] = 4, 3

    def test_raw_phase_and_entry_rows_use_different_custom_rules(self):
        (self.native / 'g200.wram.bin').write_bytes(self.body)
        (self.native / 'r1.wram.bin').write_bytes(self.body)
        self.assertEqual(qualify_phase_alignment.series('native'),
                         {200: (0, ((0, 36, 0x12, 258, 772),))})
        self.assertEqual(qualify_sprite_gap.entry_rows('native'),
                         [dict(slot=0, sprite=36, x=258, custom=None)])
        self.body[0x1AB10] = 8
        self.assertEqual(gap.actors(self.body), [dict(slot=0, sprite=36, custom=0x12, x=258, y=772)])

    def test_phase_ties_preserve_each_scan_order(self):
        donor, native = {2: ()}, {0: (), 2: ()}
        offsets = range(-2, 3)
        self.assertEqual(gap.best_alignment(donor, native, offsets, prefer_nearest=False), (-2, 1, 1))
        self.assertEqual(gap.best_alignment(donor, native, offsets, prefer_nearest=True), (0, 1, 1))
        with self.assertRaisesRegex(ValueError, 'no overlapping'):
            gap.best_alignment(donor, {7: ()}, offsets, prefer_nearest=True)

    def test_optional_dumps_distinguish_missing_from_damaged(self):
        rows = gap.room_samples('donor', 'native', ['r1'])
        self.assertEqual(rows['r1'], {'rows_equal': None, 'note': 'capture absent'})
        with self.assertRaises(FileNotFoundError):
            gap.wram('native', 'r1')
        (self.native / 'r1.wram.bin').write_bytes(self.body[:-1])
        with self.assertRaisesRegex(ValueError, 'WRAM size'):
            gap.wram('native', 'r1', optional=True)

    def test_filtering_a_slot_and_requiring_it_exclusively(self):
        self.body[0x1AB10] = 8
        (self.donor / 'r1.wram.bin').write_bytes(self.body)
        self.body[0x14C9] = 8
        for tag in ('r1', 'r2', 'r3'):
            (self.native / f'{tag}.wram.bin').write_bytes(self.body)
        for tag in ('r2', 'r3'):
            (self.donor / f'{tag}.wram.bin').write_bytes(self.body)
        rows = gap.samples('donor', 'native', only_slot=0x12)
        self.assertTrue(rows['r1']['rows_equal'])
        with self.assertRaisesRegex(ValueError, 'only slot'):
            gap.single_slot_samples('donor', 'native', 0x12)
        with self.assertRaisesRegex(ValueError, 'missing a sample'):
            gap.samples('donor', 'native', only_slot=0x11)

    def test_y_tolerance_does_not_relax_identity_or_count(self):
        row = gap.actors(self.body)[0]
        sample = dict(donor=[row], native=[dict(row, y=row['y'] + 5)])
        gap.check_y_gap({'r1': sample}, 5)
        for native in ([], [dict(row, y=row['y'] - 6)], [dict(row, x=1)], [dict(row, slot=1)]):
            with self.subTest(native=native), self.assertRaises(ValueError):
                gap.check_y_gap({'r1': dict(sample, native=native)}, 5)

    def test_bank_threshold_uses_last_summary_and_rejects_brk(self):
        log = self.native / 'run.log'
        line = '[native-seven] bank=AB resolutions=3 executed_page_instructions={}\n'
        log.write_text(line.format(10001) + line.format(10000))
        self.assertEqual(gap.module_view('native', 'AB', threshold=1000)['page_instructions'], 10000)
        with self.assertRaises(ValueError):
            gap.module_view('native', 'AB')
        log.write_text(line.format(10001) + 'BRK\n')
        with self.assertRaisesRegex(ValueError, 'BRK'):
            gap.module_view('native', 'AB')

    def test_installed_record_and_relocation_are_separate_checks(self):
        recipe = dict(record=dict(native_raw='abcd', slot='12'),
                      unapplied_rom_patches=[dict(offset=1)],
                      code=dict(native_address='AB1234', source_address='CD1234'))
        rom = bytes.fromhex('00abcd')
        self.assertEqual(gap.check_record(rom, recipe), 1)
        recipe['code']['source_address'] = 'CD1235'
        with self.assertRaisesRegex(ValueError, 'low 16'):
            gap.check_record(rom, recipe)
        self.assertEqual(gap.check_record(rom, recipe, keep_low_bits=False), 1)
        with self.assertRaisesRegex(ValueError, 'installed record'):
            gap.check_record(rom[:-1], recipe, keep_low_bits=False)
