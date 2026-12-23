#!/usr/bin/env python3
"""Replay the assisted sprite-full fixtures against one installed build and official donors."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path

import m1
import native_runtime
from prepare_rom import verify
import qualify_sprite_full_gap as full
from sprite_replay import capture, check_capture, dump_tags, fixture, native_host
from sprite_gap_checks import ROOT, module_views, read, require, room_samples, sha, wram

TARGET = full.TARGET
CORE_OPTIONS = 'snes9x_echo_buffer_hack=enabled'
FRONTEND = ROOT / 'local/build/snesref/snesref'
CORE = ROOT / 'local/upstream/snes9x/libretro/snes9x_libretro.so'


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
    result = {TARGET: host}
    for donor in ('cheap-demo', 'mazo'):
        spec = read(ROOT / 'config' / (donor + '-donor.json'))['output']
        verify(donor_rom(donor).read_bytes(), spec, donor)
        result[donor] = dict(rom_sha256=spec['sha256'], frontend_sha256=sha(FRONTEND.read_bytes()),
                             core_sha256=sha(CORE.read_bytes()), reference_core_options=CORE_OPTIONS)
    return result


def donor_rom(donor):
    return ROOT / 'local/content-versions' / donor / 'rom.sfc'


def fixtures(identities):
    for reference, native, donor, path, _, _ in routes():
        script = path.read_bytes()
        for name, host, data in ((native, TARGET, b'turbo on\n' + script), (reference, donor, script)):
            yield name, data, fixture(host, identities[host], path, data)


def reference_command(directory, route, host, env):
    env.update(SNESREF_HEADLESS='1', SNESREF_WRAM_FILL='0', SNESREF_SCRIPT=str(route),
               SNESREF_CORE_OPTIONS=CORE_OPTIONS,
               SNESREF_DUMP_DIR=str(directory), SNESREF_TRACE_FILE=str(directory / 'wram.jsonl'),
               SNESREF_WAV=str(directory / 'audio.wav'))
    return [FRONTEND, CORE, donor_rom(host)]


def replay(root, jobs):
    identities = hosts()
    m1.verify_upstreams()
    root.mkdir(parents=True, exist_ok=False)
    (root / 'hosts.json').write_text(json.dumps(identities, indent=2) + '\n')

    def run(case):
        name, script, receipt = case
        reference = None if receipt['host'] == TARGET else reference_command
        capture(root / name, script, receipt, reference=reference)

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
