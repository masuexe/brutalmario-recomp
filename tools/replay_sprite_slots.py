#!/usr/bin/env python3
"""Replay forced pipe entries for the seven standalone sprite gap targets."""
import argparse
import json
from pathlib import Path
import re

import native_runtime
import qualify_sprite10_gap as slot10
import qualify_sprite11_gap as slot11
import qualify_sprite12_gap as slot12
import qualify_sprite25_gap as slot25
import qualify_sprite2a_gap as slot2a
import qualify_sprite33_gap as slot33
import qualify_sprite94_gap as slot94
from sprite_gap_checks import ROOT, module_views, read, require, sha, wram
from sprite_replay import (capture_cases, check_capture, commands, dump_tags, fixture, native_host,
                           reference_host)

REPLAY = ROOT / 'local/sprite-slot-replay'
# Slot 12 has no historical 15C pair. Its empty lists mean missing evidence.
SLOTS = {
    '10': (slot10, 'cheap-demo', (*slot10.EXACT_ROOMS, *slot10.DEPENDENT_ROOMS)),
    '11': (slot11, 'cheap-demo', ('156', '158')),
    '12': (slot12, 'cheap-demo', ('155', '157', '159', '15B')),
    '25': (slot25, '7hero', ('154', '154-fine')),
    '2a': (slot2a, '7hero', ('0ff',)),
    '33': (slot33, '7hero', ('0fe',)),
    '94': (slot94, '7hero', ('0ef',)),
}
SHORT = {'map': 2108, 'castle_idle': 3613}
LONG = {'title': 600, 'intro': 1686, 'map': 2108, 'donor_map': 2711, 'donor_entry': 2982,
        'donor_idle': 3582, 'castle_entry': 3853, 'castle_idle': 4453}


def checkpoints(slot, room):
    if room == '154-fine':
        # The fine script waits 40 frames after the pipe pokes before f140.
        return {**SHORT, **{f'f{i}': 3663 + i - 140 for i in slot25.FINE_FRAMES}}
    if slot == '12' and room != '159':
        return dict(SHORT, r1=3783, r2=3933, r3=4083, r4=4224)
    if SLOTS[slot][1] == 'cheap-demo':
        return dict(SHORT, r1=3783, r2=3883, r3=3983)
    return dict(LONG, r1=4623, r2=4723, r3=4823)


def script_path(slot, room, side):
    inputs = ROOT / 'recomp/inputs'
    if room == '154-fine':
        return inputs / 'sprite25-154-fine.script'
    if SLOTS[slot][1] == 'cheap-demo':
        suffix = 'native2' if room == '12d' else 'shared'
    else:
        suffix = {'25': 'native', '2a': 'donor'}.get(slot, side)
    return inputs / f'sprite{slot}-room{room}-{suffix}.script'


def fixtures(slot, hosts):
    target, donor, rooms = SLOTS[slot]
    version = 'v2' if slot == '10' else 'v1'
    for room in rooms:
        source = script_path(slot, room, 'donor')
        path = script_path(slot, room, 'native')
        original, native = source.read_bytes(), path.read_bytes()
        require(commands(original) == commands(native), f'{path.name} entry commands differ')
        require(dump_tags(original) == list(checkpoints(slot, room)), f'{source.name} checkpoints differ')
        for side, host, script, data in (('donor', donor, source, original),
                                         ('native', target.TARGET, path, b'turbo on\n' + native)):
            name = f'sprite{slot}-{room}-{side}-{version}'
            yield room, (name, data, fixture(host, hosts[host], script, data))


def check_route(directory, slot, room, *, reference):
    expected = checkpoints(slot, room)
    log = (directory / 'run.log').read_text()
    events = re.findall(r'^script f=(\d+) (?:dump (\w+) (?:ok|fb=\d+x\d+ .*)|quit)$', log, re.M)
    require([(tag, int(frame)) for frame, tag in events] == [*expected.items(), ('', max(expected.values()))],
            f'{directory.name} dump timing or quit differs')
    for tag in expected:
        if not tag.startswith(('r', 'f')):
            continue
        body = wram(directory, tag)
        # The first two 7hero fine samples still show the preceding room.
        previous = reference and tag in ('f140', 'f150')
        wanted = int(room.removesuffix('-fine'), 16)
        modes = (0x12, 0x13, 0x14) if tag.startswith('f') else (0x13, 0x14)
        if previous:
            wanted, modes = 0x108, (0x12,)
        require(int.from_bytes(body[0x10B:0x10D], 'little') == wanted and body[0x100] in modes,
                f'{directory.name} {tag} wrong room or mode')


def hosts_for(slot):
    target, donor, _ = SLOTS[slot]
    return {donor: reference_host(donor), target.TARGET: native_host(target.TARGET)}


def measure(root, slot):
    root = root.resolve()
    target, donor, _ = SLOTS[slot]
    hosts = hosts_for(slot)
    banks = {'bank=' + pack['address'][:2] for pack in native_runtime.product_packs(target.TARGET)}
    receipts = {}
    for room, (name, script, receipt) in fixtures(slot, hosts):
        directory = root / name
        receipts[name] = check_capture(directory, script, receipt)
        reference = receipt['host'] == donor
        check_route(directory, slot, room, reference=reference)
        if not reference:
            require(module_views(directory).keys() == banks, f'{name} module banks differ')

    def locate(name):
        directory = root / name
        require(name in receipts or not directory.exists(), f'unverified capture {name}')
        return directory

    return dict(hosts=hosts, receipt_sha256=receipts, report=target.qualify(locate))


def check(root, slot):
    result = measure(root, slot)
    require(read(root / 'report.json')[slot] == result, f'saved sprite {slot} replay differs')
    return result['report']


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path, help='fresh directory under local/ or a replay with --check')
    parser.add_argument('--check', action='store_true', help='verify a replay without starting the hosts')
    args = parser.parse_args()
    root = args.directory.resolve()
    if not root.is_relative_to(ROOT / 'local'):
        parser.error('choose a directory under local/')
    output = root / 'report.json'
    if args.check:
        for slot in SLOTS:
            check(root, slot)
    else:
        cases = [case for slot in SLOTS for _, case in fixtures(slot, hosts_for(slot))]
        capture_cases(root, cases, {donor for _, donor, _ in SLOTS.values()})
        result = {slot: measure(root, slot) for slot in SLOTS}
        with output.open('x') as f:
            json.dump(result, f, indent=2)
            f.write('\n')
    print(output, sha(output.read_bytes()))


if __name__ == '__main__':
    main()
