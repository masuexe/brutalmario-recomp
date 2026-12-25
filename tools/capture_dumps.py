"""Compare native control and candidate dumps against the tracked input script."""
import json
import re

from recipe_checks import require
from restore_star_world_1 import sha

ROUTES = (
    ('star1', 'recomp/inputs/demo11-star1-entry.script', ('s0', 's1', 's2'), 0x005),
    ('boss', 'recomp/inputs/demo11-hp-boss-bc.script', ('active', 'later'), 0x0BC),
)
PRESERVED_ROUTES = (
    *((name, script) for name, script, _, _ in ROUTES),
    ('lifts', 'recomp/inputs/native-sprite9e-room146.script'),
    *((room, f'recomp/inputs/seven-child-existing-{room}.script')
      for room in ('0d8', '0e2', '0e3', '0e4')),
)
SIZES = {'wram.bin': 0x20000, 'vram.bin': 0x10000, 'cgram.bin': 512,
         'oam.bin': 544, 'sram.bin': 32768, 'fb.bgrx': 256 * 224 * 4}
SUFFIXES = {**SIZES, 'apu.tsv': None, 'ppuw.tsv': None, 'regs.json': None, 'dma.tsv': None}


def read(path):
    return json.loads(path.read_text())


def body(directory, tag):
    data = (directory / (tag+'.wram.bin')).read_bytes()
    require(len(data) == 0x20000, 'WRAM size differs')
    require(len((directory / (tag+'.vram.bin')).read_bytes()) == 0x10000, 'VRAM size differs')
    return data


def room(data):
    return int.from_bytes(data[0x10b:0x10d], 'little')


def dump_tags(script):
    tags = []
    for line in script.decode().splitlines():
        parts = line.partition('#')[0].split()
        if parts and parts[0] == 'dump':
            require(len(parts) == 2 and re.fullmatch(r'[\w.-]+', parts[1]), 'invalid dump command')
            tags.append(parts[1])
    require(tags and len(tags) == len(set(tags)), 'script requires distinct dump names')
    return tags


def checked_tags(script, *directories):
    """Validate membership on disk and return the scripted execution order."""
    tags = dump_tags(script)
    expected = set(tags)
    for directory in directories:
        actual = {p.name.removesuffix('.wram.bin') for p in directory.glob('*.wram.bin')}
        if actual != expected:
            missing = sorted(expected - actual)
            extra = sorted(actual - expected)
            raise ValueError(f'{directory} dump set differs, missing {missing}, extra {extra}')
    return tags


def compare_dumps(old, new, script):
    comparisons = []
    for tag in sorted(checked_tags(script, old, new)):
        for suffix, size in SUFFIXES.items():
            filename = f'{tag}.{suffix}'
            left = (old / filename).read_bytes()
            right = (new / filename).read_bytes()
            require(left and left == right and (size is None or len(left) == size),
                    f'dump mismatch or invalid size at {old / filename} and {new / filename}')
            comparisons.append({'file': filename, 'size': len(left), 'sha256': sha(left)})
    return comparisons


def unchanged_route(route, old, new, script):
    return [{'route': route, 'file': row['file'], 'sha256': row['sha256']}
            for row in compare_dumps(old, new, script)]
