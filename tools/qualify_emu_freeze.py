#!/usr/bin/env python3
"""Check forced pipe entries on the unmodified Demo 1-1 reference ROM.

A stationary counter in mode 0x12 at these samples reproduces the stall
without native patches. It does not establish the cause or normal traversal.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import re

import m1
from qualify_sprite_full_gap import STALLED_ROOMS
from sprite_gap_checks import ROOT, read, require, sha, wram
from sprite_replay import CORE_OPTIONS, capture, check_capture, dump_tags, fixture, reference_host

HOST = 'demo11-base'
DIRECTORY = ROOT / 'local/emu-freeze'
FINE = 'room0BB-fine'
FINE_TAGS = [f'f{n}' for n in range(140, 371, 10)]


def samples(directory, room, tags, *, fine):
    """Use the emulator clock to distinguish samples while the game counter stalls."""
    log = (directory / 'run.log').read_text()
    require(f'core option {CORE_OPTIONS} ' in log, f'{directory.name} missing core option')
    events = re.findall(r'^script f=(\d+) (?:dump (\S+) .*|quit)$', log, re.M)
    require([tag for _, tag in events] == [*tags, ''], f'{directory.name} dump or quit log differs')
    require({p.name for p in directory.glob('*.wram.bin')} == {t + '.wram.bin' for t in tags},
            f'{directory.name} unexpected WRAM samples')
    frames = [int(frame) for frame, _ in events[:-1]]
    # Five pipe pokes take ten frames after castle_idle. The fine script
    # waits 20 frames before its first dump, the shared scripts wait 160.
    offsets = list(range(30, 261, 10)) if fine else [170, 270]
    require(frames[0] < frames[1] and frames[2:] == [frames[1] + n for n in offsets]
            and int(events[-1][0]) == frames[-1], f'{directory.name} wrong emulator frame spacing')
    # f140 and f150 still show the previous room during the fine probe.
    start = tags.index('f160' if fine else 'r1')
    counters = []
    for tag in tags[start:]:
        body = wram(directory, tag)
        require(int.from_bytes(body[0x10B:0x10D], 'little') == int(room, 16),
                f'{directory.name} {tag} wrong room')
        require(body[0x100] == 0x12, f'{directory.name} {tag} expected mode 0x12')
        counters.append(int.from_bytes(body[0x13:0x15], 'little'))
    require(len(counters) >= 2 and len(set(counters)) == 1, f'{directory.name} counter changed')
    return dict(mode=0x12, counter=counters[0], tags=tags[start:], frames=frames[start:])


def measure(root, room, identity, *, fine=False, create=False):
    route = FINE if fine else f'room{room}-shared'
    path = ROOT / 'recomp/inputs' / (route + '.script')
    script = path.read_bytes()
    tags = ['map', 'castle_idle', *(FINE_TAGS if fine else ['r1', 'r2'])]
    require(dump_tags(script) == tags, f'{route} script checkpoints differ')
    directory = root / route
    receipt = fixture(HOST, identity, path, script)
    if create:
        capture(directory, script, receipt, reference=True)
    digest = check_capture(directory, script, receipt)
    result = samples(directory, room, tags, fine=fine)
    return dict(result, script_sha256=receipt['script_sha256'], receipt_sha256=digest)


def qualify(root, *, create=False):
    identity = reference_host(HOST)
    if create:
        m1.verify_upstreams()
        root.mkdir(parents=True, exist_ok=False)

    def run(room):
        return measure(root, room, identity, create=create)

    with ThreadPoolExecutor(4) as pool:
        rooms = dict(zip(STALLED_ROOMS, pool.map(run, STALLED_ROOMS)))
    fine = measure(root, '0BB', identity, fine=True, create=create)
    require(fine['counter'] == rooms['0BB']['counter'], '0BB counters differ across scripts')
    return dict(scope=__doc__.strip(), target=HOST, host=identity, rooms=rooms, fine_0BB=fine)


def check(root, output=None):
    report = qualify(root)
    require(read(output or root / 'report.json') == report, 'saved report differs')
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--directory', type=Path, default=DIRECTORY)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--check', action='store_true', help='verify captures without running the emulator')
    args = parser.parse_args()
    root = args.directory.resolve()
    if not root.is_relative_to(ROOT / 'local'):
        parser.error('choose a capture directory under local/')
    output = args.output or root / 'report.json'
    if args.check or root.exists() or output.exists():
        report = check(root, output)
    else:
        report = qualify(root, create=True)
        output.parent.mkdir(parents=True, exist_ok=True)
        with output.open('x') as f:
            json.dump(report, f, indent=2)
            f.write('\n')
    print(output, sha(output.read_bytes()))
    for room, entry in report['rooms'].items():
        print(room, 'mode', hex(entry['mode']), 'counter', entry['counter'], 'frames', entry['frames'])
    print('0BB fine samples', len(report['fine_0BB']['frames']))


if __name__ == '__main__':
    main()
