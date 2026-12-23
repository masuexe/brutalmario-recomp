#!/usr/bin/env python3
"""Replay forced pipe entries for the five- and eleven-record sprite targets."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path

import m1
import native_runtime
import qualify_sprite1014_gap as five
import qualify_sprite_all_gap as eleven
from sprite_gap_checks import ENTRY_ROOMS, ROOT, entry_frames, module_views, read, require, sha
from sprite_replay import capture, check_capture, dump_tags, fixture, native_host, reference_host

REPLAY = ROOT / 'local/sprite-entry-replay'
DONOR = 'cheap-demo'
TARGETS = (five, eleven)
SCRIPTS = {
    '12D': 'sprite10-room12d-native2',
    '155': 'sprite12-room155-shared',
    '156': 'sprite10-room156-shared',
    '157': 'sprite10-room157-shared',
    '158': 'sprite11-room158-shared',
    '159': 'sprite12-room159-shared',
    '15B': 'sprite10-room15B-shared',
    '15C': 'sprite10-room15C-shared',
}


def commands(script):
    return [line for line in script.splitlines() if not line.lstrip().startswith(b'#')]


def fixtures(hosts):
    inputs = ROOT / 'recomp/inputs'
    for room, donor in ENTRY_ROOMS.items():
        path = inputs / (SCRIPTS[room] + '.script')
        script = path.read_bytes()
        require(dump_tags(script) == ['map', 'castle_idle', *entry_frames(room)],
                f'{path.name} sample list differs')
        # The original 156 donor script differs only in the opening comment.
        source = inputs / 'sprite11-room156-shared.script' if room == '156' else path
        data = source.read_bytes()
        require(commands(data) == commands(script), f'{room} entry scripts differ')
        yield donor, data, fixture(DONOR, hosts[DONOR], source, data)
        native = b'turbo on\n' + script
        for target in TARGETS:
            name = f'{target.PREFIX}-{room}-native-v1'
            yield name, native, fixture(target.TARGET, hosts[target.TARGET], path, native)


def replay(root, *, create=False):
    root = root.resolve()
    hosts = {DONOR: reference_host(DONOR), **{t.TARGET: native_host(t.TARGET) for t in TARGETS}}
    cases = list(fixtures(hosts))
    if create:
        m1.verify_upstreams()
        root.mkdir(parents=True, exist_ok=False)

        def run(case):
            name, script, receipt = case
            capture(root / name, script, receipt, reference=receipt['host'] == DONOR)

        with ThreadPoolExecutor(4) as pool:
            list(pool.map(run, cases))
    receipts = {name: check_capture(root / name, script, receipt) for name, script, receipt in cases}
    reports = {}
    for target in TARGETS:
        banks = {'bank=' + pack['address'][:2] for pack in native_runtime.product_packs(target.TARGET)}
        for room in ENTRY_ROOMS:
            directory = root / f'{target.PREFIX}-{room}-native-v1'
            require(module_views(directory).keys() == banks, f'{directory.name} module banks differ')
        reports[target.TARGET] = target.measure(root.joinpath)
    return dict(hosts=hosts, receipt_sha256=receipts, targets=reports)


def check(root):
    result = replay(root)
    require(read(root / 'report.json') == result, 'saved entry report differs')
    return result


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
        result = check(root)
    else:
        result = replay(root, create=True)
        with output.open('x') as f:
            json.dump(result, f, indent=2)
            f.write('\n')
    print(output, sha(output.read_bytes()))
    for target, report in result['targets'].items():
        print(target, 'exact entry rooms', report['exact_rooms'])


if __name__ == '__main__':
    main()
