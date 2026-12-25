"""Qualify the room 151 music retarget to recipient slot A4 (demo11-native-product-r9)."""
import json
from pathlib import Path
from recipe_checks import require
from corridor_checks import capture_tags, check_audio, dump, run, wav_rms, unchanged
from restore_star_world_1 import graphics_pointer, lorom, lz2, sha

ROOT = Path(__file__).resolve().parents[1]
R8_SHA = '4a45955c65c30495940b69fbd4675ed41574e3ae37c4471ecc80c32adf2bd55f'
R9_SHA = 'd29b121e83a4fa47e0423779feaeb66000f9806a02c89f15eeaf8a4baaf3f552'
PARAM = lorom(0x5BBCFF) + 0x3F4
OFFICIAL = ROOT / 'local/content-versions/demo-1-1/rom.sfc'


def music_block(rom, slot):
    o = lorom(0x0FE000) + slot * 3
    p = int.from_bytes(rom[o:o + 3], 'little')
    require(p not in (0, 0xFFFFFF), ('null slot', slot))
    return p, rom[lorom(p):lorom(p) + 2 + int.from_bytes(rom[lorom(p):lorom(p) + 2], 'little')]


def qualify():
    r8 = (ROOT / 'local/restoration/demo11-native-product-r8/rom.sfc').read_bytes()
    r9 = (ROOT / 'local/restoration/demo11-native-product-r9/rom.sfc').read_bytes()
    require(sha(r8) == R8_SHA and sha(r9) == R9_SHA, 'r8 or r9 ROM differs')
    cfg = json.loads((ROOT / 'config/restorations/demo11-native-product-r9.json').read_text())
    require(cfg['id'] == 'demo11-native-product-r9' and sha(r9) == cfg['output']['sha256'], 'r9 recipe differs')

    # 1. r9 is r8 plus one music-object byte. No other byte moves.
    require(r8[PARAM - 2:PARAM] == b'\x40\x60' and r8[PARAM] == 0x61, 'room 151 object differs')
    expected = bytearray(r8)
    expected[PARAM] = 0xA5
    require(bytes(expected) == r9, 'unrelated ROM bytes changed')
    require(r9[PARAM] == 0xA5, 'room 151 parameter differs')

    # 2. Slot A4 is present and byte-identical to the official demo 1-1 song block.
    off = OFFICIAL.read_bytes()
    prod_ptr, prod_block = music_block(r9, 0xA4)
    off_ptr, off_block = music_block(off, 0xA4)
    require(prod_ptr == off_ptr and prod_block == off_block, 'slot A4 differs from reference')
    require(len(prod_block) > 10000, len(prod_block))

    # 3. In room 151 the current song record is A4, and gameplay is not stalled.
    native = ROOT / 'local/captures/corridor-music-r9-151'
    labels = capture_tags(native, 9)
    gameplay = 0
    last_room = None
    mazo = (ROOT / 'local/content-versions/mazo/rom.sfc').read_bytes()
    g27d = lz2(mazo, graphics_pointer(mazo, 0x27D), limit=0x10000)[0]
    wave = 0
    for lbl in labels:
        b = dump(native, lbl, 'wram.bin')
        if (b[0x10B] | (b[0x10C] << 8)) != 0x151:
            continue
        require(b[0xDDA] == 0xA4, (lbl, b[0xDDA]))
        require(b[0x100] != 0x12 or lbl in ('fight060',), ('stuck in Mario Start', lbl))
        last_room = lbl
        if b[0x100] == 0x14:
            gameplay += 1
        vram = dump(native, lbl, 'vram.bin')
        if b[0x100] == 0x14 and vram[0x8000:0x8000 + 4096] == g27d:
            wave += 1
    require(gameplay >= 20, gameplay)
    require(wave >= 20, wave)
    require((native / (last_room + '.wram.bin')).read_bytes()[0x100] == 0x14, last_room)

    # 4. The isolated audio capture is non-silent in room 151.
    audio = ROOT / 'local/captures/corridor-music-r9-151-audio'
    check_audio(audio, 9, native)
    overall, loudest, seconds = wav_rms(audio / 'audio.wav')
    require(overall > 100 and loudest > 300, (overall, loudest))

    # 5. Rooms 190, 191 and 192 keep byte-identical dumps versus the accepted r8 captures.
    pairs = [('corridor-music-r9-190', 'corridor-wave-r8-190'),
             ('corridor-music-r9-191', 'corridor-wave-r8-191'),
             ('corridor-music-r9-192', 'corridor-wave-r8-192')]
    equal_files = unchanged(ROOT / 'local/captures', pairs, 9)

    receipts = {name: json.loads((ROOT / 'local/captures' / name / 'receipt.json').read_text())
                for name in ('corridor-music-r9-151', 'corridor-music-r9-151-audio',
                             'corridor-music-r9-190', 'corridor-music-r9-191', 'corridor-music-r9-192')}
    return dict(rom_sha256=sha(r9), music_slot='A4', music_parameter='A5',
                music_param_offset=PARAM, a4_block_bytes=len(prod_block),
                a4_matches_official=True, room151_gameplay_samples=gameplay,
                room151_wave_samples=wave,
                audio={'rms': round(overall, 1), 'loudest_second_rms': round(loudest, 1),
                       'seconds': round(seconds, 2)},
                unchanged_files=equal_files, receipts=receipts,
                scope='Assisted pipe entry and stationary-Mario fixture; music selection plus graphics regression.')


if __name__ == '__main__':
    run(qualify, ROOT / 'local/reports/corridor-music-r9.json')
