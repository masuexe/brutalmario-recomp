"""Qualify the room 151 tidal-wave graphics restoration (demo11-native-product-r8)."""
import json
from pathlib import Path
from recipe_checks import require
from corridor_checks import capture_tags, compare, dump, run, unchanged
from restore_star_world_1 import graphics_pointer, lz2, pointer_offset, sha

ROOT = Path(__file__).resolve().parents[1]
GFX = 0x27D
MAZO = ROOT / 'local/content-versions/mazo/rom.sfc'
R7 = 'e18964c5b90e53eba2836f293dbb209ee4118af7649b1e7ecc6882a5892fe8b1'
R8 = '4a45955c65c30495940b69fbd4675ed41574e3ae37c4471ecc80c32adf2bd55f'


def decoded_gfx(rom, gid):
    return lz2(rom, graphics_pointer(rom, gid), limit=0x10000)[0]


def qualify():
    r7 = (ROOT / 'local/restoration/demo11-native-product-r7/rom.sfc').read_bytes()
    r8 = (ROOT / 'local/restoration/demo11-native-product-r8/rom.sfc').read_bytes()
    require(sha(r7) == R7 and sha(r8) == R8, 'r7 or r8 ROM differs')
    cfg = json.loads((ROOT / 'config/restorations/demo11-native-product-r8.json').read_text())
    require(sha(r8) == cfg['output']['sha256'] and cfg['id'] == 'demo11-native-product-r8', 'r8 recipe differs')

    # 1. The r8 ROM is r7 plus one 3-byte extended-graphics pointer, and nothing else.
    off = pointer_offset(GFX)
    expected = bytearray(r7)
    expected[off:off + 3] = bytes.fromhex('0080d1')
    require(bytes(expected) == r8, 'unrelated ROM bytes changed')
    require(r7[off:off + 3] == b'\xff' * 3, 'r7 pointer occupied')

    # 2. The mounted pack carries the exact mazo compressed stream for gfx 0x27D.
    mazo = MAZO.read_bytes()
    mazo_data, mazo_stream = lz2(mazo, graphics_pointer(mazo, GFX), limit=0x10000)
    require(len(mazo_data) == 4096, 'decoded size differs')
    pack = (ROOT / 'local/restoration/demo11-native-product-r8/corridor-wave.bin').read_bytes()
    require(pack == mazo_stream, 'wave pack differs from donor')
    extra = next(p for p in cfg['native_sprite_gap']['extra_packs']
                 if p['variable'] == 'BM_CORRIDOR_WAVE_PACK')
    require(extra['address'] == 'D18000' and extra['size'] == len(pack), 'wave pack mapping differs')
    require(extra['sha256'] == sha(pack), 'wave pack digest differs')

    # 3. In room 151 the boss tidal-wave background now equals the mazo graphics.
    native = ROOT / 'local/captures/corridor-wave-r8-151'
    interp = ROOT / 'local/captures/corridor-wave-r8-151-interp'
    labels = capture_tags(native, 8)
    require(labels == capture_tags(interp, 8, interpreter=True), 'interpreter checkpoint set differs')
    gfx28 = decoded_gfx(r8, 0x28)
    checked = []
    for lbl in labels:
        wram = dump(native, lbl, 'wram.bin')
        if wram[0x100] != 0x14 or wram[0x10B:0x10D] != bytes.fromhex('5101'):
            continue
        vram = dump(native, lbl, 'vram.bin')
        # initial load (before the attack) still holds the room background
        if lbl == 'fight090':
            require(vram[0x8000:0x8000 + 2048] == gfx28, 'initial background changed')
        checked.append(lbl)
    # Every sample from the first wave onward must hold gfx 0x27D in both buffers.
    wave = [l for l in checked if int(l[5:]) >= 100]
    require(wave, 'no wave samples')
    for lbl in wave:
        wram = dump(native, lbl, 'wram.bin')
        vram = dump(native, lbl, 'vram.bin')
        require(wram[0xAD00:0xAD00 + 4096] == mazo_data, ('wram', lbl))
        require(vram[0x8000:0x8000 + 4096] == mazo_data, ('vram', lbl))

    # 4. Native and interpreter agree on graphics, palette and OAM for the wave frames.
    transient_fb = {'fight145', 'fight270'}
    compare(native, interp, checked, ('vram.bin', 'oam.bin', 'cgram.bin'))
    compare(native, interp, sorted(set(checked) - transient_fb), ('fb.bgrx',))

    # 5. The accepted rooms 190, 191 and 192 keep byte-identical dumps versus r7.
    pairs = [('corridor-wave-r8-190', 'corridor-r7-190'),
             ('corridor-wave-r8-191', 'corridor-r7-191'),
             ('corridor-wave-r8-192', 'corridor-r7-192')]
    equal_files = unchanged(ROOT / 'local/captures', pairs, 8)

    # 6. The donor reference really carries gfx 0x27D in the same buffer and VRAM.
    donor = ROOT / 'local/captures/mazo-9c-align-fine-v2-donor'
    d_wram = (donor / 'fight120.wram.bin').read_bytes()
    d_vram = (donor / 'fight120.vram.bin').read_bytes()
    require(d_wram[0xAD00:0xAD00 + 4096] == mazo_data, 'donor WRAM differs')
    require(d_vram[0x8000:0x8000 + 4096] == mazo_data, 'donor VRAM differs')

    receipts = {name: json.loads((ROOT / 'local/captures' / name / 'receipt.json').read_text())
                for name in ('corridor-wave-r8-151', 'corridor-wave-r8-151-interp',
                             'corridor-wave-r8-190', 'corridor-wave-r8-191', 'corridor-wave-r8-192')}
    return dict(rom_sha256=sha(r8), pack_sha256=sha(pack), pack_size=len(pack),
                pointer_file_offset=off, gfx='27D', wave_samples=wave,
                native_interpreter_samples=len(checked), unchanged_files=equal_files,
                receipts=receipts,
                scope='Assisted pipe entry and stationary-Mario attack fixture; graphics only.')


if __name__ == '__main__':
    run(qualify, ROOT / 'local/reports/corridor-wave-r8.json')
