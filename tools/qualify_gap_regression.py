#!/usr/bin/env python3
"""Compare scripted WRAM samples on two installed native sprite builds.

These assisted routes use map and player shortcuts. They do not qualify
unassisted traversal or a course pass.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import re

from restoration_targets import RESTORATIONS
from sprite_gap_checks import ROOT, read, require, sha
from sprite_replay import capture, check_capture, dump_tags, fixture, native_host

BASE = 'demo11-native-sprite9e'
GAP = 'demo11-native-sprite-full'
PRODUCT = 'demo11-native-product'
# Each standard route must reach active gameplay in the intended room.
CHECKPOINTS = {
    'demo11-s004-entry': ('s004', 0x004),
    'demo11-sky-visuals': ('active', 0x009),
    'demo11-forest-attack': ('resolved3', 0x003),
}
ROUTES = tuple(CHECKPOINTS)
DIRECTORY = ROOT / 'local/gap-regression'


def route_script(route):
    require(re.fullmatch(r'[\w-]+', route), f'invalid route name {route}')
    path = ROOT / 'recomp/inputs' / (route + '.script')
    data = b'turbo on\n' + path.read_bytes()
    return path, data, dump_tags(data)


def verify_run(directory, script, receipt, tags):
    digest = check_capture(directory, script, receipt)
    log = (directory / 'run.log').read_text()
    require('exit: script quit' in log, f'{directory} missing clean host exit')
    logged = re.findall(r'^script f=\d+ dump (\S+) ok$', log, re.M)
    require(logged == tags, f'{directory} dump log differs from script')
    names = {tag + '.wram.bin' for tag in tags}
    require({p.name for p in directory.glob('*.wram.bin')} == names,
            f'{directory} unexpected WRAM samples')
    if directory.name in CHECKPOINTS:
        tag, room = CHECKPOINTS[directory.name]
        require(tag in tags, f'{directory.name} missing {tag} checkpoint')
        body = (directory / (tag + '.wram.bin')).read_bytes()
        require(body[0x100] == 0x14 and int.from_bytes(body[0x10B:0x10D], 'little') == room,
                f'{directory} did not reach active room {room:03X}')
    return digest


def compare(root, route, hosts, *, create=False):
    path, script, tags = route_script(route)
    receipts = {}
    for target, identity in hosts.items():
        directory = root / target / route
        receipt = fixture(target, identity, path, script)
        if create and not directory.exists():
            directory.parent.mkdir(parents=True, exist_ok=True)
            capture(directory, script, receipt)
        receipts[target] = verify_run(directory, script, receipt, tags)
    points = {}
    for tag in sorted(tags):
        name = tag + '.wram.bin'
        a, b = [(root / target / route / name).read_bytes() for target in hosts]
        points[name] = {'equal': a == b, 'size': len(a),
                        'baseline_sha256': sha(a), 'gap_sha256': sha(b)}
    return dict(route=route, points=points, equal=sum(p['equal'] for p in points.values()),
                total=len(points), script_sha256=sha(script), receipt_sha256=receipts)


def qualify(root, gap, routes=ROUTES, *, create=False):
    require(gap in RESTORATIONS and gap != BASE, 'choose a distinct sprite target')
    require(routes and len(routes) == len(set(routes)), 'choose distinct routes')
    hosts = {target: native_host(target) for target in (BASE, gap)}

    def run(route):
        return compare(root, route, hosts, create=create)

    with ThreadPoolExecutor(max_workers=3) as pool:
        results = dict(zip(routes, pool.map(run, routes)))
    return dict(scope=__doc__.strip(), baseline=BASE, gap=gap, hosts=hosts, routes=results,
                total=sum(r['total'] for r in results.values()),
                equal=sum(r['equal'] for r in results.values()))


def report_path(root, gap, routes):
    if tuple(routes) == ROUTES:
        return root / gap / 'report.json'
    # Keep partial runs separate from the three-route test fixture.
    return root / gap / ('routes-' + sha(json.dumps(routes).encode())[:16] + '.json')


def check(root, gap, routes=ROUTES, output=None):
    report = qualify(root, gap, routes)
    require(read(output or report_path(root, gap, routes)) == report, 'saved report differs')
    require(report['equal'] == report['total'], 'WRAM regression')
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--routes', nargs='+', default=ROUTES)
    parser.add_argument('--gap', default=GAP)
    parser.add_argument('--directory', type=Path, default=DIRECTORY)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--check', action='store_true', help='verify an existing report and its captures only')
    args = parser.parse_args()
    root = args.directory.resolve()
    if not root.is_relative_to(ROOT / 'local'):
        parser.error('choose a capture directory under local/')
    output = args.output or report_path(root, args.gap, args.routes)
    if args.check or output.exists():
        report = check(root, args.gap, args.routes, output)
    else:
        report = qualify(root, args.gap, args.routes, create=True)
        output.parent.mkdir(parents=True, exist_ok=True)
        with output.open('x') as f:
            json.dump(report, f, indent=2)
            f.write('\n')
    print(output, sha(output.read_bytes()))
    print('equal', report['equal'], 'of', report['total'])
    for route, entry in report['routes'].items():
        print(route, entry['equal'], 'of', entry['total'])
    if report['equal'] != report['total']:
        raise SystemExit('WRAM regression')


if __name__ == '__main__':
    main()
