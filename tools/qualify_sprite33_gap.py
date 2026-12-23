#!/usr/bin/env python3
"""Qualify the sprite 33 gap record against the 7hero donor.

The tool checks the target identities, the installed record, the module view
counters and the room 0x0FE actor parity. The tool does not claim movement or a
course pass.
"""
from capture_fixtures import capture_dir
from sprite_gap_checks import module_view, require, run, single_target, single_slot_samples

TARGET = 'demo11-native-sprite33'
DONOR_CAPTURE = 'sprite33-0fe-donor-v1'
NATIVE_CAPTURE = 'sprite33-0fe-native-v1'
SLOT = 0x33


def qualify(locate=capture_dir):
    report, _, receipt_sha = single_target(TARGET, __doc__)
    samples = single_slot_samples(locate(DONOR_CAPTURE), locate(NATIVE_CAPTURE), SLOT)
    require(samples['r1']['rows_equal'], 'the first sample does not match the donor')
    require(samples['r3']['rows_equal'], 'the third sample does not match the donor')
    return {**report, 'module_receipt_sha256': receipt_sha,
            'module_view': module_view(locate(NATIVE_CAPTURE), 'A7'),
            'donor_capture': DONOR_CAPTURE, 'native_capture': NATIVE_CAPTURE,
            'samples': samples,
            'limits': ['Entry parity only. The second sample holds an 8-pixel X',
                       'difference. Movement and a course pass are not qualified.']}


if __name__ == '__main__':
    run(qualify, __doc__, 'native-sprite33-final.json')
