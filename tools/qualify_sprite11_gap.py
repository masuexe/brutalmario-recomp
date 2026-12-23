#!/usr/bin/env python3
"""Qualify the sprite 11 gap record against the cheap-demo donor.

The tool checks the target identities, the installed record, the module view
counters and the room 158 actor parity. Room 156 needs slot 10 as well, so the
tool records it as a dependent room. It does not claim movement or a course
pass.
"""
from capture_fixtures import capture_dir
from sprite_gap_checks import (actors, customs, module_view, require, run, samples, single_target,
                               wram)

TARGET = 'demo11-native-sprite11'
SLOT = 0x11
EXACT_ROOM = '158'
DEPENDENT_ROWS = {('156', 0x10), ('158', 0x10)}


def qualify(locate=capture_dir):
    report, _, receipt_sha = single_target(TARGET, __doc__)
    rows = samples(locate(f'sprite11-{EXACT_ROOM}-donor-v1'), locate(f'sprite11-{EXACT_ROOM}-native-v1'),
                   only_slot=SLOT)
    require(all(sample['rows_equal'] for sample in rows.values()),
            f'room {EXACT_ROOM} does not match the donor in every sample')
    dependent = {}
    for room, custom in sorted(DEPENDENT_ROWS):
        donor = actors(wram(locate(f'sprite11-{room}-donor-v1'), 'r1'))
        native = actors(wram(locate(f'sprite11-{room}-native-v1'), 'r1'))
        entry = dependent.setdefault(room, {'donor_customs': customs(donor), 'requires_slots': []})
        if custom not in customs(native):
            entry['requires_slots'].append(custom)
    require(all(entry['requires_slots'] for entry in dependent.values()),
            'a dependent room shows no missing slot')
    return {**report, 'module_receipt_sha256': receipt_sha,
            'module_view': module_view(locate(f'sprite11-{EXACT_ROOM}-native-v1'), 'AA'),
            'exact_room': EXACT_ROOM, 'samples': rows,
            'dependent_rooms': dependent,
            'limits': ['Entry parity for room 158 only. Rooms 156 and 158 also',
                       'place slot 10, which this target does not carry. Movement',
                       'and a course pass are not qualified.']}


if __name__ == '__main__':
    run(qualify, __doc__, 'native-sprite11-final.json')
