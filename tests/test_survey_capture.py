"""Exercise M1 survey retries, receipt identity and report attribution."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import audit_demo11_music_selection as selection
from capture_dumps import dump_tags
import frame_phase
import survey_capture as survey
import survey_demo11_courses as courses
import world_parity
from restore_star_world_1 import sha


class SurveyCaptureTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.probes = self.root / 'local/probes'
        for module in (survey, courses, selection, frame_phase, world_parity):
            self.enterContext(patch.object(module, 'ROOT', self.root))
            if module != survey:
                self.enterContext(patch.object(module, 'PROBE_DIR', self.probes))
        self.target = 'fixture'
        self.enterContext(patch.dict(survey.RESTORATIONS, fixture={'binary': 'game'}))
        self.put('local/build/fixture/game', b'native')
        self.build = dict(target=self.target, rom_sha256='rom', binary_sha256=sha(b'native'),
                          analysis={}, native_content={'packs': []}, runtime_patches=[])
        self.put('local/build/fixture/m1-build.json', json.dumps(self.build).encode())
        self.put('local/build/snesref/snesref', b'reference')
        self.put('config/restorations/fixture.json', b'{"output":{"sha256":"rom"},"code_patches":[]}')
        self.put('config/music-level-targets.json', b'{"entries":[{"room":"00B","target":"83"}]}')
        self.script = self.put('local/probes/course-001.script', b'dump entry240\ndump entry600\nquit\n')
        self.out = self.root / 'result.json'

    def put(self, name, data):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return path

    def populate(self, name, host='native', script=None):
        directory = survey.capture_dir(name)
        data = (script or self.script).read_bytes()
        receipt = dict(target=self.target, stage=host, rom_sha256='rom', route_sha256=sha(data),
                       host_binary_sha256=sha(host.encode()), interpreter_only_requested=False,
                       renderer_override=None, audio_device_rate_override=None, audio_diagnostics=False,
                       lle_bounce_override='upstream default', separate_echo_compatibility='1',
                       apu_master_clock_override='1', reference_core_options='snes9x_echo_buffer_hack=enabled',
                       native_content=None)
        if host == 'native':
            receipt.update(self.build)
        self.put(directory / 'receipt.json', json.dumps(receipt).encode())
        self.put(directory / 'input.script', b'turbo on\n' + data)
        self.put(directory / 'run.log', b'exit: script quit after 3 frames' if host == 'native'
                 else b'script f=3 quit\n[wav closed: ok]')
        wram = bytearray(0x20000)
        wram[0x100], wram[0x13bf] = 0x14, 1
        for tag in dump_tags(data):
            self.put(directory / (tag + '.wram.bin'), wram)
        return directory

    def test_nonstandard_options_and_stale_build_cannot_be_reused(self):
        for host, changes in (
                ('reference', dict(reference_core_options='defaults')),
                ('native', dict(interpreter_only_requested=None, audio_diagnostics=0,
                                renderer_override='optimized', audio_device_rate_override=48000,
                                separate_echo_compatibility='0', apu_master_clock_override='0',
                                lle_bounce_override='0', native_content=None, runtime_patches=['x'],
                                analysis={'other': True}))):
            directory = self.populate(host, host)
            receipt = survey.verify_capture(directory, host, self.target, self.script)
            for key, bad in changes.items():
                with self.subTest(key=key), self.assertRaises(ValueError):
                    self.put(directory / 'receipt.json', json.dumps({**receipt, key: bad}).encode())
                    survey.verify_capture(directory, host, self.target, self.script)

    def test_zero_filled_samples_cannot_confirm_parity(self):
        directory = self.populate('zero')
        self.put(directory / 'entry600.fb.bgrx', bytes(256 * 224 * 4))
        with self.assertRaisesRegex(ValueError, 'empty sample'):
            frame_phase.scene(directory, 'entry600')
        self.put(directory / 'entry600.wram.bin', bytes(0x20000))
        with self.assertRaisesRegex(ValueError, 'empty sample'):
            survey.verify_capture(directory, 'native', self.target, self.script)

    def test_map_or_stall_on_both_hosts_is_not_world_parity(self):
        self.put('config/world-map.json', b'{"worlds":{"test":{"rooms":["001"],"name":"test"}}}')
        self.put('config/demo11-level-index.json', b'{"entries":[{"level":"001","translevel":"001"}]}')
        for host in ('native', 'reference'):
            directory = self.populate('world-test-001-' + host, host)
            for tag in ('entry240', 'entry600'):
                self.put(directory / (tag + '.info.json'), b'{"frame":1}')
                self.put(directory / (tag + '.fb.bgrx'), b'x' * (256 * 224 * 4))
            path = directory / 'entry600.wram.bin'
            data = bytearray(path.read_bytes())
            data[0x100] = 0x0e
            path.write_bytes(data)
        with patch.object(sys, 'argv', ['world_parity.py', '--world', 'test', '--target', self.target]):
            world_parity.main()
        report = json.loads((self.root / 'local/reports/world-parity-test.json').read_text())
        self.assertEqual(report['rooms']['001']['status'], 'invalid-sample')

    def test_phase_requires_gameplay_on_each_host(self):
        def capture(host, target, script, name):
            directory = self.populate(name, host, script)
            self.put(directory / 'd00.fb.bgrx', b'x' * (256 * 224 * 4))
            if host == 'native':
                path = directory / 'd00.wram.bin'
                data = bytearray(path.read_bytes())
                data[0x100] = 0x12
                path.write_bytes(data)
            return directory

        with patch.object(frame_phase, 'capture', side_effect=capture), patch.object(
                sys, 'argv', ['frame_phase.py', '--translevel', '001', '--frames', '1']):
            with self.assertRaisesRegex(ValueError, 'native never reached gameplay'):
                frame_phase.main()

    def test_active_intro_does_not_replace_historical_scripts(self):
        original = self.script.read_bytes()
        for target in ('demo11-native-product-r52', courses.ACTIVE_PRODUCT):
            with self.subTest(target=target):
                courses.prepare(1, 1, target)
                active = self.probes / target / 'course-001.script'
                self.assertEqual(self.script.read_bytes(), original)
                script = active.read_text()
                self.assertIn('until16 010b == 014d', script)
                self.assertLess(script.index('until 0100 == 0e'), script.index('poke 1f11'))
                self.assertNotIn('turbo on', script)
                self.assertEqual(dump_tags(script.encode()), ['entry240', 'entry600'])
        self.assertEqual(courses.probe_dir(courses.TARGET), self.probes)
        self.assertEqual(courses.probe_dir('demo11-native-product-r45'), self.probes)

    def test_partial_run_preserves_evidence_and_requires_new_prefix(self):
        original = self.put('local/captures/part-001/entry600.wram.bin', bytes(0x20000))
        with patch.object(survey.subprocess, 'run') as run:
            self.assertEqual(courses.run(1, 1, self.target, 'part-'), 1)
            run.assert_not_called()
        self.assertEqual(original.read_bytes(), bytes(0x20000))
        with self.assertRaises(FileExistsError):
            survey.capture('native', self.target, self.script, 'part-001')
        with self.assertRaises(ValueError):
            survey.capture_dir('../elsewhere')

    def test_reference_and_native_cannot_be_swapped_or_reused_after_script_change(self):
        self.populate('data-001')
        with patch.object(survey.subprocess, 'run') as run:
            self.assertEqual(courses.run(1, 1, self.target, 'data-', 'native'), 0)
            self.assertEqual(courses.run(1, 1, self.target, 'data-', 'reference'), 1)
            courses.report(1, 1, self.target, 'data-', self.out, 'native')
            self.assertEqual(json.loads(self.out.read_text())['host'], 'native')
            self.script.write_bytes(b'dump other\nquit\n')
            self.assertEqual(courses.run(1, 1, self.target, 'data-', 'native'), 1)
            run.assert_not_called()

    def test_playable_requires_the_requested_translevel(self):
        directory = self.populate('survey-001', 'reference')
        data = bytearray(0x20000)
        data[0x100] = 0x14
        data[0x10b:0x10d] = bytes.fromhex('4b01')
        for echoed, expected in ((0, 'wrong-translevel'), (1, 'playable')):
            data[0x13bf] = echoed
            self.put(directory / 'entry600.wram.bin', data)
            output = self.root / f'course-{echoed}.json'
            courses.report(1, 1, self.target, 'survey-', output)
            result = json.loads(output.read_text())
            self.assertEqual(result['entries'][0]['result'], expected)

    def test_forced_and_incomplete_world_retries_use_new_directories(self):
        original = self.populate('world')
        with patch.object(world_parity, 'capture') as capture:
            for force in (False, True):
                world_parity.world_capture('native', self.target, self.script, 'world', force)
                self.assertNotEqual(capture.call_args.args[-1], 'world')
                self.assertTrue((original / 'receipt.json').exists())
        for tag in ('entry240', 'entry600'):
            self.put(original / (tag + '.info.json'), b'{"frame":1}')
            self.put(original / (tag + '.fb.bgrx'), b'x' * (256 * 224 * 4))
        self.assertEqual(world_parity.world_capture('native', self.target, self.script, 'world', False),
                         original)

    def test_process_success_without_completion_is_rejected(self):
        def incomplete(*args, **kwargs):
            directory = self.populate('new')
            self.put(directory / 'run.log', b'TIMEOUT')

        with patch.object(survey.subprocess, 'run', side_effect=incomplete):
            with self.assertRaisesRegex(ValueError, 'incomplete run'):
                survey.capture('native', self.target, self.script, 'new')

    def test_wrong_room_cannot_confirm_selection_or_change_target(self):
        script = self.put('local/probes/room-00B.script', selection.script(11).encode())
        path = self.populate('audit-00B', script=script) / 'arrived.wram.bin'
        data = bytearray(path.read_bytes())
        data[0x100], data[0xdda] = 0x14, 0x83
        for room, status in ((12, 'wrong-room'), (11, 'correct')):
            data[0x10b] = room
            path.write_bytes(data)
            out = self.root / f'{room}.json'
            result = selection.report([11], self.target, 'audit-', out)
            self.assertEqual(result[0]['status'], status)
            self.assertEqual(json.loads(out.read_text())['target'], self.target)

    def test_phase_repeats_leave_both_scripts_and_capture_pairs(self):
        def capture(host, target, script, name):
            directory = self.populate(name, host, script)
            self.put(directory / 'd00.fb.bgrx', b'x' * (256 * 224 * 4))
            return directory

        with patch.object(frame_phase, 'capture', side_effect=capture), patch.object(
                sys, 'argv', ['frame_phase.py', '--translevel', '001', '--frames', '1']):
            frame_phase.main()
            frame_phase.main()
        self.assertEqual(len(list(self.probes.glob('phase-*.script'))), 2)
        self.assertEqual(len(list((self.root / 'local/captures').glob('phase-*'))), 4)
        self.assertEqual(len(list((self.root / 'local/reports').glob('phase-*.json'))), 2)
