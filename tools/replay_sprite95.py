#!/usr/bin/env python3
"""Replay the assisted sprite 95 entries, walk and load-phase comparison."""
import native_runtime
import qualify_sprite_gap as gap
from sprite_gap_checks import ROOT, module_views, read, require
from sprite_replay import (CASTLE_CHECKPOINTS, capture_cases, check_capture, check_timing, dump_tags,
                           fixture, native_host, reference_host, run_replay)

REPLAY = ROOT / 'local/sprite95-replay'
DONOR = '7hero'


def routes():
    for room, names in gap.ROOMS.items():
        frames = dict(CASTLE_CHECKPOINTS, r1=4663, r2=4863)
        if room == '16B':
            frames['r3'] = 5063
            script = 'type3-room16b-7hero'
        else:
            script = f'sprite95-room{room.lower()}-entry'
        yield names, script, frames
    yield gap.WALK, 'sprite95-16b-walk-matched', {
        **CASTLE_CHECKPOINTS, **{f'w{i}': 4663 + 141 * i for i in range(9)}}
    yield gap.PHASE, 'sprite95-room16c-fine', {
        **CASTLE_CHECKPOINTS, **{f'f{f}': 4463 + f for f in gap.PHASE_FRAMES}}


def fixtures(hosts):
    for (donor, native), script, frames in routes():
        path = ROOT / 'recomp/inputs' / (script + '.script')
        data = path.read_bytes()
        require(dump_tags(data) == list(frames), f'{path.name} checkpoints differ')
        for name, host, body in ((donor, DONOR, data), (native, gap.TARGET, b'turbo on\n' + data)):
            yield frames, (name, body, fixture(host, hosts[host], path, body))


def replay(root, *, create=False):
    root = root.resolve()
    hosts = {DONOR: reference_host(DONOR), gap.TARGET: native_host(gap.TARGET)}
    cases = list(fixtures(hosts))
    if create:
        capture_cases(root, [case for _, case in cases], {DONOR})
    banks = {'bank=' + pack['address'][:2] for pack in native_runtime.product_packs(gap.TARGET)}
    receipts = {}
    for frames, (name, script, receipt) in cases:
        directory = root / name
        receipts[name] = check_capture(directory, script, receipt)
        check_timing(directory, frames)
        if receipt['host'] == gap.TARGET:
            require(module_views(directory).keys() == banks, f'{name} module banks differ')
    return dict(hosts=hosts, receipt_sha256=receipts, report=gap.qualify(root.joinpath))


def check(root):
    result = replay(root)
    require(read(root / 'report.json') == result, 'saved sprite 95 replay differs')
    return result


if __name__ == '__main__':
    run_replay(__doc__, replay, check)
