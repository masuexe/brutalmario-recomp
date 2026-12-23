#!/usr/bin/env python3
"""Qualify the sprite 25 gap record against the 7hero donor.

The tool checks the target identities, the installed record, the module view
counters and the room 154 actor parity. The fine capture shows a one-pixel Y
lag that matches a ten-frame mode-onset difference. It does not claim movement
or a course pass.
"""
from capture_fixtures import capture_dir
from sprite_gap_checks import (actors, check_y_gap, module_view, require, run, single_slot_samples,
                               single_target, wram)

TARGET = 'demo11-native-sprite25'
DONOR_CAPTURE = 'sprite25-154-donor-v1'
NATIVE_CAPTURE = 'sprite25-154-native-v1'
FINE = ('sprite25-154-fine-donor-v1', 'sprite25-154-fine-native-v1')
SLOT = 0x25
FINE_FRAMES = range(140, 300, 10)


def fine_series(directory, *, reference):
    result = {}
    for frame in FINE_FRAMES:
        body = wram(directory, f'f{frame}')
        rows = actors(body)
        expected = [] if reference and frame < 160 else [SLOT]
        require([row['custom'] for row in rows] == expected,
                f'{directory} f{frame} unexpected fine actors')
        result[frame] = (body[0x100], rows)
    return result


def qualify(locate=capture_dir):
    report, _, receipt_sha = single_target(TARGET, __doc__)
    samples = single_slot_samples(locate(DONOR_CAPTURE), locate(NATIVE_CAPTURE), SLOT)
    check_y_gap(samples, 5)
    donor_fine = fine_series(locate(FINE[0]), reference=True)
    native_fine = fine_series(locate(FINE[1]), reference=False)
    donor_onset = min(f for f, (mode, _) in donor_fine.items() if mode == 0x14)
    native_onset = min(f for f, (mode, _) in native_fine.items() if mode == 0x14)
    pairs = {f'f{frame}': dict(donor=donor_fine[frame][1], native=native_fine[frame][1])
             for frame in FINE_FRAMES if frame >= 160}
    check_y_gap(pairs, 2)
    max_lag = max(abs(pair['donor'][0]['y'] - pair['native'][0]['y']) for pair in pairs.values())
    return {**report, 'module_receipt_sha256': receipt_sha,
            'module_view': module_view(locate(NATIVE_CAPTURE), 'A8'),
            'donor_capture': DONOR_CAPTURE, 'native_capture': NATIVE_CAPTURE,
            'samples': samples,
            'fine': {'donor_capture': FINE[0], 'native_capture': FINE[1],
                     'mode_onset_donor': donor_onset, 'mode_onset_native': native_onset,
                     'onset_gap': donor_onset-native_onset,
                     'max_abs_y_lag': max_lag},
            'limits': ['Entry parity only. The target holds a one-pixel Y lag that',
                       'matches a ten-frame mode-onset difference. Movement and a',
                       'course pass are not qualified.']}


if __name__ == '__main__':
    run(qualify, __doc__, 'native-sprite25-final.json')
