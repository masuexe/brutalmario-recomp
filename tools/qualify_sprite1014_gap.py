#!/usr/bin/env python3
"""Qualify the combined sprite 10 to 14 gap target against the cheap-demo donor.

The target carries five gap records at once. This tool checks the identities,
every installed record, the pack layout and the room actor parity. It reports a
room as exact when every sample matches the donor. It does not claim movement or
a course pass.
"""
from sprite_gap_checks import entry_report, run

TARGET = 'demo11-native-sprite10-14'


def qualify():
    report = entry_report(TARGET, __doc__, 'sprite1014', records=5, min_views=5, include_packs=True)
    report['limits'] = ['Entry parity only. A room counts as exact when every',
                        'captured sample matches the donor. Movement and a course',
                        'pass are not qualified.']
    return report


if __name__ == '__main__':
    run(qualify, __doc__, 'native-sprite1014-final.json', show_rooms=True)
