"""Shared checks for historical native sprite gap reports."""
import argparse
import json
import re
from pathlib import Path

from capture_fixtures import capture_dir
from prepare_rom import verify
from restore_star_world_1 import sha

ROOT = Path(__file__).resolve().parents[1]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read(path):
    return json.loads(path.read_text())


def run(qualify, description, filename, *, show_rooms=False):
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument('--output', type=Path, default=ROOT / 'local/reports' / filename)
    output = parser.parse_args().output
    report = qualify()
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2) + '\n')
    print(output, sha(output.read_bytes()))
    if show_rooms:
        print('exact rooms', report['exact_rooms'])


def check_target(target, scope):
    cfg = read(ROOT / 'config/restorations' / (target + '.json'))
    build = read(ROOT / 'local/build' / target / 'm1-build.json')
    rom = (ROOT / 'local/restoration' / target / 'rom.sfc').read_bytes()
    verify(rom, cfg['output'], target + ' target ROM')
    require(build['rom_sha256'] == cfg['output']['sha256'], 'build receipt ROM differs')
    report = {'scope': scope.strip(), 'target': target, 'rom_sha256': cfg['output']['sha256'],
              'binary_sha256': build['binary_sha256']}
    return cfg['native_sprite_gap'], rom, report


def check_record(rom, recipe, *, keep_low_bits=True):
    record = bytes.fromhex(recipe['record']['native_raw'])
    offset = recipe['unapplied_rom_patches'][0]['offset']
    require(rom[offset:offset + len(record)] == record,
            'installed record differs for slot ' + recipe['record']['slot'])
    if keep_low_bits:
        code = recipe['code']
        require((int(code['native_address'], 16) & 0xffff) == (int(code['source_address'], 16) & 0xffff),
                'module move does not keep the low 16 address bits')
    return offset


def single_target(target, scope, *, keep_low_bits=True):
    cfg, rom, report = check_target(target, scope)
    recipe = read(ROOT / cfg['manifest'])
    offset = check_record(rom, recipe, keep_low_bits=keep_low_bits)
    receipt = (ROOT / 'local/native-modules' / (target + '-final') / 'preparation-receipt.json').read_bytes()
    require(json.loads(receipt)['adapted_code_sha256'] == recipe['code']['adapted_sha256'],
            'module receipt code differs')
    report.update(installed_record=recipe['record']['native_raw'], install_offset=offset)
    if keep_low_bits:
        report['native_address'] = recipe['code']['native_address']
    return report, recipe, sha(receipt)


def combined_target(target, scope, count):
    cfg, rom, report = check_target(target, scope)
    recipes = [read(ROOT / path) for path in cfg['manifests']]
    require(len(recipes) == count, f'the target must carry {count} records')
    for recipe in recipes:
        check_record(rom, recipe)
    banks = {int(recipe['code']['native_address'], 16) >> 16 for recipe in recipes}
    require(len(banks) == count, 'the recipes share a code bank')
    manifest = read(ROOT / 'local/restoration' / target / 'input-manifest.json')
    require(len(manifest['module_receipt_sha256']) == count,
            f'the input manifest must hold {count} module receipts')
    return report, recipes


def module_views(directory):
    log = (capture_dir(directory) / 'run.log').read_text()
    require('BRK' not in log, 'the target reached BRK')
    counters = {}
    for line in log.splitlines():
        if line.startswith('[native-seven] bank='):
            parts = line.split()
            counters[parts[1]] = {'resolutions': int(parts[2].split('=')[1]),
                                  'page_instructions': int(parts[3].split('=')[1])}
    return counters


def module_view(directory, bank, threshold=10000):
    view = module_views(directory).get('bank=' + bank)
    require(view and view['page_instructions'] > threshold, f'the {bank} module view did not run')
    return view


def wram(directory, tag, *, optional=False):
    path = capture_dir(directory) / f'{tag}.wram.bin'
    if optional and not path.is_file():
        return None
    body = path.read_bytes()
    require(len(body) == 131072, f'{path} WRAM size differs')
    return body


def raw_rows(body):
    """Phase comparisons use the raw custom byte even without the custom flag."""
    return tuple((slot, body[0x9E + slot], body[0x1AB9E + slot],
                  body[0xE4 + slot] | (body[0x14E0 + slot] << 8),
                  body[0xD8 + slot] | (body[0x14D4 + slot] << 8))
                 for slot in range(12) if body[0x14C8 + slot])


def best_alignment(donor, native, offsets, *, prefer_nearest):
    """The one-frame scan keeps the first tie. The two-frame scan prefers zero."""
    best = None
    for offset in offsets:
        checked = equal = 0
        for frame, value in donor.items():
            other = native.get(frame + offset)
            if other is not None:
                checked += 1
                equal += value == other
        if not checked:
            continue
        if (best is None or equal > best[1]
                or (prefer_nearest and equal == best[1] and abs(offset) < abs(best[0]))):
            best = offset, equal, checked
    require(best is not None, 'no overlapping phase captures')
    return best


def actors(body):
    return [{'slot': slot, 'sprite': sprite,
             'custom': custom if body[0x1AB10 + slot] & 8 else None, 'x': x, 'y': y}
            for slot, sprite, custom, x, y in raw_rows(body)]


def customs(rows):
    return sorted({row['custom'] for row in rows if row['custom'] is not None})


def samples(donor_dir, native_dir, tags=('r1', 'r2', 'r3'), *, only_slot=None):
    result = {}
    for tag in tags:
        donor = actors(wram(donor_dir, tag))
        native = actors(wram(native_dir, tag))
        if only_slot is not None:
            donor = [row for row in donor if row['custom'] == only_slot]
            native = [row for row in native if row['custom'] == only_slot]
        require(donor and native, f'missing a sample for {native_dir} {tag}')
        result[tag] = {'donor': donor, 'native': native, 'rows_equal': donor == native}
    return result


def single_slot_samples(donor_dir, native_dir, slot):
    """Unlike filtered samples, reject any other actor on the native side."""
    result = samples(donor_dir, native_dir)
    for tag, sample in result.items():
        require(all(row['custom'] == slot for row in sample['native']),
                f'the target does not spawn only slot {slot:02X} actors in {tag}')
    return result


def check_y_gap(samples, limit):
    for tag, sample in samples.items():
        donor, native = sample['donor'], sample['native']
        require(len(donor) == len(native), 'actor count differs in ' + tag)
        for left, right in zip(donor, native):
            require(all(left[k] == right[k] for k in ('slot', 'x', 'sprite', 'custom')),
                    'actor identity or X differs in ' + tag)
            require(abs(left['y'] - right['y']) <= limit, f'the Y gap exceeds {limit} pixels in {tag}')


def room_samples(donor_dir, native_dir, tags, *, include_modes=False, required_room=None):
    result = {}
    for tag in tags:
        donor = wram(donor_dir, tag, optional=True)
        native = wram(native_dir, tag, optional=True)
        if donor is None or native is None:
            missing = donor_dir if donor is None else native_dir
            require(required_room is None, f'room {required_room} missing {tag} in {missing}')
            result[tag] = {'rows_equal': None, 'note': 'capture absent'}
            continue
        if required_room is not None:
            for directory, body in ((donor_dir, donor), (native_dir, native)):
                require(int.from_bytes(body[0x10B:0x10D], 'little') == int(required_room, 16)
                        and body[0x100] in (0x13, 0x14),
                        f'room {required_room} {tag} wrong room or mode in {directory}')
        sample = {'donor': actors(donor), 'native': actors(native)}
        if include_modes:
            sample.update(donor_mode=donor[0x100], native_mode=native[0x100])
        sample['rows_equal'] = sample['donor'] == sample['native']
        result[tag] = sample
    return result


# The five- and eleven-record targets use the same donor samples.
ENTRY_ROOMS = {
    '12D': 'sprite10-12d-donor-v2',
    '155': 'sprite12-155-donor-v1',
    '156': 'sprite11-156-donor-v1',
    '157': 'sprite10-157-donor-v2',
    '158': 'sprite11-158-donor-v1',
    '159': 'sprite12-159-donor-v1',
    '15B': 'sprite10-15B-donor-v2',
    '15C': 'sprite10-15C-donor-v2',
}


def entry_frames(room):
    frames = (3783, 3933, 4083, 4224) if room == '155' else (3783, 3883, 3983)
    return {f'r{i}': frame for i, frame in enumerate(frames, 1)}


def entry_room(room, donor, native):
    expected = entry_frames(room)
    rows = room_samples(donor, native, expected, required_room=room)
    last = max(expected.values())
    for directory in (donor, native):
        log = (capture_dir(directory) / 'run.log').read_text()
        events = re.findall(r'^script f=(\d+) (?:dump (r\d+) (?:ok|fb=\d+x\d+ .*)|quit)$', log, re.M)
        require([(tag, int(frame)) for frame, tag in events] == [*expected.items(), ('', last)],
                f'room {room} entry frames or quit differ in {directory}')
    exact = sum(sample['rows_equal'] for sample in rows.values())
    return {'samples': rows, 'checked': len(expected), 'exact': exact, 'rows_equal': exact == len(expected)}


def entry_report(target, scope, prefix, *, records, min_views, include_packs=False, locate=capture_dir):
    report, recipes = combined_target(target, scope, records)
    report['records'] = [{'slot': recipe['record']['slot'],
                          'resolved': recipe['record']['native_raw'],
                          'install_offset': recipe['unapplied_rom_patches'][0]['offset'],
                          'native_address': recipe['code']['native_address']}
                         for recipe in recipes]
    if include_packs:
        report['packs'] = records + 2
    rooms = {room: entry_room(room, locate(donor), locate(f'{prefix}-{room}-native-v1'))
             for room, donor in ENTRY_ROOMS.items()}
    counters = module_views(locate(f'{prefix}-155-native-v1'))
    require(len(counters) >= min_views, f'fewer than {min_views} module views ran')
    report.update(module_views=counters, rooms=rooms,
                  exact_rooms=sorted(room for room, entry in rooms.items() if entry['rows_equal']))
    return report
