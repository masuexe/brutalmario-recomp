#!/usr/bin/env python3
"""Check a suspect scene for frame or animation phase differences.

The tool runs the same dense-frame script on the reference and native hosts. It
then compares every native dump with every reference dump and reports the best
alignment. A small residual at a non-zero offset means a phase difference. A
large residual at every offset means a real rendering difference.
"""
import argparse
import json
import re
from pathlib import Path

from prepare_rom import write_new_or_verify
from recipe_checks import require, write_report
from survey_capture import capture, fresh_name, sample_bytes

ROOT = Path(__file__).resolve().parents[1]
PROBE_DIR = ROOT / 'local/probes/demo11-course-survey'


def scene(directory, tag):
    wram = sample_bytes(directory, tag, 'wram.bin')
    framebuffer = sample_bytes(directory, tag, 'fb.bgrx')
    return {'mode': wram[0x100], 'translevel': wram[0x13bf],
            'player': (int.from_bytes(wram[0x94:0x96], 'little'),
                       int.from_bytes(wram[0x96:0x98], 'little')),
            'framebuffer': framebuffer}


def rgb5_difference(left, right, width=256, height=224):
    expected = width * height * 4
    require(len(left) == len(right) == expected, 'unexpected framebuffer size')
    return sum(any(left[i + k] >> 3 != right[i + k] >> 3 for k in range(3))
               for i in range(0, expected, 4))


def dense_script(translevel, frames, step):
    source = (PROBE_DIR / ('course-%s.script' % translevel)).read_text()
    head, marker, _ = source.partition('dump entry240')
    require(marker, 'source script has no entry240 dump')
    body = head
    for index in range(frames):
        body += 'wait %d\ndump d%02d\n' % (step, index)
    return body + 'quit\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--translevel', required=True)
    parser.add_argument('--target', default='demo11-fix-batch-p')
    parser.add_argument('--frames', type=int, default=16)
    parser.add_argument('--step', type=int, default=20)
    args = parser.parse_args()

    if not re.fullmatch(r'[0-9a-fA-F]{3}', args.translevel) or int(args.translevel, 16) > 255:
        parser.error('use a three-digit translevel in 000-0FF')
    if args.frames < 1 or args.step < 1:
        parser.error('frames and step must be positive')
    args.translevel = args.translevel.upper()
    stem = fresh_name('phase-' + args.translevel)
    script_path = ROOT / 'local/probes' / (stem + '.script')
    write_new_or_verify(script_path, dense_script(args.translevel, args.frames, args.step).encode())

    captures = {}
    for host, suffix in (('reference', 'ref'), ('native', 'nat')):
        name = f'{stem}-{suffix}'
        captures[host] = capture(host, args.target, script_path, name)

    reference = [scene(captures['reference'], 'd%02d' % index) for index in range(args.frames)]
    native = [scene(captures['native'], 'd%02d' % index) for index in range(args.frames)]

    for host, states in (('reference', reference), ('native', native)):
        require(any(state['mode'] == 0x14 for state in states), f'{host} never reached gameplay')
        for state in states:
            if state['mode'] in (0x12, 0x14):
                require(state['translevel'] == int(args.translevel, 16),
                        f'{host} reached a different translevel {state["translevel"]:03X}')

    matrix = []
    best = None
    for i, left in enumerate(native):
        row = []
        for j, right in enumerate(reference):
            value = rgb5_difference(left['framebuffer'], right['framebuffer'])
            row.append(value)
            if best is None or value < best[0]:
                best = (value, i, j)
        matrix.append(row)

    same_state = all(native[index]['player'] == reference[index]['player'] for index in range(args.frames))

    def row_differences(left, right, width=256):
        rows = []
        for y in range(224):
            changed = 0
            for i in range(y * width * 4, (y + 1) * width * 4, 4):
                if any(left[i + k] >> 3 != right[i + k] >> 3 for k in range(3)):
                    changed += 1
            if changed:
                rows.append(y)
        return rows

    odd_rows = []
    for index in range(args.frames):
        if matrix[index][index] > 200:
            odd_rows.extend(row_differences(native[index]['framebuffer'],
                                            reference[index]['framebuffer']))
    zero_offset_ok = sum(1 for index in range(args.frames) if matrix[index][index] <= 200)
    if zero_offset_ok == args.frames:
        verdict = 'identical'
    elif best[0] < 200 and best[2] != best[1]:
        verdict = 'phase'
    elif odd_rows and max(odd_rows) < 8:
        verdict = 'top-lines'
    else:
        verdict = 'rendering'
    result = {
        'translevel': args.translevel,
        'target': args.target,
        'script': str(script_path.relative_to(ROOT)),
        'captures': {host: path.name for host, path in captures.items()},
        'frames': args.frames,
        'step': args.step,
        'best_residual_pixels': best[0],
        'best_native_frame': best[1],
        'best_reference_frame': best[2],
        'offset': best[2] - best[1],
        'player_state_equal_at_same_index': same_state,
        'zero_offset_residuals': [matrix[index][index] for index in range(args.frames)],
        'matrix': matrix,
        'verdict': verdict,
    }
    output = ROOT / 'local/reports' / (stem + '.json')
    write_report(output, result)
    print(json.dumps({key: result[key] for key in
                      ('translevel', 'best_residual_pixels', 'offset', 'verdict',
                       'player_state_equal_at_same_index')}, indent=2))
    print('report:', output.relative_to(ROOT))


if __name__ == '__main__':
    main()
