#!/usr/bin/env python3
"""Run a reference/native parity triage for one world.

For each room in the world, the tool runs the existing survey script on both
hosts when the captures are missing, then compares the matched dumps:

- game mode, level, player position and lives,
- the sprite status and number arrays,
- the framebuffer on a 5-bit grid.

A large disagreement marks a candidate recomp defect. Equal samples mark
parity only for the sampled scene.
"""
import argparse
import json
import subprocess
from pathlib import Path

from recipe_checks import require, write_report
from survey_capture import capture, capture_dir, fresh_name, sample_bytes, verify_capture

ROOT = Path(__file__).resolve().parents[1]
PROBE_DIR = ROOT / 'local/probes/demo11-course-survey'


def load(path):
    return json.loads(Path(path).read_text())


def scene(directory, tag):
    wram = sample_bytes(directory, tag, 'wram.bin')
    info = load(directory / (tag + '.info.json'))
    framebuffer = sample_bytes(directory, tag, 'fb.bgrx')
    return {
        'frame': info['frame'],
        'mode': wram[0x100],
        'translevel': wram[0x13bf],
        'level': int.from_bytes(wram[0x10B:0x10D], 'little'),
        'player_x': int.from_bytes(wram[0x94:0x96], 'little'),
        'player_y': int.from_bytes(wram[0x96:0x98], 'little'),
        'lives': wram[0xDBE],
        'sprite_status': wram[0x14C8:0x14D4].hex(),
        'sprite_numbers': wram[0x161A:0x1626].hex(),
        'wram': wram,
        'framebuffer': framebuffer,
    }


def compare(left, right):
    result = {'frame_equal': left['frame'] == right['frame'],
              'mode': (left['mode'], right['mode']),
              'level': (left['level'], right['level']),
              'player': ((left['player_x'], left['player_y']),
                         (right['player_x'], right['player_y'])),
              'lives': (left['lives'], right['lives']),
              'sprite_status_equal': left['sprite_status'] == right['sprite_status'],
              'sprite_numbers_equal': left['sprite_numbers'] == right['sprite_numbers'],
              'wram_different_bytes': sum(a != b for a, b in zip(left['wram'], right['wram']))}
    width, height = 256, 224
    expected = width * height * 4
    left_fb, right_fb = left['framebuffer'], right['framebuffer']
    require(len(left_fb) == len(right_fb) == expected, 'unexpected framebuffer size')
    exact = 0
    small = 0
    mid = 0
    large = 0
    for i in range(0, expected, 4):
        delta = 0
        for k in range(3):
            difference = abs(left_fb[i + k] - right_fb[i + k])
            if difference > delta:
                delta = difference
        if delta == 0:
            exact += 1
        elif delta <= 16:
            small += 1
        elif delta <= 64:
            mid += 1
        else:
            large += 1
    result['rgb5_different_pixels'] = sum(
        any(left_fb[i + k] >> 3 != right_fb[i + k] >> 3 for k in range(3))
        for i in range(0, expected, 4))
    result['delta_histogram'] = {'exact': exact, 'small': small, 'mid': mid, 'large': large}
    return result


def classify(tag, rows):
    state = rows['entry240']
    mismatches = []
    if not state['frame_equal']:
        mismatches.append('frame')
    if state['mode'][0] != state['mode'][1]:
        mismatches.append('mode')
    if state['level'][0] != state['level'][1]:
        mismatches.append('level')
    if abs(state['player'][0][0] - state['player'][1][0]) > 8 or abs(state['player'][0][1] - state['player'][1][1]) > 8:
        mismatches.append('player')
    if state['lives'][0] != state['lives'][1]:
        mismatches.append('lives')
    if not state['sprite_status_equal']:
        mismatches.append('sprite-status')
    if not state['sprite_numbers_equal']:
        mismatches.append('sprite-numbers')
    if state['rgb5_different_pixels'] > 500:
        mismatches.append('framebuffer')
    return mismatches


def world_capture(host, target, script, name, force):
    directory = capture_dir(name)
    if directory.exists() and not force:
        try:
            verify_capture(directory, host, target, script)
            for tag in ('entry240', 'entry600'):
                scene(directory, tag)
            return directory
        except (OSError, KeyError, TypeError, ValueError) as error:
            print(f'Preserving unusable {name} and retrying in a fresh directory: {error}')
    if force or directory.exists() or directory.is_symlink():
        name = fresh_name(name)
    return capture(host, target, script, name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--world', required=True)
    parser.add_argument('--target', default='demo11-fix-batch-p')
    parser.add_argument('--force', action='store_true')
    args = parser.parse_args()

    world_map = load(ROOT / 'config/world-map.json')['worlds']
    if args.world not in world_map:
        raise SystemExit('unknown world')
    world = world_map[args.world]
    index = load(ROOT / 'config/demo11-level-index.json')['entries']
    by_level = {}
    for entry in index:
        by_level.setdefault(entry['level'], []).append(entry)

    report = {'world': args.world, 'name': world['name'], 'target': args.target, 'rooms': {}}
    for room_hex in world['rooms']:
        entries = by_level.get(room_hex, [])
        if not entries:
            report['rooms'][room_hex] = {'status': 'no-entry'}
            continue
        translevel = entries[0]['translevel']
        script = PROBE_DIR / ('course-%s.script' % translevel)
        if not script.exists():
            report['rooms'][room_hex] = {'status': 'no-script', 'translevel': translevel}
            continue
        captures = {}
        try:
            for host in ('reference', 'native'):
                name = f'world-{args.world}-{translevel}-{host}'
                captures[host] = world_capture(host, args.target, script, name, args.force)
        except (OSError, KeyError, ValueError, TypeError, subprocess.SubprocessError) as error:
            report['rooms'][room_hex] = {'status': 'capture-failed', 'translevel': translevel,
                                         'error': str(error)}
            continue
        rows = {}
        try:
            for tag in ('entry240', 'entry600'):
                left = scene(captures['reference'], tag)
                right = scene(captures['native'], tag)
                for state in (left, right):
                    require(state['mode'] == 0x14, f'{tag} outside gameplay, mode {state["mode"]:02X}')
                    require(state['translevel'] == int(translevel, 16),
                            f'{tag} reached translevel {state["translevel"]:03X} instead of {translevel}')
                rows[tag] = compare(left, right)
        except (OSError, ValueError, KeyError) as error:
            report['rooms'][room_hex] = {'status': 'invalid-sample', 'translevel': translevel,
                                         'error': str(error)[:120]}
            continue
        mismatches = classify(translevel, rows)
        report['rooms'][room_hex] = {
            'status': 'divergence' if mismatches else 'parity',
            'translevel': translevel,
            'captures': {host: path.name for host, path in captures.items()},
            'entry240': rows['entry240'],
            'entry600': rows['entry600'],
            'mismatches': mismatches,
        }

    output = ROOT / 'local/reports' / ('world-parity-%s.json' % args.world)
    if output.exists() or output.is_symlink():
        output = output.with_name(fresh_name(output.stem) + '.json')
    write_report(output, report)
    for room_hex, row in report['rooms'].items():
        if row['status'] == 'parity':
            print(' room', room_hex, 'parity', 'translevel', row['translevel'])
        else:
            print(' room', room_hex, row['status'], row.get('translevel'),
                  row.get('mismatches', ''), 'fb5', row.get('entry240', {}).get('rgb5_different_pixels'))
    print('report:', output.relative_to(ROOT))


if __name__ == '__main__':
    main()
