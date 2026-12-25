"""Check room 192 foreground adaptation and unchanged accepted rooms."""
from pathlib import Path

from capture_dumps import read
from corridor_checks import VIDEO, capture_receipt, compare, dump, run
from prepare_corridor_192 import R6_SHA, RECORD_SIZE, ROOM_191, ROOM_192
from recipe_checks import require
from restore_star_world_1 import sha, lz2, graphics_pointer

ROOT = Path(__file__).resolve().parents[1]
WALK = ('w1', 'w2', 'w3', 'w4', 'w5')


def qualify():
    rom = (ROOT / 'local/restoration/demo11-native-product-r7/rom.sfc').read_bytes()
    base = (ROOT / 'local/restoration/demo11-native-product-r6/rom.sfc').read_bytes()
    require(sha(base) == R6_SHA, 'r6 parent ROM differs')
    expected = bytearray(base)
    expected[ROOM_192:ROOM_192 + RECORD_SIZE] = base[ROOM_191:ROOM_191 + RECORD_SIZE]
    require(rom == expected, 'unexpected r7 graphics patch')
    cfg = read(ROOT / 'config/restorations/demo11-native-product-r7.json')
    require(sha(rom) == cfg['output']['sha256'], 'r7 ROM differs')

    captures = ROOT / 'local/captures'
    native = captures / 'corridor-r7-192'
    interp = captures / 'corridor-r7-192-interp'
    original, _ = lz2(rom, graphics_pointer(rom, 5))
    compare(native, interp, WALK, VIDEO)
    for tag in WALK:
        ram = dump(native, tag, 'wram.bin')
        require(ram[0x100] == 0x14 and ram[0x10b:0x10d] == bytes.fromhex('9201'),
                f'{tag} missed room 192')
        old = dump(captures / 'corridor-r6-192', tag, 'wram.bin')
        for lo, hi in ((0x14c8, 0x14e0), (0xe4, 0xf0), (0xd8, 0xe4), (0x1ab9e, 0x1abaa)):
            require(ram[lo:hi] == old[lo:hi], f'{tag} sprite data changed at {lo:X}')
        vram = dump(native, tag, 'vram.bin')
        for tile in (0xa4, 0xa5, 0xa6, 0xa7, 0xb4, 0xb5, 0xb6, 0xb7):
            require(not any(vram[tile*32:(tile+1)*32]), f'{tag} tile {tile:X} is visible')
        require(vram[0xf000:] == original, f'{tag} SP4 changed')

    count = compare(captures / 'invisible-r6-191', captures / 'corridor-r7-191', WALK)
    count += compare(captures / 'invisible-r6-190', captures / 'corridor-r7-190', ('q1',))
    identities = {}
    for directory in (native, interp, captures / 'corridor-r7-191', captures / 'corridor-r7-190',
                      captures / 'corridor-r6-192'):
        revision = 6 if directory.name == 'corridor-r6-192' else 7
        receipt, _ = capture_receipt(directory, revision, interpreter=directory == interp)
        identities[directory.name] = receipt
    return dict(rom_sha256=sha(rom), identities=identities, room192_samples=len(WALK),
                unchanged_files=count, scope='Assisted pipe entry/movement; graphics qualification only.')


if __name__ == '__main__':
    run(qualify, ROOT / 'local/reports/corridor-192-r7.json')
