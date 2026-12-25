#!/usr/bin/env python3
"""Assert room 191 transparent patterns and unchanged actor/room190 behavior."""

import argparse
import json
from pathlib import Path
from corridor_checks import VIDEO, compare, dump
from recipe_checks import require, write_report
from restore_star_world_1 import lz2, graphics_pointer, sha

ROOT = Path(__file__).resolve().parents[1]


def qualify(restore_orb=False):
    revision = 'r6' if restore_orb else 'r5'
    base = ROOT / 'local/captures/takeover-r3-191'
    native = ROOT / f'local/captures/invisible-{revision}-191'
    interp = ROOT / f'local/captures/invisible-{revision}-191-interp'
    rom = (ROOT / f'local/restoration/demo11-native-product-{revision}/rom.sfc').read_bytes()
    cfg = json.loads((ROOT / f'config/restorations/demo11-native-product-{revision}.json').read_text())
    require(sha(rom) == cfg['output']['sha256'], 'recipient ROM differs')
    source = 'corridor-orb-v2' if restore_orb else 'corridor-invisible-v1'
    pack = (ROOT / f'local/native-modules/{source}/corridor-invisible.bin').read_bytes()
    data = bytearray(rom)
    data[0x280000 : 0x280000 + len(pack)] = pack
    for gfx in (0xFF9,) if restore_orb else (0xFF9, 0xFFA):
        decoded, _ = lz2(data, graphics_pointer(rom, gfx))
        require(len(decoded) == 4096, 'decoded size differs')
    for tag in ('w1', 'w2', 'w3', 'w4', 'w5'):
        a = dump(base, tag, 'wram.bin')
        b = dump(native, tag, 'wram.bin')
        require(b[0x100] == 0x14 and b[0x10B:0x10D] == bytes.fromhex('9101'), 'missed room 191')
        require(b[0x14CF] == 8 and b[0x1ABA5] == 0xA9, 'orb actor remains active')
        require(a[0x96:0x98] == b[0x96:0x98], 'vertical position changed')
        require(
            abs(int.from_bytes(a[0x94:0x96], 'little') - int.from_bytes(b[0x94:0x96], 'little')) <= 2,
            'horizontal position changed',
        )
        for lo, hi in [(0x9E, 0xAA), (0xD8, 0xF0), (0x14C8, 0x14E0), (0x1AB9E, 0x1ABAA)]:
            require(a[lo:hi] == b[lo:hi], (tag, hex(lo)))
        require(
            dump(base, tag, 'oam.bin')[444:448] == dump(native, tag, 'oam.bin')[444:448],
            f'{tag} orb OAM changed',
        )
        compare(base, native, (tag,), ('cgram.bin',))
        compare(native, interp, (tag,), VIDEO)
        v = dump(native, tag, 'vram.bin')
        for tile in [0xA4, 0xA5, 0xA6, 0xA7, 0xB4, 0xB5, 0xB6, 0xB7]:
            require(not any(v[tile * 32 : (tile + 1) * 32]), 'foreground tile is visible')
        if restore_orb:
            original, _ = lz2(rom, graphics_pointer(rom, 5))
            require(v[0xF000:0x10000] == original, 'restore entire original SP4 including orb')
        else:
            for tile in [0xC, 0xD, 0x1C, 0x1D]:
                require(
                    not any(v[0xF000 + tile * 32 : 0xF000 + (tile + 1) * 32]),
                    'control marker is visible',
                )
    # First sample: both unwanted foreground rectangles remain transparent.
    f = (native / 'w1.fb.bgrx').read_bytes()
    sky = f[:3]
    for x0, y0, x1, y1 in [(192, 96, 208, 128), (176, 176, 192, 191)]:
        for y in range(y0, y1):
            for x in range(x0, x1):
                require(f[(y * 256 + x) * 4 : (y * 256 + x) * 4 + 3] == sky, (x, y))
    if restore_orb:
        visible = sum(
            f[(y * 256 + x) * 4 : (y * 256 + x) * 4 + 3] != sky
            for y in range(176, 191)
            for x in range(192, 208)
        )
        require(visible > 32, 'orb must remain visible')
        old = dump(ROOT / 'local/captures/invisible-r5-191', 'w1', 'fb.bgrx')
        old_visible = sum(
            old[(y * 256 + x) * 4 : (y * 256 + x) * 4 + 3] != old[:3]
            for y in range(176, 191)
            for x in range(192, 208)
        )
        require(old_visible <= 32, 'negative control must expose the r5 missing orb')
        require(
            dump(ROOT / 'local/captures/invisible-r5-191', 'w1', 'vram.bin')[0xF000:0x10000]
            != original,
            'r5 negative control has original SP4',
        )
    # Room 190 is unchanged, including the accepted smooth background.
    compare(
        ROOT / 'local/captures/takeover-r3-190',
        ROOT / f'local/captures/invisible-{revision}-190',
        ('q1',),
    )
    identities = {}
    for directory in (
        base,
        native,
        interp,
        ROOT / f'local/captures/invisible-{revision}-190',
        ROOT / 'local/captures/takeover-r3-190',
    ):
        receipt = json.loads((directory / 'receipt.json').read_text())
        if directory in (native, interp, ROOT / f'local/captures/invisible-{revision}-190'):
            require(receipt['rom_sha256'] == sha(rom), 'capture ROM differs')
        identities[str(directory.relative_to(ROOT))] = receipt
    if restore_orb:
        identities['local/captures/invisible-r5-191'] = json.loads(
            (ROOT / 'local/captures/invisible-r5-191/receipt.json').read_text()
        )
    return dict(
        rom_sha256=sha(rom),
        pack_sha256=sha(pack),
        room191_samples=5,
        room190_equal_files=5,
        orb_visible_pixels=visible if restore_orb else None,
        r5_negative_control_pixels=old_visible if restore_orb else None,
        identities=identities,
        scope='User-directed room-local visual adaptation; assisted pipe entry and movement, not a course clear.',
    )


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--restore-orb', action='store_true')
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    revision = 'r6' if args.restore_orb else 'r5'
    out = args.output or ROOT / f'local/reports/corridor-invisible-{revision}.json'
    write_report(out, qualify(args.restore_orb))
    print(out)
