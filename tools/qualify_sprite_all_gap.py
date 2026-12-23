#!/usr/bin/env python3
"""Qualify the eleven-record gap target against the cheap-demo donor.

The target carries every cheap-demo gap record that has an install so far.
This tool checks the identities, every installed record, the pack layout and
the room actor parity. It reports a room as exact when every sample matches.
It does not claim movement or a course pass.
"""
import qualify_phase_alignment as phase_alignment
from capture_fixtures import capture_dir
from sprite_gap_checks import entry_report, run

TARGET = 'demo11-native-sprite-all'
PREFIX = 'spriteall'


def measure(locate):
    return entry_report(TARGET, __doc__, PREFIX, records=11, min_views=13, locate=locate)


def qualify():
    report = measure(capture_dir)
    report['phase'] = phase_alignment.measure_all()
    report['limits'] = ['Entry parity only. A room counts as exact when every',
                        'captured sample matches the donor. Movement and a course',
                        'pass are not qualified.']
    return report


if __name__ == '__main__':
    run(qualify, __doc__, 'native-sprite-all-final.json', show_rooms=True)
