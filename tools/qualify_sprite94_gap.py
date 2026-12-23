#!/usr/bin/env python3
"""Qualify the sprite 94 gap record against the 7hero donor.

The tool checks the target identities, the installed record, the module view
counters and the room 0x0EF actor parity. Two samples must match the donor
exactly. It does not claim movement or a course pass.
"""
from capture_fixtures import capture_dir
from sprite_gap_checks import module_view, require, run, single_target, single_slot_samples

TARGET = 'demo11-native-sprite94'
DONOR_CAPTURE = 'sprite94-0ef-donor-v1'
NATIVE_CAPTURE = 'sprite94-0ef-native-v1'
SLOT = 0x94


def qualify(locate=capture_dir):
    report, _, receipt_sha = single_target(TARGET, __doc__)
    samples = single_slot_samples(locate(DONOR_CAPTURE), locate(NATIVE_CAPTURE), SLOT)
    require(samples['r2']['rows_equal'] and samples['r3']['rows_equal'],
            'the later samples do not match the donor')
    require([(row['slot'], row['x']) for row in samples['r1']['donor']]
            == [(row['slot'], row['x']) for row in samples['r1']['native']],
            'the first sample differs in slot or X')
    return {**report, 'module_receipt_sha256': receipt_sha,
            'module_view': module_view(locate(NATIVE_CAPTURE), 'A6'),
            'donor_capture': DONOR_CAPTURE, 'native_capture': NATIVE_CAPTURE,
            'samples': samples,
            'limits': ['Entry parity only. The first sample holds a 7-pixel Y',
                       'difference in slot 9. Movement and a course pass are not',
                       'qualified.']}


if __name__ == '__main__':
    run(qualify, __doc__, 'native-sprite94-final.json')
