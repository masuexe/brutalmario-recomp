#!/usr/bin/env python3
"""Qualify the sprite 12 gap record against the cheap-demo donor.

The tool checks the target identities, the installed record, the module view
counters and the room 155 slot-12 actor parity. Rooms 155, 157, 159, 15B and
15C also place other gap slots, so the tool compares slot-12 rows only. It does
not claim movement or a course pass.
"""
from capture_fixtures import capture_dir
from sprite_gap_checks import (actors, customs, module_view, require, run, samples, single_target,
                               wram)

TARGET = 'demo11-native-sprite12'
SLOT = 0x12
EXACT_ROOM = '155'
SAMPLES = ('r1', 'r2', 'r3', 'r4')
ROOMS = ('155', '157', '159', '15B', '15C')


def qualify(locate=capture_dir):
    report, _, receipt_sha = single_target(TARGET, __doc__)
    rows = samples(locate(f'sprite12-{EXACT_ROOM}-donor-v1'), locate(f'sprite12-{EXACT_ROOM}-native-v1'),
                   SAMPLES, only_slot=SLOT)
    require(all(sample['rows_equal'] for sample in rows.values()),
            f'room {EXACT_ROOM} does not match the donor in every sample')

    def first_customs(room, host):
        body = wram(locate(f'sprite12-{room}-{host}-v1'), 'r1', optional=room == '15C')
        return customs(actors(body)) if body is not None else []

    rooms = {room: {'donor_customs': first_customs(room, 'donor'),
                    'native_customs': first_customs(room, 'native')} for room in ROOMS}
    return {**report, 'module_receipt_sha256': receipt_sha,
            'module_view': module_view(locate(f'sprite12-{EXACT_ROOM}-native-v1'), 'AB', threshold=1000),
            'exact_room': EXACT_ROOM, 'samples': rows, 'rooms': rooms,
            'limits': ['Slot 12 rows only. Every room that places slot 12 also',
                       'places other gap slots, so a full actor list cannot match',
                       'until those slots are installed. Movement and a course',
                       'pass are not qualified.']}


if __name__ == '__main__':
    run(qualify, __doc__, 'native-sprite12-final.json')
