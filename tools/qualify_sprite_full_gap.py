#!/usr/bin/env python3
"""Qualify the full gap target against the donor versions.

The target carries 31 custom sprite records from cheap-demo. This tool checks
the identities, every installed record, the pack layout and the room actor
parity for a sample of rooms. It does not claim movement or a course pass.
"""
import re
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


def stall_sample(directory, room):
    first = wram(directory, 'r1')
    last = wram(directory, 'r2')
    # A real stall can produce two byte-identical dumps. Check the host clock.
    log = (directory / 'run.log').read_text()
    frames = re.findall(r'^script f=(\d+) (?:dump (r[12]) (?:ok|fb=\d+x\d+ .*)|quit)$', log, re.M)
    require([tag for _, tag in frames] == ['r1', 'r2', '']
            and int(frames[1][0]) - int(frames[0][0]) == 100 and frames[1][0] == frames[2][0],
            f'{directory.name} expected r1 and r2 100 frames apart')
    require(all(int.from_bytes(body[0x10B:0x10D], 'little') == int(room, 16)
                for body in (first, last)), f'{directory.name} expected room {room}')
    frame = int.from_bytes(first[0x13:0x15], 'little')
    later = int.from_bytes(last[0x13:0x15], 'little')
    return {'mode': first[0x100], 'frame': frame, 'frame_later': later,
            'frozen': frame == later and first[0x100] == last[0x100]}


def stalled_report(locate):
    result = {}
    for room, (donor_dir, native_dir) in STALLED_ROOMS.items():
        donor = stall_sample(locate(donor_dir), room)
        native = stall_sample(locate(native_dir), room)
        result[room] = {'donor': donor, 'native': native, 'native_frozen': native['frozen']}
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
    frames = range(first, first + count)
    donor = {f: raw_rows(wram(donor_dir, f'{tag}{f}')) for f in frames}
    native = {f: raw_rows(wram(native_dir, f'{tag}{f}')) for f in frames}
    offset, equal, checked = best_alignment(donor, native, range(-60, 61), prefer_nearest=False)
    mismatched = [frame for frame in sorted(donor)
                  if (frame+offset) in native and donor[frame] != native[frame+offset]]
    return {'offset': offset, 'equal': equal, 'checked': checked,
            'mismatch_frames': mismatched, 'residual': len(mismatched)}


def open_room(donor_dir, native_dir):
    donor = actors(wram(donor_dir, 'r2'))
    native = actors(wram(native_dir, 'r2'))
    return {'donor_actors': len(donor), 'native_actors': len(native), 'rows_equal': donor == native}


def entry_room(room, donor_dir, native_dir, tags):
    samples = room_samples(donor_dir, native_dir, tags, include_modes=True)
    for tag, sample in samples.items():
        require(sample['rows_equal'] is not None, f'room {room} missing {tag} sample')
    matched = sum(sample['rows_equal'] for sample in samples.values())
    live = all(sample['native_mode'] >= 0x13 for sample in samples.values())
    exact = live and matched == len(tags) > 0
    require(exact, f'room {room} does not match the donor')
    return {'samples': samples, 'checked': len(tags), 'matched': matched, 'required_exact': True,
            'same_mode': all(s['native_mode'] == s['donor_mode'] for s in samples.values()),
            'native_live': live, 'rows_equal': exact}


def measure(locate, scope):
    report, recipes = combined_target(TARGET, scope, 35)
    rooms = {room: entry_room(room, locate(donor), locate(native), tags)
             for room, (donor, native, tags) in ROOMS.items()}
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
