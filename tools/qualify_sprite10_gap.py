#!/usr/bin/env python3
"""Qualify the sprite 10 gap record against the cheap-demo donor.

The tool checks the target identities, the installed record, the module view
counters and the room 12D and 15B actor parity. Rooms 156, 157 and 15C need
slots 11 to 14 as well, so the tool records them as dependent rooms. It does
not claim movement or a course pass.
"""
from capture_fixtures import capture_dir
from sprite_gap_checks import (actors, customs, module_view, require, run, samples, single_target,
                               wram)

TARGET = 'demo11-native-sprite10'
SLOT = 0x10
EXACT_ROOMS = ('12d', '15B')
DEPENDENT_ROOMS = ('156', '157', '15C')


def qualify(locate=capture_dir):
    report, _, receipt_sha = single_target(TARGET, __doc__)
    rooms = {}
    for room in EXACT_ROOMS:
        rows = samples(locate(f'sprite10-{room}-donor-v2'), locate(f'sprite10-{room}-native-v2'))
        for sample in rows.values():
            require(all(row['custom'] in (SLOT, None) for row in sample['native']),
                    f'an unexpected custom slot appears in room {room}')
        require(rows['r2']['rows_equal'] and rows['r3']['rows_equal'],
                f'room {room} does not match the donor in the later samples')
        rooms[room] = rows
    dependent = {}
    for room in DEPENDENT_ROOMS:
        donor = customs(actors(wram(locate(f'sprite10-{room}-donor-v2'), 'r1')))
        native = customs(actors(wram(locate(f'sprite10-{room}-native-v2'), 'r1')))
        missing = [slot for slot in donor if slot != SLOT]
        require(missing, f'room {room} shows no dependent slot')
        dependent[room] = {'donor_customs': donor, 'native_customs': native,
                           'requires_slots': missing}
    return {**report, 'module_receipt_sha256': receipt_sha,
            'module_view': module_view(locate('sprite10-12d-native-v2'), 'A4'),
            'exact_rooms': rooms,
            'dependent_rooms': dependent,
            'limits': ['Entry parity for rooms 12D and 15B only. Rooms 156, 157',
                       'and 15C also need custom slots 11 to 14, which stay open.',
                       'Movement and a course pass are not qualified.']}


if __name__ == '__main__':
    run(qualify, __doc__, 'native-sprite10-final.json')
