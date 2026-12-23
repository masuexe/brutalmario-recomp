#!/usr/bin/env python3
"""Qualify the sprite 95 gap entry against the 7hero donor.

The tool verifies the target identities, the installed record, the module
receipt and the entry actor set. It compares the room 16B actor slots, sprite
ids, custom ids and X positions. It does not claim movement or a course pass.
"""
from capture_fixtures import capture_dir
from sprite_gap_checks import actors, module_view, require, run, single_target, wram

TARGET = 'demo11-native-sprite95'
DONOR_CAPTURE = 'type3-room16b-7hero-v1'
NATIVE_CAPTURE = 'sprite95-16b-matched-native-v1'
SLOT = 0x95
PHASE_FRAMES = range(152, 200, 2)
ROOMS = {
    '16B': (DONOR_CAPTURE, NATIVE_CAPTURE),
    '16C': ('sprite95-16c-donor-v1', 'sprite95-16c-native-v1'),
    '16D': ('sprite95-16d-donor-v1', 'sprite95-16d-native-v1'),
    '16F': ('sprite95-16f-donor-v1', 'sprite95-16f-native-v1'),
    '172': ('sprite95-172-donor-v1', 'sprite95-172-native-v1'),
    '1CC': ('sprite95-1cc-donor-v1', 'sprite95-1cc-native-v1'),
}
WALK = ('sprite95-16b-walk-donor-v1', 'sprite95-16b-walk-native-v1')
PHASE = ('sprite95-16c-fine-donor-v1', 'sprite95-16c-fine-native-v1')


def entry_rows(directory, *, room=None):
    body = wram(directory, 'r1')
    if room is not None:
        require(int.from_bytes(body[0x10B:0x10D], 'little') == int(room, 16) and body[0x100] == 0x14,
                f'{directory} r1 expected active room {room}')
    # The original 95 report compares X only and serializes it before the custom ID.
    return [{k: row[k] for k in ('slot', 'sprite', 'x', 'custom')}
            for row in actors(body)]


def walk_state(directory, tag):
    body = wram(directory, tag)
    return body[0x100], int.from_bytes(body[0x10B:0x10D], 'little'), body[0x94] | (body[0x95] << 8)


def qualify(locate=capture_dir):
    report, recipe, receipt_sha = single_target(TARGET, __doc__, keep_low_bits=False)
    require(recipe['record']['raw'][4:8] == recipe['record']['native_raw'][4:8],
            'record property bytes changed')
    module_view(locate(NATIVE_CAPTURE), 'A3', threshold=0)
    rooms = {}
    for room, (donor_name, native_name) in ROOMS.items():
        donor_rows = entry_rows(locate(donor_name), room=room)
        native_rows = entry_rows(locate(native_name), room=room)
        if room == '16B':
            require(donor_rows == native_rows, 'entry actor sets differ')
            native_actors = native_rows
        donor_slot = [row for row in donor_rows if row['custom'] == SLOT]
        native_slot = [row for row in native_rows if row['custom'] == SLOT]
        require(native_slot and len(native_slot) == len(donor_slot),
                f'room {room} missing or mismatched slot 95 actors')
        rooms[room] = {'donor_capture': donor_name, 'native_capture': native_name,
                       'donor_slot_rows': donor_slot, 'native_slot_rows': native_slot,
                       'slot_rows_equal': donor_slot == native_slot,
                       'whole_row_equal': donor_rows == native_rows}
    walk_core = []
    for index in range(9):
        donor, native = (walk_state(locate(directory), f'w{index}') for directory in WALK)
        require(donor == native and native[1] == 0x16B, f'walk state differs at w{index}')
        walk_core.append({'sample': index, 'mode': native[0], 'room': native[1], 'player_x': native[2]})
    phase = phase_report(locate)
    # The independent r1 run samples the next two-frame step after f198.
    for side in ('donor', 'native'):
        moving = next((row for row in rooms['16C'][side + '_slot_rows'] if row['slot'] == 8), None)
        expected_x = 191 + (200 - phase['mode_onset_' + side]) * phase['actor_pixels_per_frame']
        require(moving and moving['sprite'] == 0x36 and moving['x'] == expected_x,
                f'room 16C {side} entry differs from the fine trajectory')
    return {**report, 'module_receipt_sha256': receipt_sha,
            'donor_capture': DONOR_CAPTURE, 'native_capture': NATIVE_CAPTURE,
            'actor_count': len(native_actors),
            'actors': native_actors,
            'rooms': rooms,
            'walk_samples': walk_core,
            'load_phase': phase,
            'module_view': 'A3',
            'limits': ['Entry parity only. A course pass and a clear are not qualified.',
                       'The room 16C three-pixel offset equals the six-frame load-phase',
                       'gap times the actor speed, so the module matches the donor.',
                       'Rooms 16D and 172 hold differences in other custom slots',
                       '(34 and a standard sprite), which the review does not cover.',
                       'The walk fixture drops both hosts to mode 0x0B and then to',
                       'mode 0x0E at player X 94, so the drop is shared behavior.']}


def phase_series(directory):
    """Require every sample of the moving slot 95 actor in room 16C."""
    result = {}
    for frame in PHASE_FRAMES:
        tag = f'f{frame}'
        body = wram(directory, tag)
        require(int.from_bytes(body[0x10B:0x10D], 'little') == 0x16C and body[0x100] in (0x13, 0x14),
                f'{directory} {tag} wrong room or mode')
        actor = next((row for row in actors(body) if row['slot'] == 8), None)
        require(actor and actor['custom'] == SLOT and actor['sprite'] == 0x36,
                f'{directory} {tag} missing slot 95 actor in position 8')
        result[frame] = body[0x100], actor['x']
    return result


def motion(directory):
    series = phase_series(directory)
    onset = next((f for f, (mode, _) in series.items() if mode == 0x14), None)
    require(onset is not None and onset + PHASE_FRAMES.step in series,
            f'{directory} insufficient active samples')
    start = onset + PHASE_FRAMES.step
    # At the first active sample X is still 191. Every later step moves left.
    speed = (series[start][1] - 191) / PHASE_FRAMES.step
    require(speed < 0, f'{directory} f{start} actor did not move left')
    for frame, (mode, x) in series.items():
        require(mode == (0x13 if frame < onset else 0x14)
                and x == 191 + max(0, frame - onset) * speed,
                f'{directory} f{frame} unexpected load phase or actor position')
    return onset, start, speed, series[PHASE_FRAMES[-1]][1]


def phase_report(locate=capture_dir):
    """Show that the room 16C offset equals the load-phase distance."""
    donor_onset, donor_start, donor_slope, donor_x = motion(locate(PHASE[0]))
    native_onset, native_start, native_slope, native_x = motion(locate(PHASE[1]))
    require(donor_slope == native_slope, 'the slot 95 actor speed differs')
    gap = donor_start - native_start
    predicted = abs(donor_slope) * gap
    observed = donor_x - native_x
    require(predicted == observed, 'the room 16C offset is not explained by the load phase')
    return {'donor_capture': PHASE[0], 'native_capture': PHASE[1],
            'mode_onset_donor': donor_onset, 'mode_onset_native': native_onset,
            'first_move_donor': donor_start, 'first_move_native': native_start,
            'frame_gap': gap, 'actor_pixels_per_frame': donor_slope,
            'predicted_offset': predicted, 'sample_frame': PHASE_FRAMES[-1],
            'observed_offset': observed}


if __name__ == '__main__':
    run(qualify, __doc__, 'native-sprite95-final.json')
