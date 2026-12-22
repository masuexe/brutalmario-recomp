#!/usr/bin/env python3
"""Qualify the full gap target against the donor versions.

The target carries 31 custom sprite records from cheap-demo. This tool checks
the identities, every installed record, the pack layout and the room actor
parity for a sample of rooms. It does not claim movement or a course pass.
"""
import sys

from capture_fixtures import capture_dir
from sprite_gap_checks import (ROOT, actors, best_alignment, combined_target, module_views,
                               raw_rows, read, require, room_samples, run, wram)

TARGET = 'demo11-native-sprite-full'


def pair(room):
    return f'room{room}-donor-v1', f'room{room}-native-v1'


STALLED_ROOMS = {room: pair(room) for room in ('085', '091', '0A2', '0BA', '0BB', '0F3')}
OPEN_ROOMS = {room: pair(room) for room in (
    '001', '075', '0B1', '0B3', '13F', '15E', '163', '0B5', '0B6', '162',
    '05B', '0A5', '164', '096', '0A3', '110', '13C', '14E', '151', '190')}
ROOMS = {
    '155': ('sprite12-155-donor-v1', 'spritefull-155-native-v1', ('r1', 'r2', 'r3', 'r4')),
    **{room: (*pair(room), ('r1',)) for room in ('083', '087')},
    **{room: (*pair(room), ('r1', 'r2')) for room in (
        '142', '147', '05D', '15D', '08B', '160', '0AF', '00D')},
}


def stalled_report(locate):
    """Record the mode and the frame counter of each stalled room."""
    result = {}
    for room, (donor_dir, native_dir) in STALLED_ROOMS.items():
        entry = {}
        for host, directory in (('donor', donor_dir), ('native', native_dir)):
            directory = locate(directory)
            a = wram(directory, 'r1', optional=True)
            if a is None:
                entry[host] = None
                continue
            b = wram(directory, 'r2', optional=True) or a
            entry[host] = {'mode': a[0x100],
                           'frame': a[0x13] | (a[0x14] << 8),
                           'frame_later': b[0x13] | (b[0x14] << 8),
                           'frozen': (a[0x13] | (a[0x14] << 8)) ==
                                     (b[0x13] | (b[0x14] << 8))}
        result[room] = {'donor': entry.get('donor'), 'native': entry.get('native'),
                        'native_frozen': bool(entry.get('native')
                                              and entry['native']['frozen'])}
    return result


PHASE_ROOMS = {
    '0A5': ('room0A5-one-donor-v1', 'room0A5-one-native-v1', 460, 61, 'h'),
    '091': ('room091-one-donor-v1', 'room091-one-native-v1', 160, 81, 'h'),
    '190': ('room190-one-mazod-v1', 'room190-one-native-v1', 160, 81, 'h'),
    '151': ('room151-one-donor-v1', 'room151-one-native-v1', 160, 81, 'h'),
    '0A2': ('room0A2-one-donor-v1', 'room0A2-one-native-v1', 160, 81, 'h'),
    '0B5': ('room0B5-one-donor-v1', 'room0B5-one-native-v1', 160, 81, 'h'),
}


def oneframe_phase(donor_dir, native_dir, first, count, tag):
    """Find the frame offset that aligns the actor rows of one room."""
    def rows(directory, frame):
        body = wram(directory, f'{tag}{frame}', optional=True)
        return raw_rows(body) if body is not None else None

    donor = {frame: rows(donor_dir, frame) for frame in range(first, first+count)}
    native = {frame: rows(native_dir, frame) for frame in range(first, first+count)}
    donor = {key: value for key, value in donor.items() if value is not None}
    native = {key: value for key, value in native.items() if value is not None}
    offset, equal, checked = best_alignment(donor, native, range(-60, 61), prefer_nearest=False)
    mismatched = [frame for frame in sorted(donor)
                  if (frame+offset) in native and donor[frame] != native[frame+offset]]
    return {'offset': offset, 'equal': equal, 'checked': checked,
            'mismatch_frames': mismatched, 'residual': len(mismatched)}


def open_room(donor_dir, native_dir):
    donor = actors(wram(donor_dir, 'r2'))
    native = actors(wram(native_dir, 'r2'))
    return {'donor_actors': len(donor), 'native_actors': len(native), 'rows_equal': donor == native}


def measure(locate, scope):
    report, recipes = combined_target(TARGET, scope, 35)
    rooms = {}
    for room, (donor_dir, native_dir, tags) in ROOMS.items():
        samples = room_samples(locate(donor_dir), locate(native_dir), tags, include_modes=True)
        checked = [tag for tag, sample in samples.items()
                   if sample['rows_equal'] is not None]
        matched = [tag for tag in checked if samples[tag]['rows_equal']]
        same_mode = all(samples[tag]['native_mode'] == samples[tag]['donor_mode']
                        for tag in checked)
        live = all(samples[tag]['native_mode'] >= 0x13 for tag in checked)
        rooms[room] = {'samples': samples, 'checked': len(checked),
                       'matched': len(matched), 'required_exact': True,
                       'same_mode': same_mode, 'native_live': live,
                       'rows_equal': (live and len(checked) > 0
                                      and checked == matched)}
        require(rooms[room]['rows_equal'], f'room {room} does not match the donor')
    counters = module_views(locate(ROOMS['155'][1]))
    require(len(counters) >= 37, 'fewer than 37 module views ran')
    return {**report,
            'records': len(recipes),
            'packs': len(recipes) + 2,
            'slots': [recipe['record']['slot'] for recipe in recipes],
            'module_views': len(counters),
            'oneframe_phase': {room: oneframe_phase(locate(donor), locate(native), *spec)
                               for room, (donor, native, *spec) in PHASE_ROOMS.items()},
            'room_lists': None,
            'stalled_rooms': stalled_report(locate),
            'rooms': rooms,
            'open_rooms': {room: open_room(locate(donor), locate(native))
                           for room, (donor, native) in OPEN_ROOMS.items()},
            'exact_rooms': sorted(rooms)}


def qualify():
    """Reproduce the archived mixed-build JSON format."""
    report = measure(capture_dir, __doc__)
    lists = ROOT / 'local/reports/native-sprite-full-lists.json'
    report['room_lists'] = read(lists) if lists.is_file() else None
    report['limits'] = ['Entry parity for four sampled rooms only. Movement and a',
                        'course pass are not qualified.']
    return report


if __name__ == '__main__':
    print('Historical mixed-build report. Use replay_sprite_full.py for a single build.', file=sys.stderr)
    run(qualify, __doc__, 'native-sprite-full-final.json', show_rooms=True)
