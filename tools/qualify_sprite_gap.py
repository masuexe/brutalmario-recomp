#!/usr/bin/env python3
"""Qualify the sprite 95 gap entry against the 7hero donor.

The tool verifies the target identities, the installed record, the module
receipt and the entry actor set. It compares the room 16B actor slots, sprite
ids, custom ids and X positions. It does not claim movement or a course pass.
"""
from capture_fixtures import capture_dir
from sprite_gap_checks import actors, require, run, single_target, wram

TARGET = 'demo11-native-sprite95'
DONOR_CAPTURE = 'type3-room16b-7hero-v1'
NATIVE_CAPTURE = 'sprite95-16b-matched-native-v1'
SLOT = 0x95
ROOMS = {
    '16B': ('type3-room16b-7hero-v1', 'sprite95-16b-matched-native-v1'),
    '16C': ('sprite95-16c-donor-v1', 'sprite95-16c-native-v1'),
    '16D': ('sprite95-16d-donor-v1', 'sprite95-16d-native-v1'),
    '16F': ('sprite95-16f-donor-v1', 'sprite95-16f-native-v1'),
    '172': ('sprite95-172-donor-v1', 'sprite95-172-native-v1'),
    '1CC': ('sprite95-1cc-donor-v1', 'sprite95-1cc-native-v1'),
}
WALK = ('sprite95-16b-walk-donor-v1', 'sprite95-16b-walk-native-v1')
PHASE = ('sprite95-16c-fine-donor-v1', 'sprite95-16c-fine-native-v1')


def entry_rows(directory):
    # The original 95 report compares X only and serializes it before the custom ID.
    return [{k: row[k] for k in ('slot', 'sprite', 'x', 'custom')}
            for row in actors(wram(directory, 'r1'))]


def walk_state(directory, tag):
    body = wram(directory, tag)
    return body[0x100], int.from_bytes(body[0x10B:0x10D], 'little'), body[0x94] | (body[0x95] << 8)


def qualify():
    report, recipe, receipt_sha = single_target(TARGET, __doc__, keep_low_bits=False)
    require(recipe['record']['raw'][4:8] == recipe['record']['native_raw'][4:8],
            'record property bytes changed')
    donor_actors, native_actors = entry_rows(DONOR_CAPTURE), entry_rows(NATIVE_CAPTURE)
    require(donor_actors == native_actors, 'entry actor sets differ')
    require(any(row['custom'] == SLOT for row in native_actors),
            'the installed slot does not appear at entry')
    run_log = (capture_dir(NATIVE_CAPTURE) / 'run.log').read_text()
    require('bank=A3' in run_log, 'the A3 module view did not report')
    rooms = {}
    for room, (donor_name, native_name) in ROOMS.items():
        donor_rows, native_rows = entry_rows(donor_name), entry_rows(native_name)
        donor_slot = [row for row in donor_rows if row['custom'] == SLOT]
        native_slot = [row for row in native_rows if row['custom'] == SLOT]
        require(len(native_slot) == len(donor_slot),
                'slot 95 actor count differs: '+room)
        rooms[room] = {'donor_capture': donor_name, 'native_capture': native_name,
                       'donor_slot_rows': donor_slot, 'native_slot_rows': native_slot,
                       'slot_rows_equal': donor_slot == native_slot,
                       'whole_row_equal': donor_rows == native_rows}
    walk_core = []
    for index in range(9):
        donor, native = (walk_state(directory, f'w{index}') for directory in WALK)
        require(donor == native, f'walk state differs at sample {index}')
        walk_core.append({'sample': index, 'mode': native[0], 'room': native[1], 'player_x': native[2]})
    phase = phase_report()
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
    """Read the slot 95 actor X and the mode at each fine sample."""
    result = {}
    for index in range(24):
        frame = 152+index*2
        body = wram(directory, f'f{frame}', optional=True)
        if body is None:
            continue
        rows = {}
        for slot in range(12):
            if body[0x14C8+slot] and body[0x1AB9E+slot] == SLOT:
                rows[slot] = body[0xE4+slot] | (body[0x14E0+slot] << 8)
        result[frame] = (body[0x100], rows.get(8))
    return result


def phase_report():
    """Show that the room 16C offset equals the load-phase distance."""
    donor = phase_series(PHASE[0])
    native = phase_series(PHASE[1])
    require(donor and native, 'missing the room 16C phase captures')
    onset = lambda series: min(frame for frame, (mode, _) in series.items() if mode == 0x14)
    moved = lambda series: min(frame for frame, (_, x) in series.items()
                               if x is not None and x != 191)
    def slope(series, start):
        frames = sorted(frame for frame, (_, x) in series.items()
                        if x is not None and frame >= start)
        return ((series[frames[-1]][1]-series[frames[0]][1]) / (frames[-1]-frames[0]))
    donor_start, native_start = moved(donor), moved(native)
    donor_slope, native_slope = slope(donor, donor_start), slope(native, native_start)
    require(donor_slope == native_slope, 'the slot 95 actor speed differs')
    gap = donor_start-native_start
    predicted = abs(donor_slope)*gap
    sample = max(frame for frame in donor if frame in native)
    observed = donor[sample][1]-native[sample][1]
    require(abs(predicted-observed) < 1,
            'the room 16C offset is not explained by the load phase')
    return {'donor_capture': PHASE[0], 'native_capture': PHASE[1],
            'mode_onset_donor': onset(donor), 'mode_onset_native': onset(native),
            'first_move_donor': donor_start, 'first_move_native': native_start,
            'frame_gap': gap, 'actor_pixels_per_frame': donor_slope,
            'predicted_offset': predicted, 'sample_frame': sample,
            'observed_offset': observed}


if __name__ == '__main__':
    run(qualify, __doc__, 'native-sprite95-final.json')
