"""Regression tests for the historical sprite report formats and acceptance rules."""
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import capture_fixtures
import qualify_phase_alignment as phase
import qualify_sprite_full_gap as full
import qualify_sprite_gap
import replay_sprite95 as replay95
import replay_sprite_entries as entries
import replay_sprite_slots as slots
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
        self.assertEqual(phase.series('native'),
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

    def phase_pair(self, frames):
        self.enterContext(patch.object(phase, 'CAPTURES', {'156': ('donor', 'native')}))
        self.body[0x10B:0x10D] = bytes.fromhex('5601')
        for frame in frames:
            self.body[0xE4] = frame & 0xff
            for directory in (self.donor, self.native):
                (directory / f'g{frame}.wram.bin').write_bytes(self.body)

    def test_loading_only_cannot_prove_phase_parity(self):
        self.phase_pair([200])
        self.assertEqual(list(phase.series('donor')), [200])
        with self.assertRaisesRegex(ValueError, '156.*g202'):
            phase.measure_all()

    def test_missing_phase_sample_cannot_hide_a_mismatch(self):
        self.phase_pair(range(200, 320, 2))
        self.assertTrue(phase.measure('156')['phase_exact'])
        path = self.native / 'g302.wram.bin'
        path.write_bytes(self.body)
        result = phase.measure('156')
        self.assertFalse(result['phase_exact'])
        self.assertEqual(result['mismatch_frames'], [302])
        path.unlink()
        with self.assertRaisesRegex(ValueError, '156.*g302'):
            phase.measure('156')

    def test_positive_offset_cannot_shorten_the_steady_window(self):
        self.phase_pair(range(200, 320, 2))
        for frame in range(202, 320, 2):
            (self.native / f'g{frame}.wram.bin').write_bytes(
                (self.donor / f'g{frame - 2}.wram.bin').read_bytes())
        with self.assertRaisesRegex(ValueError, 'steady'):
            phase.measure('156')

    def test_full_but_wrong_room_series_is_rejected(self):
        self.phase_pair(range(200, 320, 2))
        self.body[0x10C] = 0
        (self.donor / 'g318.wram.bin').write_bytes(self.body)
        with self.assertRaisesRegex(ValueError, '156.*g318'):
            phase.measure('156')

    def test_phase_log_requires_two_frame_steps_and_clean_quit(self):
        tags = [f'g{frame}' for frame in phase.FRAMES]
        log = ''.join(f'script f={frame} dump g{frame} ok\n' for frame in phase.FRAMES)
        log += 'script f=318 quit\n'
        path = self.native / 'run.log'
        path.write_text(log)
        phase.check_timing(self.native, tags)
        for bad in (log.replace('f=302', 'f=300'), log.replace('g302 ok', 'g302 partial'),
                    log.replace('quit', 'timeout')):
            path.write_text(bad)
            with self.assertRaisesRegex(ValueError, 'phase dump'):
                phase.check_timing(self.native, tags)

    def test_optional_dumps_distinguish_missing_from_damaged(self):
        rows = gap.room_samples('donor', 'native', ['r1'])
        self.assertEqual(rows['r1'], {'rows_equal': None, 'note': 'capture absent'})
        with self.assertRaises(FileNotFoundError):
            gap.wram('native', 'r1')
        (self.native / 'r1.wram.bin').write_bytes(self.body[:-1])
        with self.assertRaisesRegex(ValueError, 'WRAM size'):
            gap.wram('native', 'r1', optional=True)

    def prepare_entry(self):
        self.enterContext(patch.object(gap, 'ENTRY_ROOMS', {'156': 'donor'}))
        self.enterContext(patch.object(gap, 'combined_target', return_value=({}, [])))
        self.enterContext(patch.object(gap, 'module_views', return_value={'A4': {}}))
        self.native = self.native.rename(self.native.with_name('target-156-native-v1'))
        self.body[0x100] = 0x14
        self.body[0x10B:0x10D] = bytes.fromhex('5601')
        for directory in (self.native, self.donor):
            log = []
            for i, frame in enumerate((3783, 3883, 3983), 1):
                (directory / f'r{i}.wram.bin').write_bytes(self.body)
                log.append(f'script f={frame} dump r{i} ok')
            (directory / 'run.log').write_text('\n'.join([*log, 'script f=3983 quit']))

    def entry_report(self):
        return gap.entry_report('test', 'test', 'target', records=0, min_views=1)

    def test_partial_match_cannot_become_exact_by_losing_samples(self):
        self.prepare_entry()
        self.body[0xE4] += 1
        for tag in ('r2', 'r3'):
            (self.native / f'{tag}.wram.bin').write_bytes(self.body)
        report = self.entry_report()
        self.assertEqual(report['exact_rooms'], [])
        self.assertEqual(report['rooms']['156']['exact'], 1)
        self.assertEqual(report['rooms']['156']['checked'], 3)
        for tag in ('r2', 'r3'):
            (self.native / f'{tag}.wram.bin').unlink()
        with self.assertRaisesRegex(ValueError, '156.*r2'):
            self.entry_report()

    def test_missing_donor_or_matching_omissions_do_not_pass(self):
        self.prepare_entry()
        self.assertEqual(self.entry_report()['exact_rooms'], ['156'])
        for directory in (self.donor, self.native):
            (directory / 'r1.wram.bin').unlink()
            with self.assertRaisesRegex(ValueError, '156.*r1'):
                self.entry_report()

    def test_empty_actor_list_is_a_sample_but_another_room_is_not(self):
        self.prepare_entry()
        self.body[0x14C8] = 0
        path = self.donor / 'r1.wram.bin'
        path.write_bytes(self.body)
        entry = self.entry_report()['rooms']['156']
        self.assertEqual((entry['checked'], entry['exact']), (3, 2))
        for high, mode in ((0, 0x14), (1, 0x12)):
            self.body[0x10C], self.body[0x100] = high, mode
            path.write_bytes(self.body)
            with self.assertRaisesRegex(ValueError, '156.*r1'):
                self.entry_report()

    def test_entry_labels_must_refer_to_matching_frames(self):
        self.prepare_entry()
        path = self.donor / 'run.log'
        original = path.read_text()
        for bad in (original.replace('f=3883', 'f=3933'), original.replace('r2 ok', 'r2 partial'),
                    original.replace('quit', 'timeout')):
            path.write_text(bad)
            with self.assertRaisesRegex(ValueError, '156'):
                self.entry_report()

    def test_entry_report_uses_the_selected_replay_for_samples_and_counters(self):
        self.prepare_entry()
        root = self.local / 'replay'
        root.mkdir()
        self.donor.rename(root / 'donor')
        self.native.rename(root / self.native.name)
        gap.module_views.return_value = {'bank=A4': {}}
        result = gap.entry_report('test', 'test', 'target', records=0, min_views=1, locate=root.joinpath)
        self.assertEqual(result['exact_rooms'], ['156'])
        gap.module_views.assert_called_once_with(root / 'target-155-native-v1')

    def test_entry_scripts_cannot_hide_an_extra_command_in_the_first_line(self):
        inputs = self.local / 'recomp/inputs'
        inputs.mkdir(parents=True)
        script = b'dump map\ndump castle_idle\ndump r1\ndump r2\ndump r3\nquit\n'
        (inputs / 'sprite10-room156-shared.script').write_bytes(b'# Native\n' + script)
        (inputs / 'sprite11-room156-shared.script').write_bytes(b'wait 1\n' + script)
        hosts = {host: {} for host in (entries.DONOR, entries.five.TARGET, entries.eleven.TARGET)}
        with patch.object(entries, 'ROOT', self.local), patch.object(entries, 'ENTRY_ROOMS', {'156': 'donor'}):
            with self.assertRaisesRegex(ValueError, '156 entry scripts differ'):
                list(entries.fixtures(hosts))

    def test_slot_replay_requires_the_original_32_captures(self):
        cases = {}
        for slot, (target, donor, _) in slots.SLOTS.items():
            fixtures = slots.fixtures(slot, {target.TARGET: {}, donor: {}})
            for _, (name, script, receipt) in fixtures:
                self.assertNotIn(name, cases)
                self.assertEqual(script.startswith(b'turbo on\n'), receipt['host'] == target.TARGET)
                cases[name] = receipt['host']
        self.assertEqual(len(cases), 32)
        self.assertEqual(cases['sprite25-154-fine-donor-v1'], '7hero')
        self.assertEqual(cases['sprite10-15C-donor-v2'], 'cheap-demo')
        self.assertFalse(any(name.startswith('sprite12-15C-') for name in cases))

    def test_slot_12_only_room_15c_can_lack_entry_evidence(self):
        self.enterContext(patch.object(slots.slot12, 'single_target', return_value=({}, {}, 'test')))
        self.enterContext(patch.object(slots.slot12, 'module_view', return_value={}))
        self.body[0x1AB10] = 8
        for room in ('155', '157', '159', '15B'):
            for side in ('native', 'donor'):
                directory = self.local / f'sprite12-{room}-{side}-v1'
                directory.mkdir()
                for tag in ('r1', 'r2', 'r3', 'r4') if room == '155' else ('r1',):
                    (directory / f'{tag}.wram.bin').write_bytes(self.body)
        report = slots.slot12.qualify(self.local.joinpath)
        self.assertEqual(report['rooms']['15C'], {'donor_customs': [], 'native_customs': []})
        (self.local / 'sprite12-159-native-v1/r1.wram.bin').unlink()
        with self.assertRaises(FileNotFoundError):
            slots.slot12.qualify(self.local.joinpath)

    def test_slot_12_room_157_uses_its_own_four_frames(self):
        self.body[0x100] = 0x14
        self.body[0x10B:0x10D] = bytes.fromhex('5701')
        frames = [('map', 2108), ('castle_idle', 3613), ('r1', 3783),
                  ('r2', 3933), ('r3', 4083), ('r4', 4224)]
        for tag, _ in frames:
            (self.native / f'{tag}.wram.bin').write_bytes(self.body)
        log = ''.join(f'script f={f} dump {tag} ok\n' for tag, f in frames) + 'script f=4224 quit\n'
        path = self.native / 'run.log'
        path.write_text(log)
        slots.check_route(self.native, '12', '157', reference=False)
        path.write_text(log.replace('3933', '3883'))
        with self.assertRaisesRegex(ValueError, 'timing'):
            slots.check_route(self.native, '12', '157', reference=False)
        path.write_text(log)
        self.body[0x10C] = 0
        (self.native / 'r4.wram.bin').write_bytes(self.body)
        with self.assertRaisesRegex(ValueError, 'r4 wrong room'):
            slots.check_route(self.native, '12', '157', reference=False)

    def test_slot_25_fine_samples_cannot_disappear_after_entry(self):
        self.body[0x1AB10] = 8
        self.body[0x1AB9E] = 0x25
        for frame in range(140, 300, 10):
            self.body[0x14C8] = 8 if frame >= 160 else 0
            (self.donor / f'f{frame}.wram.bin').write_bytes(self.body)
        self.assertEqual(len(slots.slot25.fine_series(self.donor, reference=True)), 16)
        path = self.donor / 'f240.wram.bin'
        self.body[0x14C8] = 0
        path.write_bytes(self.body)
        with self.assertRaisesRegex(ValueError, 'f240'):
            slots.slot25.fine_series(self.donor, reference=True)
        path.unlink()
        with self.assertRaises(FileNotFoundError):
            slots.slot25.fine_series(self.donor, reference=True)

    def test_95_replay_pins_the_fine_clock_and_final_quit(self):
        frames, = [times for names, _, times in replay95.routes() if names == qualify_sprite_gap.PHASE]
        self.assertEqual([frames[f'f{f}'] for f in range(152, 200, 2)], list(range(4615, 4662, 2)))
        log = ''.join(f'script f={f} dump {tag} ok\n' for tag, f in frames.items()) + 'script f=4661 quit\n'
        path = self.native / 'run.log'
        path.write_text(log)
        replay95.check_timing(self.native, frames)
        for bad in (log.replace('4643 dump f180', '4644 dump f180'), log.replace('4661 quit', '4662 quit')):
            path.write_text(bad)
            with self.assertRaisesRegex(ValueError, 'timing'):
                replay95.check_timing(self.native, frames)

    def prepare_95_phase(self):
        self.enterContext(patch.object(qualify_sprite_gap, 'PHASE', ('donor', 'native')))
        self.body[0x10B:0x10D] = bytes.fromhex('6c01')
        self.body[0x14C8 + 8] = 8
        self.body[0x9E + 8] = 0x36
        self.body[0x1AB10 + 8] = 8
        self.body[0x1AB9E + 8] = 0x95
        for directory, onset in ((self.donor, 168), (self.native, 162)):
            for frame in range(152, 200, 2):
                self.body[0x100] = 0x13 if frame < onset else 0x14
                self.body[0xE4 + 8] = 191 - max(0, frame - onset) // 2
                (directory / f'f{frame}.wram.bin').write_bytes(self.body)

    def test_95_phase_requires_both_complete_series(self):
        self.prepare_95_phase()
        result = qualify_sprite_gap.phase_report()
        self.assertEqual((result['frame_gap'], result['observed_offset']), (6, 3))
        for directory in (self.native, self.donor):
            (directory / 'f180.wram.bin').unlink()
            with self.assertRaisesRegex((ValueError, FileNotFoundError), 'f180'):
                qualify_sprite_gap.phase_report()

    def test_95_phase_checks_interior_motion_and_actor_identity(self):
        self.prepare_95_phase()
        path = self.donor / 'f180.wram.bin'
        original = path.read_bytes()
        for address in (0xE4 + 8, 0x14C8 + 8, 0x9E + 8, 0x1AB10 + 8, 0x1AB9E + 8, 0x10C, 0x100):
            body = bytearray(original)
            body[address] = 0
            path.write_bytes(body)
            with self.subTest(address=hex(address)), self.assertRaisesRegex(ValueError, 'f180'):
                qualify_sprite_gap.phase_report()

    def test_95_phase_rejects_a_shared_detour_with_matching_endpoints(self):
        self.prepare_95_phase()
        for directory in (self.native, self.donor):
            path = directory / 'f180.wram.bin'
            body = bytearray(path.read_bytes())
            body[0xE4 + 8] += 1
            path.write_bytes(body)
        with self.assertRaisesRegex(ValueError, 'f180'):
            qualify_sprite_gap.phase_report()

    def stalled_pair(self):
        self.enterContext(patch.object(full, 'STALLED_ROOMS', {'085': ('donor', 'native')}))
        self.body[0x10B] = 0x85
        for directory, mode, later in ((self.donor, 0x14, 14574), (self.native, 0x12, 3978)):
            self.body[0x100] = mode
            for tag, counter in (('r1', 3978), ('r2', later)):
                self.body[0x13:0x15] = counter.to_bytes(2, 'little')
                (directory / f'{tag}.wram.bin').write_bytes(self.body)
            (directory / 'run.log').write_text(
                'script f=3783 dump r1 ok\nscript f=3883 dump r2 ok\nscript f=3883 quit\n')

    def test_stall_needs_both_dumps_from_each_host(self):
        self.stalled_pair()
        entry = full.stalled_report(capture_fixtures.capture_dir)['085']
        self.assertTrue(entry['native_frozen'])
        self.assertEqual(entry['donor'], dict(mode=0x14, frame=3978, frame_later=14574, frozen=False))
        for directory in (self.native, self.donor):
            for tag in ('r1', 'r2'):
                path = directory / f'{tag}.wram.bin'
                original = path.read_bytes()
                path.unlink()
                with self.subTest(path=path), self.assertRaises(FileNotFoundError):
                    full.stalled_report(capture_fixtures.capture_dir)
                path.write_bytes(original)

    def test_stall_needs_distinct_frames_in_the_same_room(self):
        self.stalled_pair()
        log = self.native / 'run.log'
        original = log.read_text()
        for bad in (original.replace('3883', '3783'), original.replace('r2 ok', 'r2 partial'),
                    original.replace('quit', 'timeout')):
            log.write_text(bad)
            with self.assertRaisesRegex(ValueError, 'frames'):
                full.stalled_report(capture_fixtures.capture_dir)
        log.write_text(original)
        self.body[0x10C] = 1
        (self.native / 'r2.wram.bin').write_bytes(self.body)
        with self.assertRaisesRegex(ValueError, 'room 085'):
            full.stalled_report(capture_fixtures.capture_dir)

    def test_mode_change_is_not_a_stall_even_if_counter_matches(self):
        self.stalled_pair()
        self.body[0x100] = 0x14
        (self.native / 'r2.wram.bin').write_bytes(self.body)
        self.assertFalse(full.stalled_report(capture_fixtures.capture_dir)['085']['native_frozen'])

    def test_full_entry_does_not_shrink_to_the_remaining_match(self):
        self.body[0x100] = 0x14
        for directory in (self.native, self.donor):
            (directory / 'r1.wram.bin').write_bytes(self.body)
        with self.assertRaisesRegex(ValueError, '142.*r2'):
            full.entry_room('142', self.donor, self.native, ('r1', 'r2'))

    def test_phase_comparison_rejects_a_gap_before_alignment(self):
        for directory in (self.native, self.donor):
            for tag in ('h160', 'h162'):
                (directory / f'{tag}.wram.bin').write_bytes(self.body)
        with self.assertRaisesRegex(FileNotFoundError, 'h161'):
            full.oneframe_phase(self.donor, self.native, 160, 3, 'h')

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
