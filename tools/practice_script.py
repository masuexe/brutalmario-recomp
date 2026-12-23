"""Startup and assisted transfer scripts shared by the practice launchers."""
import argparse
from pathlib import Path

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
BOOT_TO_FILE_SELECT = '''until 0100 == 07 4000
wait 10
press start 2
until 0100 == 08 900
wait 180
'''

SKIP_INTRO_SCRIPT = '''until16 010b == 01c5 900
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
'''

FAST_STARTUP = (
    'turbo on\n' + BOOT_TO_FILE_SELECT + 'press start 2\n'
    + SKIP_INTRO_SCRIPT + 'until 0100 == 0e 2400\n'
)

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


def map_teleport(map_id, x, y, *, fast=False):
    if not 0 <= map_id <= 0xFF:
        raise ValueError('map id must be 0x00 to 0xFF')
    validate_map(x, y)
    coordinates = (x.to_bytes(2, 'little') + y.to_bytes(2, 'little')) * 2
    tiles = ((x >> 4).to_bytes(2, 'little') + (y >> 4).to_bytes(2, 'little')) * 2
    return (
        '\n# Practice map transfer: map %d, X=%d, Y=%d.\n' % (map_id, x, y) +
        'poke 1f11 %s\n' % (bytes([map_id, map_id]).hex()) +
        'poke 1f17 %s\n' % coordinates.hex() +
        'poke 1f1f %s\n' % tiles.hex() +
        'poke 0100 0b\n' + ('until 0100 == 0e 1600\n' if fast else 'wait 240\n'))


def room_teleport(room, *, fast=False, complete_all=False):
    # Enter the map 6 lower-left node, then apply the room transition.
    # $19B8 holds the room low byte. $19D8 holds 4 plus the room high byte.
    validate_room(room)
    transfer = map_teleport(6, 0x128, 0x1E8, fast=fast)
    transfer += 'poke d7e2 6a\npress y 2\n'
    transfer += 'until 0100 == 14 1200\n' if fast else 'wait 240\npoke 94 80004001\n'
    # Completion flags on the overworld can block the Y press at this node.
    # Apply them in the staging level before loading the requested room.
    if complete_all:
        transfer += COMPLETION
    transfer += (
        f'poke 19b8 {room & 0xFF:02x}\n'
        f'poke 19d8 {4 + (room >> 8):02x}\n'
        'poke 88 0000\n'
        'poke 71 06\n'
    )
    # The room number changes while the guest is still loading the level.
    if fast:
        return transfer + f'until16 10b == {room:x} 1600\nuntil 0100 == 14 600\n'
    return transfer + 'wait 180\n'


def build_script(*, map_pos=None, room=None, air_swim=False, invincible=False,
                 complete_all=False, lives=None, stars=None, fast=False, existing_save=False):
    if fast and room is not None:
        startup = FAST_STARTUP_SAVED if existing_save else FAST_STARTUP
    else:
        startup = STARTUP
    lines = [startup]
    if lives is not None:
        lines.append('\n# Practice only: set the life counter.\npoke 0dbe %02x\n' % (lives & 0xFF))
    if complete_all and room is None:
        lines.append(COMPLETION)
        lines.append('# Reload through the normal fade so the flags apply.\n')
        lines.append(map_teleport(6, 0x128, 0x1E8))
    if map_pos is not None:
        lines.append(map_teleport(*map_pos))
    if room is not None:
        lines.append(room_teleport(room, fast=fast, complete_all=complete_all))
    if stars is not None:
        # One-shot write. A force write would pin the counter and the stock
        # 100-star test could never fire.
        lines.append('\n# Practice only: seed the bonus star counter once.\n'
                     'poke 0f48 %02x\n' % (stars & 0xFF))
    if air_swim:
        lines.append('\n# Practice only: treat every level as water.\nforcepoke 85 01\n')
    if invincible:
        lines.append('\n# Practice only: hold the star invincibility timer.\nforcepoke 1490 40\n')
    lines.append('turbo off\n')
    return ''.join(lines)


def add_practice_arguments(parser):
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
    entry = parser.add_mutually_exclusive_group()
    entry.add_argument('--fast', action='store_true', help='poll game state during room entry')
    entry.add_argument('--legacy-entry', action='store_true', help='use fixed waits during room entry')
    parser.add_argument('--existing-save', action='store_true',
                        help='assume an overworld save even when emitting for another session')
    parser.add_argument('--emit', type=Path, help='write the host script and exit')


def session_script(args, play_dir, *, historical_windows=False):
    map_pos = None
    if any(value is not None for value in (args.map, args.x, args.y)):
        if None in (args.map, args.x, args.y):
            raise SystemExit('--map needs --x and --y')
        map_pos = (args.map, args.x, args.y)

    fast = args.fast or (not historical_windows and not args.legacy_entry)
    saved = args.existing_save
    if not historical_windows:
        saved = not args.complete_all and (saved or (play_dir / 'saves/save.srm').is_file())
    try:
        return build_script(map_pos=map_pos, room=args.room, air_swim=args.air_swim,
                            invincible=args.invincible, complete_all=args.complete_all,
                            lives=args.lives, stars=args.stars, fast=fast,
                            existing_save=saved)
    except ValueError as error:
        raise SystemExit(str(error)) from error
