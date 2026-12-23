#!/usr/bin/env python3
"""Compare donor and recipient sprite lists for every slot in the full gap target.

Each room retains all its donor slot comparisons. A list difference alone
does not establish a missing actor or qualify gameplay.
"""
import argparse
import json
from pathlib import Path

import native_sprite_gap
from audit_sprite_gaps import DONORS, RECIPIENT, ROOT, list_bytes, verified_rom
from prepare_rom import verify
from prepare_sprite_module import check_record
from restore_star_world_1 import sha

TARGET = 'demo11-native-sprite-full'
REPORTS = ROOT / 'local/reports'
DONOR_MANIFESTS = {f'config/{name}-donor.json': name for name in DONORS}


def compare():
    cfg, pairs = native_sprite_gap.settings(TARGET)
    if cfg['base_restoration'] != RECIPIENT:
        raise ValueError('unexpected sprite-full recipient')
    recipient = verified_rom(RECIPIENT)
    verify(recipient, cfg['base_output'], 'sprite-full base')
    donors = {}
    rooms = {}
    slots = set()
    for path, recipe in pairs:
        name = DONOR_MANIFESTS.get(recipe['donor_manifest'])
        if name is None:
            raise ValueError(f'{path} has an unknown donor manifest')
        if name not in donors:
            donors[name] = verified_rom(name)
        donor = donors[name]
        # Re-scan the donor to catch missing or stale recipe room assignments.
        record = check_record(donor, recipe)
        slot = record['slot']
        if slot in slots:
            raise ValueError(f'duplicate sprite-full slot {slot}')
        slots.add(slot)
        for text in record['rooms']:
            room = int(text, 16)
            donor_list = list_bytes(donor, room)
            host_list = list_bytes(recipient, room)
            rooms.setdefault(text, []).append({
                'slot': slot, 'donor': name,
                'donor_size': len(donor_list), 'host_size': len(host_list),
                'equal': donor_list == host_list,
                'donor_sha256': sha(donor_list), 'host_sha256': sha(host_list)})
    if len(slots) != 35:
        raise ValueError('expected 35 sprite-full slots')

    rooms = dict(sorted(rooms.items()))
    equal, different = [], []
    for room, rows in rooms.items():
        rows.sort(key=lambda row: row['slot'])
        if all(row['equal'] for row in rows):
            equal.append(room)
        else:
            different.append(room)
    return {
        'schema': 2, 'scope': __doc__.strip(), 'target': TARGET,
        'recipient': RECIPIENT, 'recipient_rom_sha256': sha(recipient),
        'donor_rom_sha256': {name: sha(rom) for name, rom in sorted(donors.items())},
        'slot_count': len(slots), 'pair_count': sum(map(len, rooms.values())),
        'rooms': rooms, 'equal_rooms': equal, 'different_rooms': different,
    }


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=REPORTS / 'native-sprite-full-lists-v2.json')
    args = parser.parse_args()
    archives = [REPORTS / f'native-sprite-full-{suffix}.json' for suffix in ('lists', 'final')]
    if args.output.resolve() in archives or any(
            path.exists() and args.output.exists() and args.output.samefile(path) for path in archives):
        parser.error('choose a separate output for the new report to preserve the historical snapshot')
    report = compare()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + '\n')
    print(args.output, sha(args.output.read_bytes()))
    print('pairs', report['pair_count'], 'equal', len(report['equal_rooms']),
          'different', report['different_rooms'])
