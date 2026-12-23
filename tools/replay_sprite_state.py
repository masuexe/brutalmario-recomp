#!/usr/bin/env python3
"""Compare forced WRAM writes to slots 0 and 9 on the historical sprite-full build."""
from pathlib import Path

import native_runtime
from replay_sprite_full import TARGET, check_room
from sprite_gap_checks import ROOT, actors, module_views, read, require, wram
from sprite_replay import (capture_cases, check_capture, check_timing, fixture, native_host,
                           run_replay)

ROOMS = {'151': 0x9C, '190': 0x9B}
WRITES = {'slot0': 0x1504, 'slot9': 0x150D}
# A poke advances this host by two frames. The control waits for the same interval.
FRAMES = {'map': 2108, 'castle_idle': 3613,
          **{f'h{i}': 3503 + i + (2 if i > 226 else 0) for i in range(160, 241)},
          'r1': 3785, 'r2': 3885}


def cases(host):
    for room in ROOMS:
        base = (ROOT / 'recomp/inputs' / f'room{room}-one.script').read_bytes()
        before, after = base.split(b'dump h226\n')
        require(after.rstrip().endswith(b'dump h240\nquit'), 'unexpected end of one-frame fixture')
        tail = after.replace(b'dump h240\nquit', b'dump h240\nwait 40\ndump r1\nwait 100\ndump r2\nquit')
        commands = {'wait': 'wait 2', **{key: f'poke {addr:04x} 02' for key, addr in WRITES.items()}}
        for label, command in commands.items():
            name = f'{room}-{label}'
            script = b'turbo on\n' + before + b'dump h226\n' + command.encode() + b'\n' + tail
            yield name, script, fixture(TARGET, host, Path(name + '.script'), script)


def compare(root, room, custom):
    control = root / f'{room}-wait'
    after = 0
    for tag, frame in FRAMES.items():
        baseline = wram(control, tag)
        changed = frame > FRAMES['h226']
        if changed:
            active = [(row['slot'], row['custom']) for row in actors(baseline)]
            require(active == [(9, custom)] and baseline[0x14C8 + 9] == 8,
                    f'{room} {tag} unexpected control actors')
            require(baseline[0x1504] == baseline[0x150D] == 0, f'{room} {tag} unexpected control state')
            if tag in ('r1', 'r2'):
                require(baseline[0x100] == 0x14, f'{room} {tag} control outside gameplay')
                require((baseline[0xC2], baseline[0xCB]) == (0, int(room == '190')),
                        f'{room} {tag} unexpected control phase')
            after += 1
        for label, address in WRITES.items():
            expected = bytearray(baseline)
            if changed:
                expected[address] = 2
            require(wram(root / f'{room}-{label}', tag) == expected,
                    f'{room} {label} {tag} WRAM differs from the controlled write')
    return {'custom': f'{custom:02X}', 'samples_per_run': len(FRAMES), 'post_write_per_run': after}


def replay(root, *, create=False):
    root = root.resolve()
    host = native_host(TARGET)
    runs = list(cases(host))
    if create:
        capture_cases(root, runs, set())
    banks = {'bank=' + pack['address'][:2] for pack in native_runtime.product_packs(TARGET)}
    receipts = {}
    for name, script, expected in runs:
        directory = root / name
        receipts[name] = check_capture(directory, script, expected)
        check_timing(directory, FRAMES)
        check_room(directory, name.split('-')[0], list(FRAMES)[2:], require_live=True)
        require(module_views(directory).keys() == banks, f'{name} module banks differ')
    return {'scope': __doc__, 'target': TARGET, 'host': host, 'receipt_sha256': receipts,
            'rooms': {room: compare(root, room, custom) for room, custom in ROOMS.items()}}


def check(root):
    result = replay(root)
    require(read(root / 'report.json') == result, 'saved sprite state report differs')
    return result


if __name__ == '__main__':
    run_replay(__doc__, replay, check)
