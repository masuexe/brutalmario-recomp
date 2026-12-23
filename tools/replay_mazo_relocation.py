#!/usr/bin/env python3
"""Compare assisted Mazo 9B and 9C pipe entries across historical native mounts."""
import native_runtime
from sprite_gap_checks import ROOT, actors, module_views, read, require, wram
from sprite_replay import (CASTLE_CHECKPOINTS, capture_cases, check_capture, check_timing, fixture,
                           native_host, reference_host, run_replay)

ROOMS = {'9b': 0x190, '9c': 0x151}
MOUNTS = {
    '9b': {'sprite-full': 'C8', 'mazo-9b': 'A2', 'sprite9b-9e-probe': '9E', 'product': '9E'},
    '9c': {'sprite-full': 'C9', 'mazo-9c': 'A2', 'sprite9c-probe': 'C9',
           'sprite9c-a2-probe': 'A2', 'sprite9c-9f-probe': '9F', 'product': '9F'},
}


def cases(hosts):
    for slot, mounts in MOUNTS.items():
        for label in ('donor', *mounts):
            donor = label == 'donor'
            target = 'mazo' if donor else 'demo11-native-' + label
            if target not in hosts:
                hosts[target] = reference_host(target) if donor else native_host(target)
            kind = 'donor' if donor else 'native'
            path = ROOT / 'recomp/inputs' / f'mazo-{slot}-{kind}-fixture.script'
            script = (b'' if donor else b'turbo on\n') + path.read_bytes()
            yield f'{slot}-{label}', script, fixture(target, hosts[target], path, script)


def frames(slot, donor):
    start = {'title': 600, 'files': 783, 'intro': 1686}
    start.update(CASTLE_CHECKPOINTS if donor else {'approach146': 2601})
    # Five pipe-action writes take two frames each on both hosts.
    origin = max(start.values()) + 10
    times = [*range(60, 601, 30), 1200]
    if slot == '9b':
        times.append(2400)
    return {**start, **{f'fight{i:03}': origin + i for i in times}}


def check_mount(directory, target, slot, bank):
    packs = native_runtime.provider(target).packs(target)
    address = bank + ('EFAE' if slot == '9b' else '8000')
    code = [p for p in packs if p['address'] == address and p['executable']]
    require(len(code) == 1 and code[0]['pack_file'] in (f'sprite{slot}-code.bin', f'mazo-{slot}-code.bin'),
            f'{target} missing {slot} at {address}')
    views = module_views(directory)
    require(views.keys() == {'bank=' + p['address'][:2] for p in packs}, f'{target} module banks differ')
    counters = views['bank=' + bank]
    require(min(counters.values()) > 0, f'{target} {address} did not run')
    return dict(address=address, **counters)


def samples(directory, slot, donor):
    timing = frames(slot, donor)
    check_timing(directory, timing)
    approach = wram(directory, 'castle_idle' if donor else 'approach146')
    require(approach[0x100] == 0x14 and int.from_bytes(approach[0x10B:0x10D], 'little')
            == (0x190 if donor else 0x146), f'{directory.name} wrong approach')
    result = {}
    for tag in timing:
        if not tag.startswith('fight'):
            continue
        body = wram(directory, tag)
        require(int.from_bytes(body[0x10B:0x10D], 'little') == ROOMS[slot],
                f'{directory.name} {tag} wrong room')
        rows = actors(body)
        for row in rows:
            i = row['slot']
            require(row['custom'] == int(slot, 16), f'{directory.name} {tag} unexpected actor')
            row.update(status=body[0x14C8 + i], state=body[0x1504 + i], phase=body[0xC2 + i])
        result[tag] = dict(mode=body[0x100], actors=rows)
    return result


def compare(slot, runs):
    product = runs['product']
    for label, bank in MOUNTS[slot].items():
        reference = runs['sprite-full'] if bank in ('C8', 'C9') else runs['mazo-' + slot]
        require(runs[label].keys() == reference.keys(), f'{slot} {label} missing native sample')
        for tag, sample in runs[label].items():
            require(sample == reference[tag], f'{slot} {label} {tag} differs from native reference')
    return dict(donor_equal=[tag for tag in product if product[tag] == runs['donor'][tag]],
                product=product, donor=runs['donor'], historical=runs['sprite-full'])


def replay(root, *, create=False):
    root = root.resolve()
    hosts = {}
    runs = list(cases(hosts))
    if create:
        capture_cases(root, runs, {'mazo'})
    receipts, mounts = {}, {}
    series = {slot: {} for slot in ROOMS}
    for name, script, expected in runs:
        directory = root / name
        slot, label = name.split('-', 1)
        receipts[name] = check_capture(directory, script, expected)
        if label != 'donor':
            mounts[name] = check_mount(directory, expected['host'], slot, MOUNTS[slot][label])
        series[slot][label] = samples(directory, slot, label == 'donor')
    return dict(scope=__doc__, hosts=hosts, receipt_sha256=receipts, mounts=mounts,
                rooms={slot: compare(slot, data) for slot, data in series.items()})


def check(root):
    result = replay(root)
    require(read(root / 'report.json') == result, 'saved Mazo relocation report differs')
    return result


if __name__ == '__main__':
    run_replay(__doc__, replay, check)
