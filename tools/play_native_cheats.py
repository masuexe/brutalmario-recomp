#!/usr/bin/env python3
"""Launch the native product target with runtime practice cheats.

This tool builds a host script that writes the cheat fields, then starts the
game with a normal window. Use it to reach any room, any map position, or to
hold invincibility and air swim. It checks the ROM and binary identities first.
"""
import argparse
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))

from launch_native import environment
from live_input import append as append_live_input
from native_session import backup_save, check_build, prepare_session
from restoration_targets import add_product_target
from practice_script import (add_practice_arguments, build_script, coordinate,
                             room_teleport, session_script, validate_map, validate_room)


def run_menu(args):
    """Fill the destination and toggle arguments from the terminal."""
    print('Native practice cheats for', args.target)
    print('  1. Map position (map, X, Y)')
    print('  2. Room id (0x000 to 0x1FF)')
    print('  3. Stay where the game starts')
    choice = input('Choose 1, 2 or 3: ').strip()
    if choice == '1':
        args.map = coordinate(input('Map id (e.g. 6): ').strip())
        args.x = coordinate(input('X (0 to 0x1FF): ').strip())
        args.y = coordinate(input('Y (0 to 0x1FF): ').strip())
    elif choice == '2':
        args.room = coordinate(input('Room id (e.g. 0x151): ').strip())
    answer = input('Toggles: i = invincible, s = air swim, c = complete all '
                   '(letters, then Enter): ').strip().lower()
    if 'i' in answer:
        args.invincible = True
    if 's' in answer:
        args.air_swim = True
    if 'c' in answer:
        args.complete_all = True


CONSOLE_HELP = '''Commands:
  invincible        toggle star invincibility
  swim              toggle air swim (every level is water)
  lives N           set the life counter
  stars N           seed the bonus star counter once (use 99, not 100)
  music SLOT        request a music slot, for example music A5 (music off clears)
  teleport ROOM     enter a room, for example teleport 0x151
  help              show this help
  quit              stop the game and exit
The game reads the cheat files every frame, so changes apply while it runs.
'''


def console_command(state, parts, write_force, queue):
    """Apply one console command. Return a status line. Never raise on bad input."""
    if not parts:
        return ''
    name = parts[0].lower()
    if name == 'help':
        return CONSOLE_HELP.strip()
    if name == 'invincible':
        state['invincible'] = not state['invincible']
        write_force()
        return 'invincible ' + ('on' if state['invincible'] else 'off')
    if name == 'swim':
        state['swim'] = not state['swim']
        write_force()
        return 'swim ' + ('on' if state['swim'] else 'off')
    if name == 'lives':
        if len(parts) != 2:
            return 'usage: lives N (for example lives 9)'
        try:
            value = int(parts[1], 0)
        except ValueError:
            return 'lives needs a number, for example lives 9'
        state['lives'] = value & 0xFF
        write_force()
        return 'lives ' + str(state['lives'])
    if name == 'stars':
        if len(parts) != 2:
            return 'usage: stars N (for example stars 99)'
        try:
            value = int(parts[1], 0)
        except ValueError:
            return 'stars needs a number, for example stars 99'
        queue(['poke 0f48 %02x' % (value & 0xFF)])
        return f'stars {value & 0xFF} queued for one write'
    if name == 'music':
        if len(parts) != 2:
            return 'usage: music SLOT (for example music A5) or music off'
        if parts[1].lower() in ('off', 'none', '0'):
            state['music'] = None
            write_force()
            return 'music off'
        try:
            slot = int(parts[1], 16)
        except ValueError:
            return 'music needs a hex slot, for example music A5'
        state['music'] = slot & 0xFF
        write_force()
        return 'music %02X' % state['music']
    if name == 'teleport':
        if len(parts) != 2:
            return 'usage: teleport ROOM (for example teleport 0x151)'
        try:
            room = validate_room(int(parts[1], 0))
        except ValueError:
            return 'teleport needs a room id from 0x000 to 0x1FF'
        queue(room_teleport(room).strip().splitlines())
        return 'teleport queued for room 0x%03X' % room
    return 'unknown command; type help'


def console_loop(command, env, play_dir):
    force_path = play_dir / 'cheats.force'
    live_path = play_dir / 'cheats.script'
    force_path.write_text('')
    live_path.write_text('')
    console_env = dict(env)
    console_env['SNESRECOMP_FORCE_FILE'] = str(force_path)
    console_env['SNESRECOMP_CHEAT_SCRIPT'] = str(live_path)
    process = subprocess.Popen(command, env=console_env, cwd=str(play_dir))
    state = {'invincible': False, 'swim': False, 'lives': None, 'music': None}

    def write_force():
        lines = []
        if state['invincible']:
            lines.append('1490 40')
        if state['swim']:
            lines.append('85 01')
        if state['lives'] is not None:
            lines.append('0dbe %02x' % state['lives'])
        if state['music'] is not None:
            lines.append('0dda %02x' % state['music'])
            lines.append('1dfb %02x' % state['music'])
        text = chr(10).join(lines) + (chr(10) if lines else '')
        temp = force_path.with_name('cheats.force.tmp')
        temp.write_text(text)
        temp.replace(force_path)

    def queue(lines):
        append_live_input(play_dir, lines)

    write_force()
    print(CONSOLE_HELP)
    try:
        for raw in sys.stdin:
            if process.poll() is not None:
                break
            parts = raw.strip().split()
            if parts and parts[0].lower() in ('q', 'quit', 'exit'):
                break
            message = console_command(state, parts, write_force, queue)
            if message:
                print(message)
    finally:
        stopped_by_console = process.poll() is None
        if stopped_by_console:
            process.terminate()
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
        force_path.unlink(missing_ok=True)
        live_path.unlink(missing_ok=True)
    return 0 if stopped_by_console else process.returncode


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    add_product_target(parser)
    parser.add_argument('--lang', choices=['en', 'ja', 'auto'],
                        help='override runtime language via BM_LANG (en, ja, or auto)')
    add_practice_arguments(parser)
    parser.add_argument('--menu', action='store_true',
                        help='ask for the destination and the toggles interactively')
    parser.add_argument('--console', action='store_true',
                        help='live cheat console: invincible, swim, lives, stars, music, teleport')
    parser.add_argument('--play-dir', type=Path,
                        help='session directory for saves; default local/play/<target>')
    args = parser.parse_args()

    if args.menu:
        run_menu(args)

    play_dir = (args.play_dir or ROOT / 'local/play' / args.target).resolve()
    script_text = session_script(args, play_dir)
    if args.emit:
        args.emit.write_text(script_text)
        print('wrote', args.emit)
        return

    binary, rom = check_build(args.target)
    env = environment(args.target, interactive=True)
    config = prepare_session(binary, play_dir)
    script_path = play_dir / 'cheat.script'
    script_path.write_text(script_text)
    if args.lang is not None:
        env['BM_LANG'] = args.lang
    command = [str(binary), '--no-launcher',
               '--config', str(config),
               '--rom', str(rom), '--script', str(script_path)]
    print('launch:', ' '.join(command))
    print('packs:', sum(1 for key in env if key.startswith('BM_')))
    print('session directory:', play_dir)
    if args.room is not None:
        print('room 0x%03X requested. The screen changes after the fade.' % args.room)
    if args.complete_all:
        backup_save(play_dir)
    if args.console:
        return console_loop(command, env, play_dir)
    return subprocess.call(command, env=env, cwd=str(play_dir))


if __name__ == '__main__':
    sys.exit(main())
