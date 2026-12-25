#!/usr/bin/env python3
"""Survey Demo 1-1 course loading with a bounded map-node level override.

The survey enters each requested translevel from the Star World lower-left map 6
node. The node's overworld tile level byte is overwritten with the target
translevel, so no donor map route is claimed. Each capture starts from a fresh
save. The report records the load result and the room mapping.

Actions:
  prepare  Write the probe scripts for a translevel range.
  run      Run the selected host for each prepared script.
  report   Summarize the captures into a JSON report and a text table.
"""
import argparse
from pathlib import Path

from practice_script import FAST_STARTUP
from prepare_rom import write_new_or_verify
from restoration_targets import ACTIVE_PRODUCT
from recipe_checks import write_report
from survey_capture import capture_dir, run_survey, verify_capture

ROOT = Path(__file__).resolve().parents[1]
TARGET = 'demo11-fix-batch-p'
MAP = 6
NODE_X = 0x128
NODE_Y = 0x1E8
PROBE_DIR = ROOT / 'local/probes/demo11-course-survey'
CAPTURE_PREFIX = 'd11-survey-'
REPORT = ROOT / 'local/reports/demo11-course-survey.json'


def node_tile_address(x, y):
    return 0xD400 + (y >> 4) * 16 + ((x >> 4) & 15) + (x >> 8) * 0x200


def uses_four_room_intro(target):
    if target == ACTIVE_PRODUCT:
        return True
    prefix = 'demo11-native-product-r'
    if target.startswith(prefix) and target[len(prefix):].isdigit():
        return int(target[len(prefix):]) >= 46
    return False


def probe_dir(target):
    return PROBE_DIR / target if uses_four_room_intro(target) else PROBE_DIR


def startup(target=TARGET):
    if uses_four_room_intro(target):
        # M1 adds turbo itself. Let the map settle after the four intro rooms.
        return FAST_STARTUP.removeprefix('turbo on\n') + 'wait 60\n'
    return (ROOT / 'recomp/inputs/m1-route.script').read_text().split('dump map')[0]


def script_for(translevel, target=TARGET):
    coordinates = (NODE_X.to_bytes(2, 'little') + NODE_Y.to_bytes(2, 'little')) * 2
    tiles = ((NODE_X >> 4).to_bytes(2, 'little') + (NODE_Y >> 4).to_bytes(2, 'little')) * 2
    address = node_tile_address(NODE_X, NODE_Y)
    return (startup(target) +
            '# Survey: override the map 6 lower-left node level and enter it.\n'
            f'poke 1f11 {MAP:02x}{MAP:02x}\n'
            f'poke 1f17 {coordinates.hex()}\n'
            f'poke 1f1f {tiles.hex()}\n'
            'poke 0100 0b\nwait 240\n'
            f'poke {address:x} {translevel & 0xff:02x}\n'
            'press y 2\n'
            'wait 240\ndump entry240\n'
            'wait 360\ndump entry600\n'
            'quit\n')


def prepare(first, last, target=TARGET):
    directory = probe_dir(target)
    total = 0
    for translevel in range(first, last + 1):
        path = directory / f'course-{translevel:03X}.script'
        content = script_for(translevel, target)
        write_new_or_verify(path, content.encode())
        total += 1
    print(f'Prepared {total} scripts in {directory.relative_to(ROOT)}')


def capture_name(prefix, translevel):
    return f'{prefix}{translevel:03X}'


def run(first, last, target=TARGET, prefix=CAPTURE_PREFIX, host='reference'):
    cases = ((level, probe_dir(target) / f'course-{level:03X}.script', capture_name(prefix, level))
             for level in range(first, last + 1))
    return int(bool(run_survey(host, target, cases)))


def sample(directory, tag):
    path = directory / f'{tag}.wram.bin'
    if not path.exists():
        return None
    body = path.read_bytes()
    if len(body) != 0x20000:
        return None
    return {'mode': f'{body[0x100]:02X}',
            'room': f'{int.from_bytes(body[0x10b:0x10d], "little"):03X}',
            'translevel': f'{body[0x13bf]:02X}',
            'player_x': int.from_bytes(body[0x94:0x96], 'little'),
            'player_y': int.from_bytes(body[0x96:0x98], 'little'),
            'lives_minus_one': body[0x0dbe]}


def report(first, last, target=TARGET, prefix=CAPTURE_PREFIX, report_path=REPORT, host='reference'):
    entries = []
    for translevel in range(first, last + 1):
        directory = capture_dir(capture_name(prefix, translevel))
        entry = {'translevel': f'{translevel:03X}',
                 'capture': str(directory.relative_to(ROOT))}
        if not directory.exists():
            entry['result'] = 'missing'
        else:
            script = probe_dir(target) / f'course-{translevel:03X}.script'
            receipt = verify_capture(directory, host, target, script)
            entry['rom_sha256'] = receipt['rom_sha256']
            early = sample(directory, 'entry240')
            late = sample(directory, 'entry600')
            entry['samples'] = {'entry240': early, 'entry600': late}
            if late is None:
                entry['result'] = 'no-sample'
            elif late['mode'] in ('12', '14') and int(late['translevel'], 16) != translevel:
                entry['result'] = 'wrong-translevel'
            elif late['mode'] == '14':
                entry['result'] = 'playable'
            elif late['mode'] == '12':
                entry['result'] = 'mario-start-stall'
            else:
                entry['result'] = f"mode-{late['mode']}"
        entries.append(entry)
        late = entry.get('samples', {}).get('entry600') or {}
        print(f"{entry['translevel']} {entry['result']:20s} "
              f"room={late.get('room', '-')} mode={late.get('mode', '-')}")
    write_report(report_path, {'target': target, 'host': host,
                               'first': f'{first:03X}', 'last': f'{last:03X}', 'entries': entries})
    print(f'Report: {report_path}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['prepare', 'run', 'report'])
    parser.add_argument('--first', type=lambda text: int(text, 0), default=0x001)
    parser.add_argument('--last', type=lambda text: int(text, 0), default=0x020)
    parser.add_argument('--host', choices=('reference', 'native'), default='reference')
    parser.add_argument('--target', default=TARGET)
    parser.add_argument('--prefix', default=CAPTURE_PREFIX)
    parser.add_argument('--report', type=Path, default=REPORT)
    args = parser.parse_args()
    if not 0x000 <= args.first <= args.last <= 0x0FF:
        parser.error('the translevel range must stay within 0x000-0x0FF')
    if args.action == 'prepare':
        prepare(args.first, args.last, args.target)
    elif args.action == 'run':
        raise SystemExit(run(args.first, args.last, args.target, args.prefix, args.host))
    else:
        report(args.first, args.last, args.target, args.prefix, args.report, args.host)


if __name__ == '__main__':
    main()
