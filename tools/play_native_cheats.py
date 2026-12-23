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

# Wait for the title, open the file, skip the 4-scene intro, and reach the map.
STARTUP = '''wait 600
press start 2
wait 180
press start 2
wait 240
press a 2
wait 180
press b 2
wait 180
press a 2
wait 180
press b 2
wait 240
'''

# Fast-entry startup: poll game mode instead of fixed waits, skip the 4-scene intro.
FAST_STARTUP = '''turbo on
until 0100 == 07 4000
wait 10
press start 2
until 0100 == 08 900
wait 180
press start 2
until16 010b == 01c5 900
until 0100 == 14 600
wait 60
press a 2
until16 010b == 014b 900
until 0100 == 14 600
wait 60
press b 2
until16 010b == 014c 900
until 0100 == 14 600
wait 60
press a 2
until16 010b == 014d 900
until 0100 == 14 600
wait 60
press b 2
until 0100 == 0e 2400
'''

# Existing-save startup: a saved file loads straight to the overworld (no intro).
FAST_STARTUP_SAVED = '''turbo on
until 0100 == 07 4000
press start 2
until 0100 == 08 900
press start 2
until 0100 == 0e 3000
'''

# Completion writes, copied from the accepted all-levels cheat.
COMPLETION = '''poke 1ea2 9f9f9f9f9f9f9f9f9f9f9f9f9f9f9f9f9f9f9f9f9f9f9f9f9f9f9f9f9f9f9f9f9f9f9f9f9f9f9f9f9f9f9f9f9f9f9f9f9f9f9f9f9f9f9f9f9f9f9f9f9f9f9f9f9f9f9f9f9f9f9f9f9f9f9f9f9f9f9f9f9f9f9f9f9f9f9f9f9f9f9f9f9f9f9f9f
poke 1f02 ffffffffffffffffffffffffffffff
poke 1f27 01010101
poke 1f2e 60
poke 1f2f ffffffffffffffffffffffff
poke 1182c 000000000000000000000000000000000000000000000000
'''


def coordinate(text):
    try:
        return int(text[1:], 16) if text.startswith('$') else int(text, 0)
    except ValueError:
        raise argparse.ArgumentTypeError('use decimal or 0x-prefixed hex')


def validate_room(room):
    if not 0 <= room <= 0x1FF:
        raise ValueError('room id must be 0x000 to 0x1FF')
    return room


def validate_map(x, y):
    if not (0 <= x <= 0x1FF and 0 <= y <= 0x1FF):
        raise ValueError('map X and Y must be 0 to 0x1FF')
    return x, y


def map_teleport(map_id, x, y):
    coordinates = (x.to_bytes(2, 'little') + y.to_bytes(2, 'little')) * 2
    tiles = ((x >> 4).to_bytes(2, 'little') + (y >> 4).to_bytes(2, 'little')) * 2
    return (
        '\n# Practice map transfer: map %d, X=%d, Y=%d.\n' % (map_id, x, y) +
        'poke 1f11 %s\n' % (bytes([map_id, map_id]).hex()) +
        'poke 1f17 %s\n' % coordinates.hex() +
        'poke 1f1f %s\n' % tiles.hex() +
        'poke 0100 0b\nwait 240\n')


def room_teleport(room):
    # Enter the map 6 lower-left node, then apply the room transition.
    # $19B8 holds the room low byte. $19D8 holds 4 plus the room high byte.
    return (
        '\n# Practice room transfer: room 0x%03X.\n' % room +
        'poke 1f11 0606\n'
        'poke 1f17 2801e8012801e801\n'
        'poke 1f1f 12001e0012001e00\n'
        'poke 0100 0b\nwait 240\n'
        'poke d7e2 6a\npress y 2\nwait 240\n'
        'poke 94 80004001\n'
        'poke 19b8 %02x\n' % (room & 0xFF) +
        'poke 19d8 %02x\n' % (4 + (room >> 8)) +
        'poke 88 0000\n'
        'poke 71 06\nwait 180\n')


def fast_room_teleport(room):
    # Same targets as room_teleport but poll each transition instead of fixed waits.
    return (
        '\n# Fast room transfer: room 0x%03X.\n' % room +
        'poke 1f11 0606\n'
        'poke 1f17 2801e8012801e801\n'
        'poke 1f1f 12001e0012001e00\n'
        'poke 0100 0b\n'
        'until 0100 == 0e 1600\n'
        'poke d7e2 6a\n'
        'press y 2\n'
        'until 0100 == 14 1200\n'
        'poke 19b8 %02x\n' % (room & 0xFF) +
        'poke 19d8 %02x\n' % (4 + (room >> 8)) +
        'poke 88 0000\n'
        'poke 71 06\n'
        'until16 10b == %x 1600\n' % room)


def build_script(*, map_pos=None, room=None, air_swim=False, invincible=False,
                 complete_all=False, lives=None, stars=None, fast=False, existing_save=False):
    if fast and room is not None:
        startup = FAST_STARTUP_SAVED if existing_save else FAST_STARTUP
    else:
        startup = STARTUP
    lines = [startup]
    if lives is not None:
        lines.append('\n# Practice only: set the life counter.\npoke 0dbe %02x\n' % lives)
    if complete_all:
        lines.append(COMPLETION)
        lines.append('# Reload through the normal fade so the flags apply.\n')
        lines.append(map_teleport(6, 0x128, 0x1E8))
    if map_pos is not None:
        lines.append(map_teleport(*map_pos))
    if room is not None:
        lines.append(fast_room_teleport(room) if (fast and room is not None) else room_teleport(room))
    if stars is not None:
        # One-shot write. A force write would pin the counter and the stock
        # 100-star test could never fire.
        lines.append('\n# Practice only: seed the bonus star counter once.\n'
                     'poke 0f48 %02x\n' % (stars & 0xFF))
    if air_swim:
        lines.append('\n# Practice only: treat every level as water.\nforcepoke 85 01\n')
    if invincible:
        lines.append('\n# Practice only: hold the star invincibility timer.\nforcepoke 1490 40\n')
    if not (map_pos or room is not None or air_swim or invincible or complete_all
            or lives is not None or stars is not None):
        lines.append('\n# No cheat selected. The game starts at the title screen.\n')
    lines.append('turbo off\n')
    return ''.join(lines)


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
    parser.add_argument('--map', type=coordinate, metavar='MAP',
                        help='map id for a position teleport, for example 6')
    parser.add_argument('--x', type=coordinate, help='map X for --map')
    parser.add_argument('--y', type=coordinate, help='map Y for --map')
    parser.add_argument('--room', type=coordinate, metavar='ROOM',
                        help='enter any room id from 0x000 to 0x1FF')
    parser.add_argument('--air-swim', action='store_true',
                        help='treat every level as water')
    parser.add_argument('--invincible', action='store_true',
                        help='hold star invincibility')
    parser.add_argument('--complete-all', action='store_true',
                        help='open every saved level slot, event and switch')
    parser.add_argument('--lives', type=coordinate, metavar='N',
                        help='set the life counter')
    parser.add_argument('--stars', type=coordinate, metavar='N',
                        help='seed the bonus star counter once; use 99, not 100')
    parser.add_argument('--menu', action='store_true',
                        help='ask for the destination and the toggles interactively')
    parser.add_argument('--fast', action='store_true',
                        help='poll game mode and skip the intro (room entry is fast by default)')
    parser.add_argument('--legacy-entry', action='store_true',
                        help='use the original fixed-wait room entry')
    parser.add_argument('--console', action='store_true',
                        help='live cheat console: invincible, swim, lives, stars, music, teleport')
    parser.add_argument('--emit', type=Path,
                        help='write the host script to a path and exit')
    parser.add_argument('--play-dir', type=Path,
                        help='session directory for saves; default local/play/<target>')
    args = parser.parse_args()

    if args.menu:
        run_menu(args)

    map_pos = None
    if args.map is not None or args.x is not None or args.y is not None:
        if args.map is None or args.x is None or args.y is None:
            raise SystemExit('--map needs --x and --y')
        x, y = validate_map(args.x, args.y)
        map_pos = (args.map, x, y)
    room = None
    if args.room is not None:
        try:
            room = validate_room(args.room)
        except ValueError as error:
            raise SystemExit(str(error))

    lives = None
    if args.lives is not None:
        lives = args.lives & 0xFF
    stars = None
    if args.stars is not None:
        stars = args.stars & 0xFF
    fast = room is not None and not args.legacy_entry
    if args.fast:
        fast = True
    play_dir = (args.play_dir or ROOT / 'local/play' / args.target).resolve()
    save_exists = (play_dir / 'saves' / 'save.srm').is_file()
    script_text = build_script(map_pos=map_pos, room=room,
                               air_swim=args.air_swim,
                               invincible=args.invincible,
                               complete_all=args.complete_all, lives=lives, stars=stars,
                               fast=fast,
                               existing_save=save_exists and not args.complete_all)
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
    if room is not None:
        print('room 0x%03X requested; the screen changes after the fade.' % room)
    if args.complete_all:
        backup_save(play_dir)
    if args.console:
        return console_loop(command, env, play_dir)
    return subprocess.call(command, env=env, cwd=str(play_dir))


if __name__ == '__main__':
    sys.exit(main())
