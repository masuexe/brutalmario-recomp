#!/usr/bin/env python3
"""Qualify the full gap target against the donor versions.

The target carries 31 custom sprite records from cheap-demo. This tool checks
the identities, every installed record, the pack layout and the room actor
parity for a sample of rooms. It does not claim movement or a course pass.
"""
from sprite_gap_checks import (ROOT, actors, best_alignment, combined_target, module_views,
                               raw_rows, read, require, room_samples, run, wram)

TARGET = 'demo11-native-sprite-full'
STALLED_ROOMS = {
    '085': ('room085-donor-v1', 'room085-native-v1'),
    '091': ('room091-donor-v1', 'room091-native-v1'),
    '0A2': ('room0A2-donor-v1', 'room0A2-native-v1'),
    '0BA': ('room0BA-donor-v1', 'room0BA-native-v1'),
    '0BB': ('room0BB-donor-v1', 'room0BB-native-v1'),
    '0F3': ('room0F3-donor-v1', 'room0F3-native-v1'),
}
OPEN_ROOMS = {
    '001': ('room001-donor-v1', 'room001-native-v1'),
    '075': ('room075-donor-v1', 'room075-native-v1'),
    '0B1': ('room0B1-donor-v1', 'room0B1-native-v1'),
    '0B3': ('room0B3-donor-v1', 'room0B3-native-v1'),
    '13F': ('room13F-donor-v1', 'room13F-native-v1'),
    '15E': ('room15E-donor-v1', 'room15E-native-v1'),
    '163': ('room163-donor-v1', 'room163-native-v1'),
    '0B5': ('room0B5-donor-v1', 'room0B5-native-v1'),
    '0B6': ('room0B6-donor-v1', 'room0B6-native-v1'),
    '162': ('room162-donor-v1', 'room162-native-v1'),
    '05B': ('room05B-donor-v1', 'room05B-native-v1'),
    '0A5': ('room0A5-donor-v1', 'room0A5-native-v1'),
    '164': ('room164-donor-v1', 'room164-native-v1'),
    '096': ('room096-donor-v1', 'room096-native-v1'),
    '0A3': ('room0A3-donor-v1', 'room0A3-native-v1'),
    '110': ('room110-donor-v1', 'room110-native-v1'),
    '13C': ('room13C-donor-v1', 'room13C-native-v1'),
    '14E': ('room14E-donor-v1', 'room14E-native-v1'),
    '151': ('room151-donor-v1', 'room151-native-v1'),
    '190': ('room190-donor-v1', 'room190-native-v1'),
}
ROOMS = {
    '155': ('sprite12-155-donor-v1', 'spritefull-155-native-v1',
            ('r1', 'r2', 'r3', 'r4'), True),
    '083': ('room083-donor-v1', 'room083-native-v1', ('r1',), True),
    '087': ('room087-donor-v1', 'room087-native-v1', ('r1',), True),
    '142': ('room142-donor-v1', 'room142-native-v1', ('r1', 'r2'), True),
    '147': ('room147-donor-v1', 'room147-native-v1', ('r1', 'r2'), True),
    '05D': ('room05D-donor-v1', 'room05D-native-v1', ('r1', 'r2'), True),
    '15D': ('room15D-donor-v1', 'room15D-native-v1', ('r1', 'r2'), True),
    '08B': ('room08B-donor-v1', 'room08B-native-v1', ('r1', 'r2'), True),
    '160': ('room160-donor-v1', 'room160-native-v1', ('r1', 'r2'), True),
    '0AF': ('room0AF-donor-v1', 'room0AF-native-v1', ('r1', 'r2'), True),
    '00D': ('room00D-donor-v1', 'room00D-native-v1', ('r1', 'r2'), True),
}


def stalled_report():
    """Record the mode and the frame counter of each stalled room."""
    result = {}
    for room, (donor_dir, native_dir) in STALLED_ROOMS.items():
        entry = {}
        for host, directory in (('donor', donor_dir), ('native', native_dir)):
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


def qualify():
    report, recipes = combined_target(TARGET, __doc__, 35)
    rooms = {}
    for room, (donor_dir, native_dir, tags, exact) in ROOMS.items():
        samples = room_samples(donor_dir, native_dir, tags, include_modes=True)
        checked = [tag for tag, sample in samples.items()
                   if sample['rows_equal'] is not None]
        matched = [tag for tag in checked if samples[tag]['rows_equal']]
        same_mode = all(samples[tag]['native_mode'] == samples[tag]['donor_mode']
                        for tag in checked)
        live = all(samples[tag]['native_mode'] >= 0x13 for tag in checked)
        rooms[room] = {'samples': samples, 'checked': len(checked),
                       'matched': len(matched), 'required_exact': exact,
                       'same_mode': same_mode, 'native_live': live,
                       'rows_equal': (live and len(checked) > 0
                                      and checked == matched)}
        if exact:
            require(rooms[room]['rows_equal'], f'room {room} does not match the donor')
    counters = module_views('spritefull-155-native-v1')
    require(len(counters) >= 37, 'fewer than 37 module views ran')
    return {**report,
            'records': len(recipes),
            'packs': len(recipes) + 2,
            'slots': [recipe['record']['slot'] for recipe in recipes],
            'module_views': len(counters),
            'oneframe_phase': {room: oneframe_phase(*spec)
                               for room, spec in PHASE_ROOMS.items()},
            'room_lists': read(ROOT/'local/reports/native-sprite-full-lists.json')
                               if (ROOT/'local/reports/native-sprite-full-lists.json').is_file()
                               else None,
            'stalled_rooms': stalled_report(),
            'rooms': rooms,
            'open_rooms': {room: open_room(*pair) for room, pair in OPEN_ROOMS.items()},
            'exact_rooms': sorted(room for room, entry in rooms.items()
                                  if entry['rows_equal']),
            'limits': ['Entry parity for four sampled rooms only. Movement and a',
                       'course pass are not qualified.']}


if __name__ == '__main__':
    run(qualify, __doc__, 'native-sprite-full-final.json', show_rooms=True)
