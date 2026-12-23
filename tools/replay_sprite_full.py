#!/usr/bin/env python3
"""Replay the assisted sprite-full fixtures against one installed build and official donors."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path

import m1
import native_runtime
import qualify_sprite_full_gap as full
from sprite_replay import capture, check_capture, dump_tags, fixture, native_host, reference_host
from sprite_gap_checks import ROOT, module_views, read, require, room_samples, sha, wram

TARGET = full.TARGET


def routes():
    for group in (full.ROOMS, full.STALLED_ROOMS, full.OPEN_ROOMS, full.PHASE_ROOMS):
        for room, (reference, native, *spec) in group.items():
            if group is full.PHASE_ROOMS:
                first, count, prefix = spec
                tags = tuple(f'{prefix}{frame}' for frame in range(first, first + count))
                suffix = 'one'
            else:
                tags = ('r1', 'r2', 'r3', 'r4') if room == '155' else ('r1', 'r2')
                suffix = 'shared'
            script = 'sprite12-room155-shared' if room == '155' else f'room{room}-{suffix}'
            donor = 'mazo' if room in ('151', '190') else 'cheap-demo'
            path = ROOT / 'recomp/inputs' / (script + '.script')
            dumps = dump_tags(path.read_bytes())
            require(dumps == ['map', 'castle_idle', *tags], f'{path.name} sample list differs')
            yield reference, native, donor, path, room, tags


def hosts():
    host = native_host(TARGET)
    require(len(host['packs']) == 37, 'expected the 37-pack sprite-full build')
    return {TARGET: host, **{donor: reference_host(donor) for donor in ('cheap-demo', 'mazo')}}


def fixtures(identities):
    for reference, native, donor, path, _, _ in routes():
        script = path.read_bytes()
        for name, host, data in ((native, TARGET, b'turbo on\n' + script), (reference, donor, script)):
            yield name, data, fixture(host, identities[host], path, data)


def replay(root, jobs):
    identities = hosts()
    m1.verify_upstreams()
    root.mkdir(parents=True, exist_ok=False)
    (root / 'hosts.json').write_text(json.dumps(identities, indent=2) + '\n')

    def run(case):
        name, script, receipt = case
        capture(root / name, script, receipt, reference=receipt['host'] != TARGET)

    with ThreadPoolExecutor(jobs) as pool:
        list(pool.map(run, fixtures(identities)))


def check_room(directory, room, tags, *, require_live=False):
    for tag in tags:
        data = wram(directory, tag)
        require(int.from_bytes(data[0x10B:0x10D], 'little') == int(room, 16),
                f'{directory.name} {tag} did not enter room {room}')
        if require_live and tag == 'r2':
            require(data[0x100] == 0x14, f'{directory.name} r2 did not reach gameplay')


def qualify(root):
    root = root.resolve()
    identities = hosts()
    require(read(root / 'hosts.json') == identities, 'replay hosts or packs differ')
    receipts = {name: check_capture(root / name, script, receipt)
                for name, script, receipt in fixtures(identities)}
    banks = {'bank=' + pack['address'][:2] for pack in native_runtime.product_packs(TARGET)}
    for reference, native, _, _, room, tags in routes():
        require(module_views(root / native).keys() == banks, f'{native} module banks differ')
        check_room(root / reference, room, tags, require_live=True)
        check_room(root / native, room, tags, require_live=room not in full.STALLED_ROOMS)
    report = full.measure(root.joinpath, __doc__)
    del report['room_lists']
    for room, (_, _, tags) in full.ROOMS.items():
        samples = report['rooms'][room]['samples']
        for tag in tags:
            sample = samples[tag]
            require(sample['native'] and sample['native_mode'] in (0x13, 0x14)
                    and sample['donor_mode'] in (0x13, 0x14), f'{room} {tag} missing live actors')
    report['later_samples'] = {
        room: room_samples(root / donor, root / native, ('r2',), include_modes=True)['r2']
        for room, (donor, native, tags) in full.ROOMS.items() if 'r2' not in tags}
    report['hosts'] = identities
    report['receipt_sha256'] = receipts
    report['limits'] = ['Forced pipe entries. Exact rooms compare actor rows at required samples only.',
                        'Later samples, mode differences, stalls and phase offsets are diagnostic.',
                        'No movement, course pass or active product qualification.']
    return report


def check(root):
    report = qualify(root)
    require(read(root / 'report.json') == report, 'saved report differs')
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path, help='fresh directory under local/ or an existing replay with --check')
    parser.add_argument('--check', action='store_true', help='verify a completed replay without running the hosts')
    parser.add_argument('--jobs', type=int, default=4)
    args = parser.parse_args()
    root = args.directory.resolve()
    if not root.is_relative_to(ROOT / 'local') or args.jobs < 1:
        parser.error('choose a directory under local/ and a positive job count')
    output = root / 'report.json'
    if args.check:
        report = check(root)
    else:
        replay(root, args.jobs)
        report = qualify(root)
        with output.open('x') as f:
            json.dump(report, f, indent=2)
            f.write('\n')
    print(output, sha(output.read_bytes()))
    print('exact entry rooms', report['exact_rooms'])


if __name__ == '__main__':
    main()
