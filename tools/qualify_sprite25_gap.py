#!/usr/bin/env python3
"""Qualify the sprite 25 gap record against the 7hero donor.

The tool checks the target identities, the installed record, the module view
counters and the room 154 actor parity. The fine capture shows a one-pixel Y
lag that matches a ten-frame mode-onset difference. It does not claim movement
or a course pass.
"""
from sprite_gap_checks import (actors, check_y_gap, module_view, require, run, single_slot_samples,
                               single_target, wram)

TARGET = 'demo11-native-sprite25'
DONOR_CAPTURE = 'sprite25-154-donor-v1'
NATIVE_CAPTURE = 'sprite25-154-native-v1'
FINE = ('sprite25-154-fine-donor-v1', 'sprite25-154-fine-native-v1')
SLOT = 0x25


def fine_series(directory):
    result = {}
    for frame in range(140, 300, 10):
        body = wram(directory, f'f{frame}', optional=True)
        if body is not None:
            result[frame] = (body[0x100], actors(body))
    return result


def qualify():
    report, _, receipt_sha = single_target(TARGET, __doc__)
    samples = single_slot_samples(DONOR_CAPTURE, NATIVE_CAPTURE, SLOT)
    check_y_gap(samples, 5)
    donor_fine = fine_series(FINE[0])
    native_fine = fine_series(FINE[1])
    require(donor_fine and native_fine, 'missing the fine captures')
    onset = lambda series: min(frame for frame, (mode, _) in series.items() if mode == 0x14)
    donor_onset, native_onset = onset(donor_fine), onset(native_fine)
    frames = sorted(frame for frame in donor_fine if frame in native_fine)
    lags = []
    for frame in frames:
        donor_rows = donor_fine[frame][1]
        native_rows = native_fine[frame][1]
        if len(donor_rows) == 1 and len(native_rows) == 1:
            lags.append(donor_rows[0]['y']-native_rows[0]['y'])
    require(lags, 'the fine captures hold no single-actor frame')
    require(max(abs(lag) for lag in lags) <= 2,
            'the fine Y gap exceeds two pixels')
    return {**report, 'module_receipt_sha256': receipt_sha,
            'module_view': module_view(NATIVE_CAPTURE, 'A8'),
            'donor_capture': DONOR_CAPTURE, 'native_capture': NATIVE_CAPTURE,
            'samples': samples,
            'fine': {'donor_capture': FINE[0], 'native_capture': FINE[1],
                     'mode_onset_donor': donor_onset, 'mode_onset_native': native_onset,
                     'onset_gap': donor_onset-native_onset,
                     'max_abs_y_lag': max(abs(lag) for lag in lags)},
            'limits': ['Entry parity only. The target holds a one-pixel Y lag that',
                       'matches a ten-frame mode-onset difference. Movement and a',
                       'course pass are not qualified.']}


if __name__ == '__main__':
    run(qualify, __doc__, 'native-sprite25-final.json')
