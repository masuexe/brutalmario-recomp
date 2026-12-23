#!/usr/bin/env python3
"""Review gates for the runtime practice cheats."""
import hashlib
import io
import subprocess
import sys
import tempfile
import unittest
import uuid
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))

from active_host import BINARY, TARGET, run_session
from capture_fixtures import capture_dir
from live_input import append
from sprite_replay import check_timing, native_host, outputs
import play_native_cheats as cheats
from practice_parity import emit_pair, run_case
import runtime_patches
from host_test_support import build_host_test


class CheatScriptTests(unittest.TestCase):
    def test_room_teleport_encoding(self):
        text = cheats.build_script(room=0x151)
        self.assertIn("poke 19b8 51", text)
        self.assertIn("poke 19d8 05", text)
        text = cheats.build_script(room=0x0A6)
        self.assertIn("poke 19b8 a6", text)
        self.assertIn("poke 19d8 04", text)
        text = cheats.build_script(room=0x1FF)
        self.assertIn("poke 19b8 ff", text)
        self.assertIn("poke 19d8 05", text)
        text = cheats.build_script(room=0x000)
        self.assertIn("poke 19b8 00", text)
        self.assertIn("poke 19d8 04", text)

    def test_persistent_cheats(self):
        text = cheats.build_script(invincible=True, air_swim=True)
        self.assertIn("forcepoke 1490 40", text)
        self.assertIn("forcepoke 85 01", text)

    def test_lives_and_complete_all(self):
        text = cheats.build_script(lives=50)
        self.assertIn("poke 0dbe 32", text)
        text = cheats.build_script(complete_all=True)
        self.assertIn("poke 1ea2 9f", text)
        self.assertIn("poke 1f27 01010101", text)

    def test_room_range_is_checked(self):
        with self.assertRaises(ValueError):
            cheats.validate_room(0x200)
        with self.assertRaises(ValueError):
            cheats.validate_map(0x200, 0)

    @unittest.skipUnless((capture_dir("cheat-room151") / "e1.wram.bin").exists(),
                         "requires the room 151 cheat capture")
    def test_room_151_capture_reached_the_room(self):
        wram = (capture_dir("cheat-room151") / "e1.wram.bin").read_bytes()
        self.assertEqual(hashlib.sha256(wram).hexdigest(),
                         "d115991d22e4e1027661ca0fc45efd811a9328d9d060b8bce6e2f79cb83fc2ac")
        room = int.from_bytes(wram[0x10B:0x10D], "little")
        self.assertEqual(room, 0x151)
        customs = [wram[0x1AB9E + s] for s in range(12) if wram[0x14C8 + s]]
        self.assertEqual(customs, [0x9C, 0x9C, 0x9C])

    @unittest.skipUnless((capture_dir("cheat-map") / "m1.wram.bin").exists(),
                         "requires the map teleport capture")
    def test_map_capture_reached_the_position(self):
        wram = (capture_dir("cheat-map") / "m1.wram.bin").read_bytes()
        self.assertEqual(hashlib.sha256(wram).hexdigest(),
                         "c647311cfed35c5b31aa895dff9b2843a72ee53c48e7efe331d388f7ebee9a79")
        self.assertEqual(wram[0x1F11], 6)
        self.assertEqual(wram[0x1F17] | (wram[0x1F18] << 8), 0x128)
        self.assertEqual(wram[0x1F19] | (wram[0x1F1A] << 8), 0x1E8)

    @unittest.skipUnless((capture_dir("cheat-swim") / "e1.wram.bin").exists(),
                         "requires the air swim capture")
    def test_air_swim_capture_sets_the_water_flag(self):
        wram = (capture_dir("cheat-swim") / "e1.wram.bin").read_bytes()
        self.assertEqual(hashlib.sha256(wram).hexdigest(),
                         "04596b14d62ff14d41a73ed9c0f845b872ffc888ce195bb68e410bf46acfa9e2")
        self.assertEqual(wram[0x85], 1)


class PracticeEntryTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()

    def emit(self, *options):
        with tempfile.TemporaryDirectory() as tmp:
            return emit_pair(Path(tmp), self.root, options)

    def test_room_options_and_save_selection(self):
        room = ('--room', '$0FF')
        fresh = self.emit(*room)
        self.assertEqual(fresh, self.emit(*room, '--fast'))
        legacy = self.emit(*room, '--legacy-entry')
        self.assertTrue(legacy.startswith('wait 600\n'))
        self.assertNotIn('until', legacy)
        self.assertNotIn('poke 94 ', fresh)
        saved = self.emit(*room, '--existing-save')
        self.assertNotEqual(saved, fresh)
        complete = self.emit(*room, '--complete-all')
        save = self.root / 'saves/save.srm'
        save.parent.mkdir()
        save.write_bytes(b'preserve')
        self.assertEqual(self.emit(*room), saved)
        self.assertEqual(self.emit(*room, '--complete-all', '--existing-save'), complete)
        stars = self.emit(*room, '--stars', '99')
        self.assertEqual(stars.splitlines()[-2:], ['poke 0f48 63', 'turbo off'])
        self.assertEqual(list(save.parent.iterdir()), [save])
        self.assertEqual(save.read_bytes(), b'preserve')

    @unittest.skipUnless(BINARY.is_file(), 'requires the active host')
    def test_assisted_room_0ff_at_script_end_and_after_reload(self):
        root = ROOT / 'local/captures' / f'{TARGET}-practice-{uuid.uuid4().hex[:12]}'
        for name in ('fresh', 'reload', 'complete'):
            with self.subTest(name=name):
                run_case(root, name)

    @unittest.skipUnless(BINARY.is_file(), 'requires the active host')
    def test_map_transfer_at_script_end(self):
        root = ROOT / 'local/captures' / f'{TARGET}-map-{uuid.uuid4().hex[:12]}'
        run_case(root, 'map')


class LiveConsoleTests(unittest.TestCase):
    @unittest.skipUnless(BINARY.is_file(), 'requires the active host')
    def test_live_stars_written_once_on_active_host(self):
        native_host(TARGET)
        root = ROOT / 'local/captures' / f'{TARGET}-live-{uuid.uuid4().hex[:12]}'
        root.mkdir(parents=True)
        live = root / 'cheats.script'
        cheats.console_command({}, ['stars', '99'], self.fail, lambda lines: append(root, lines))
        append(root, ['dump seeded', 'poke 0f48 07', 'dump changed', 'quit'])
        proc, session = run_session(root / 'host', '', capture_pixels=False,
                                    extra_env={'SNESRECOMP_CHEAT_SCRIPT': str(live)})
        self.assertEqual(proc.returncode, 0, proc.stderr[-1000:])
        outputs(session, live.read_bytes())
        check_timing(session, {'seeded': 2, 'changed': 4})
        for tag, stars in [('seeded', 99), ('changed', 7)]:
            self.assertEqual((session / f'{tag}.wram.bin').read_bytes()[0x0f48], stars)

    def test_terminal_commands_on_fresh_drained_and_busy_queues(self):
        runtime_patches.prepare_runtime()
        with tempfile.TemporaryDirectory() as temp:
            exe = Path(temp) / 'live_script'
            build_host_test(ROOT / 'tests/live_script_test.c', exe)
            for mode in ('fresh', 'drained', 'busy'):
                with self.subTest(mode=mode):
                    self.run_console(exe, mode)

    def run_console(self, exe, mode):
        play = exe.parent / mode
        play.mkdir()
        (play / 'startup').write_text('press right 3\n' if mode == 'busy' else 'turbo off\n')
        output = io.StringIO()

        def commands():
            yield 'music 2A'
            yield 'stars 99'
            yield 'teleport 0x151'
            # Start the probe only after the terminal has written its files.
            (play / 'cheats.script').rename(play / 'incoming')
            env = child.Popen.call_args.kwargs['env']
            subprocess.run([exe, mode], env=env, cwd=play, check=True, timeout=15)
            yield 'quit'

        with patch.object(cheats, 'subprocess') as child, patch('sys.stdin', commands()), \
                redirect_stdout(output):
            child.Popen.return_value.poll.return_value = None
            self.assertEqual(cheats.console_loop([str(exe), mode], {}, play), 0)
        self.assertIn('stars 99 queued for one write', output.getvalue())
        self.assertIn('teleport queued for room 0x151', output.getvalue())
        self.assertIn('music 2A', output.getvalue())
        self.assertFalse((play / 'cheats.force').exists())
        self.assertFalse((play / 'cheats.script').exists())

    def test_console_command_rejects_bad_values_without_raising(self):
        state = {'invincible': False, 'swim': False, 'lives': None, 'music': None}
        events = []
        write = lambda: events.append('write')
        queue = lambda lines: events.append(list(lines))
        for parts in (['music', '0xx48'], ['lives', 'abc'], ['teleport', 'zzz'],
                      ['music'], ['stars'], ['stars', 'oops'], ['teleport', '0x200'], ['bogus']):
            message = cheats.console_command(state, parts, write, queue)
            self.assertIsInstance(message, str)
            self.assertTrue(message)
        self.assertIsNone(state['music'])
        self.assertEqual(events, [])


if __name__ == "__main__":
    unittest.main()
