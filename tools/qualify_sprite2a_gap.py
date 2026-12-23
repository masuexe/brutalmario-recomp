#!/usr/bin/env python3
"""Qualify the sprite 2A gap record against the 7hero donor.

The tool checks the target identities, the installed record, the code
adaptation count, the module view counters and the room 0FF actor parity. It
does not claim movement or a course pass.
"""
from capture_fixtures import capture_dir
from sprite_gap_checks import check_y_gap, module_view, require, run, single_target, single_slot_samples

TARGET = 'demo11-native-sprite2a'
DONOR_CAPTURE = 'sprite2a-0ff-donor-v1'
NATIVE_CAPTURE = 'sprite2a-0ff-native-v1'
SLOT = 0x2A


def qualify(locate=capture_dir):
    report, recipe, receipt_sha = single_target(TARGET, __doc__)
    require(len(recipe['code_patches']) == 39,
            'the review must adapt 39 source-bank calls')
    for patch in recipe['code_patches']:
        require(patch['before'][:2] in ('22', '5c'), 'a patch is not a long call')
        require(patch['before'][:6] == patch['after'][:6],
                'a patch changes the low 16 bits')
    report.update(code_patches=len(recipe['code_patches']), dispatch_tables=len(recipe['dispatch_tables']))
    samples = single_slot_samples(locate(DONOR_CAPTURE), locate(NATIVE_CAPTURE), SLOT)
    check_y_gap(samples, 1)
    require(samples['r1']['rows_equal'], 'the first sample does not match the donor')
    return {**report, 'module_receipt_sha256': receipt_sha,
            'module_view': module_view(locate(NATIVE_CAPTURE), 'A9'),
            'donor_capture': DONOR_CAPTURE, 'native_capture': NATIVE_CAPTURE,
            'samples': samples,
            'limits': ['Entry parity only. The later samples hold a one-pixel Y',
                       'difference. Movement and a course pass are not qualified.']}


if __name__ == '__main__':
    run(qualify, __doc__, 'native-sprite2a-final.json')
