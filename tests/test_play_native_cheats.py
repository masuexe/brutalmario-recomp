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
import play_windows_target as windows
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

    def emit(self, *options, play_dir=None):
        scripts = []
        for launcher in (cheats, windows):
            path = self.root / (launcher.__name__ + '.script')
            path.unlink(missing_ok=True)
            argv = [launcher.__name__, '--target', TARGET, '--play-dir', str(play_dir or self.root),
                    *options, '--emit', str(path)]
            with patch.object(sys, 'argv', argv), redirect_stdout(io.StringIO()):
                launcher.main()
            scripts.append(path.read_text())
        self.assertEqual(*scripts)
        return scripts[0]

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
        fresh = root / 'fresh'
        for name, frame, options in [('fresh', 2034, []), ('saved', 982, []),
                                     ('complete', 2046, ['--complete-all'])]:
            seed = fresh / 'saves/save.srm' if name == 'saved' else None
            script = self.emit('--room', '0x0ff', *options, play_dir=fresh)
            script += 'dump arrival\nturbo on\nwait 60\ndump first\nwait 60\ndump later\nquit\n'
            proc, session = run_session(root / name, script, capture_pixels=False, seed_save=seed)
            self.assertEqual(proc.returncode, 0, proc.stderr[-1000:])
            outputs(session, script.encode())
            check_timing(session, {'arrival': frame, 'first': frame + 60, 'later': frame + 120})
            positions = []
            for tag in ('arrival', 'first', 'later'):
                wram = (session / f'{tag}.wram.bin').read_bytes()
                self.assertEqual((wram[0x100], wram[0x71]), (0x14, 0))
                self.assertEqual(int.from_bytes(wram[0x10B:0x10D], 'little'), 0x0FF)
                if name == 'complete':
                    self.assertEqual(wram[0x1EA2:0x1F02], b'\x9f' * 96)
                    self.assertEqual(wram[0x1F02:0x1F11], b'\xff' * 15)
                    self.assertEqual(wram[0x1F27:0x1F2B], b'\x01' * 4)
                for slot in (8, 9):
                    self.assertEqual(wram[0x14C8 + slot], 8)
                    self.assertEqual(wram[0x1AB9E + slot], 0x2A)
                positions.append(wram[0xD8 + 9] | (wram[0x14D4 + 9] << 8))
            self.assertNotEqual(positions[1], positions[2])

    @unittest.skipUnless(BINARY.is_file(), 'requires the active host')
    def test_map_transfer_at_script_end(self):
        path = ROOT / 'local/captures' / f'{TARGET}-map-{uuid.uuid4().hex[:12]}'
        script = 'turbo on\n' + self.emit('--map', '6', '--x', '0x128', '--y', '0x1e8')
        script += 'dump arrival\nquit\n'
        proc, session = run_session(path, script, capture_pixels=False)
        self.assertEqual(proc.returncode, 0, proc.stderr[-1000:])
        outputs(session, script.encode())
        check_timing(session, {'arrival': 2066})
        wram = (session / 'arrival.wram.bin').read_bytes()
        self.assertEqual(wram[0x100], 0x0E)
        self.assertEqual(wram[0x1F11:0x1F13], bytes([6, 6]))
        self.assertEqual(wram[0x1F17:0x1F1F], bytes.fromhex('2801e801') * 2)
        self.assertEqual(wram[0x1F1F:0x1F27], bytes.fromhex('12001e00') * 2)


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
