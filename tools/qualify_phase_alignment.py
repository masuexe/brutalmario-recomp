#!/usr/bin/env python3
"""Measure the load-phase offset between the donor and a native target.

A room can reach the same state at a different frame on each host. This tool
reads a two-frame capture series from both hosts, finds the frame offset that
makes the row series agree best, and reports the residual difference in the
steady state. It does not claim movement or a course pass.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import re
from pathlib import Path

import m1
from capture_fixtures import capture_dir
from sprite_gap_checks import ROOT, best_alignment, raw_rows, read, require, sha, wram
from sprite_replay import capture, check_capture, dump_tags, fixture, native_host, reference_host

TARGET = 'demo11-native-sprite-all'
DONOR = 'cheap-demo'
REPLAY = ROOT / 'local/sprite-phase-replay'
CAPTURES = {
    '156': ('sprite156-two-donor-v1', 'sprite156-two-native-v1'),
    '157': ('sprite-two-157-donor-v1', 'sprite-two-157-native-v1'),
    '159': ('sprite-two-159-donor-v1', 'sprite-two-159-native-v1'),
    '15B': ('sprite-two-15B-donor-v1', 'sprite-two-15B-native-v1'),
}
FIRST = 200
STEP = 2
COUNT = 60
MAX_OFFSET = 60
STEADY_FIRST = 280
FRAMES = range(FIRST, FIRST + COUNT * STEP, STEP)


def series(directory, *, room=None):
    """Allow sparse inspection, but require the full series for room qualification."""
    result = {}
    for frame in FRAMES:
        body = wram(directory, f'g{frame}', optional=True)
        if room is not None:
            require(body is not None, f'room {room} missing g{frame} in {directory}')
            require(int.from_bytes(body[0x10B:0x10D], 'little') == int(room, 16),
                    f'expected room {room} at g{frame} in {directory}')
        if body is not None:
            result[frame] = (body[0x100], raw_rows(body))
    return result


def measure(room, locate=capture_dir):
    donor_dir, native_dir = CAPTURES[room]
    donor = series(locate(donor_dir), room=room)
    native = series(locate(native_dir), room=room)
    offset, equal, checked = best_alignment(
        donor, native, range(-MAX_OFFSET, MAX_OFFSET + 1), prefer_nearest=True)
    steady = [frame for frame in FRAMES if frame >= STEADY_FIRST]
    require(steady and all(frame + offset in native for frame in steady),
            f'room {room} incomplete steady window at offset {offset}')
    mismatched = [frame for frame in steady if donor[frame] != native[frame + offset]]
    return {'offset': offset, 'equal': equal, 'checked': checked,
            'steady_frames': len(steady),
            'steady_mismatches': len(mismatched),
            'phase_exact': not mismatched,
            'mismatch_frames': mismatched}


def measure_all(locate=capture_dir):
    return {room: measure(room, locate) for room in sorted(CAPTURES)}


def check_timing(directory, tags):
    log = (directory / 'run.log').read_text()
    events = re.findall(r'^script f=(\d+) (?:dump (g\d+) (?:ok|fb=\d+x\d+ .*)|quit)$', log, re.M)
    require([tag for _, tag in events] == [*tags, ''], f'{directory.name} phase dump log differs')
    frames = [int(frame) for frame, _ in events]
    require(frames[:-1] == [frames[0] + i * STEP for i in range(COUNT)]
            and frames[-1] == frames[-2], f'{directory.name} phase dump timing differs')


def replay(root, *, create=False):
    hosts = {DONOR: reference_host(DONOR), TARGET: native_host(TARGET)}
    if create:
        m1.verify_upstreams()
        root.mkdir(parents=True, exist_ok=False)

    def run(pair):
        donor, native = pair
        path = ROOT / 'recomp/inputs' / (donor.removesuffix('-donor-v1') + '.script')
        script = path.read_bytes()
        tags = [f'g{frame}' for frame in FRAMES]
        require(dump_tags(script) == ['map', 'castle_idle', *tags], f'{path.name} checkpoints differ')
        receipts = {}
        for name, host, data in ((donor, DONOR, script), (native, TARGET, b'turbo on\n' + script)):
            directory = root / name
            expected = fixture(host, hosts[host], path, data)
            if create:
                capture(directory, data, expected, reference=host == DONOR)
            receipts[name] = check_capture(directory, data, expected)
            check_timing(directory, tags)
        return receipts

    with ThreadPoolExecutor(4) as pool:
        receipts = {k: v for pair in pool.map(run, CAPTURES.values()) for k, v in pair.items()}
    return dict(hosts=hosts, receipt_sha256=receipts, rooms=measure_all(root.joinpath))


def check(root):
    result = replay(root)
    require(read(root / 'report.json') == result, 'saved phase report differs')
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--replay', type=Path, help='capture all four rooms in a fresh directory under local/')
    mode.add_argument('--check', type=Path, help='verify an existing replay without running the hosts')
    parser.add_argument('--rooms', nargs='+', choices=sorted(CAPTURES))
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    if args.replay or args.check:
        if args.rooms or args.output:
            parser.error('--rooms and --output select historical reports only')
        root = (args.replay or args.check).resolve()
        if not root.is_relative_to(ROOT / 'local'):
            parser.error('choose a directory under local/')
        output = root / 'report.json'
        report = check(root) if args.check else replay(root, create=True)
    else:
        rooms = args.rooms or sorted(CAPTURES)
        report = {'scope': __doc__.strip(), 'first_frame': FIRST, 'step': STEP,
                  'count': COUNT, 'steady_first': STEADY_FIRST,
                  'rooms': {room: measure(room) for room in rooms}}
        suffix = '' if rooms == sorted(CAPTURES) else '-' + '-'.join(rooms)
        output = args.output or ROOT / 'local/reports' / f'native-sprite-phase{suffix}.json'
    if not args.check:
        output.parent.mkdir(parents=True, exist_ok=True)
        with output.open('x' if args.replay else 'w') as f:
            json.dump(report, f, indent=2)
            f.write('\n')
    print(output, sha(output.read_bytes()))
    for room, entry in report['rooms'].items():
        print(room, 'offset', entry['offset'], 'steady', entry['steady_frames'],
              'mismatch', entry['steady_mismatches'])


if __name__ == '__main__':
    main()
