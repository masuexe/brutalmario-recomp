"""Qualify the room 190 music override (demo11-native-product-r10, native adaptation)."""

import json
from pathlib import Path
from recipe_checks import require
from corridor_checks import capture_tags, check_audio, dump, run, wav_rms, unchanged
from restore_star_world_1 import sha

ROOT = Path(__file__).resolve().parents[1]
R9_SHA = 'd29b121e83a4fa47e0423779feaeb66000f9806a02c89f15eeaf8a4baaf3f552'


def room_music(cap, room):
    music, modes = set(), set()
    directory = ROOT / 'local/captures' / cap
    for tag in capture_tags(directory, 10):
        b = dump(directory, tag, 'wram.bin')
        if (b[0x10B] | (b[0x10C] << 8)) == room:
            music.add(b[0xDDA])
            modes.add(b[0x100])
    require(0x14 in modes, ('stalled', cap, modes))
    return music


def qualify():
    r9 = (ROOT / 'local/restoration/demo11-native-product-r9/rom.sfc').read_bytes()
    r10 = (ROOT / 'local/restoration/demo11-native-product-r10/rom.sfc').read_bytes()
    require(sha(r9) == R9_SHA and sha(r10) == R9_SHA, 'r9 or r10 ROM differs')
    cfg = json.loads((ROOT / 'config/restorations/demo11-native-product-r10.json').read_text())
    require(
        cfg['id'] == 'demo11-native-product-r10' and sha(r10) == cfg['output']['sha256'],
        'r10 recipe differs',
    )
    require(
        any(
            a.get('kind') == 'room-music-override' and a.get('room') == '0x190'
            for a in cfg.get('native_adaptations', [])
        ),
        'missing room 190 override',
    )
    src = (ROOT / 'recomp/native_seven.c').read_bytes()
    require(
        b'bm_room_music_override' in src and b'g_ram[0x0dda] = 0x9e' in src,
        'room 190 runtime hook differs',
    )

    # Room 190 now requests slot 9E; neighbours keep their accepted music.
    require(room_music('r10-190', 0x190) == {0x9E}, 'room 190 request differs')
    require(room_music('r10-191', 0x191) == {0x02}, 'room 191 request differs')
    require(room_music('r10-192', 0x192) == {0x02}, 'room 192 request differs')
    require(room_music('r10-151', 0x151) == {0xA4}, 'room 151 request differs')

    # Rooms 151/191/192 stay byte-identical to the accepted r9 captures.
    pairs = [
        ('r10-191', 'corridor-music-r9-191'),
        ('r10-192', 'corridor-music-r9-192'),
        ('r10-151', 'corridor-music-r9-151'),
    ]
    equal_files = unchanged(ROOT / 'local/captures', pairs, 10)

    # The isolated audio capture is non-silent in room 190.
    audio = ROOT / 'local/captures/r10-190-audio'
    check_audio(audio, 10, ROOT / 'local/captures/r10-190')
    overall, loudest, _ = wav_rms(audio / 'audio.wav')
    require(overall > 100 and loudest > 300, (overall, loudest))

    receipts = {
        name: json.loads((ROOT / 'local/captures' / name / 'receipt.json').read_text())
        for name in ('r10-190', 'r10-190-audio', 'r10-191', 'r10-192', 'r10-151')
    }
    return dict(
        rom_sha256=sha(r10),
        room='0x190',
        music_slot='0x9E',
        native_adaptation='recomp/native_seven.c:bm_room_music_override',
        neighbours={'191': '0x02', '192': '0x02', '151': '0xA4'},
        unchanged_files=equal_files,
        audio={'rms': round(overall, 1), 'loudest_second_rms': round(loudest, 1)},
        receipts=receipts,
        scope='Assisted pipe entry fixture for room 190; music override, neighbours regressed.',
    )


if __name__ == '__main__':
    run(qualify, ROOT / 'local/reports/corridor-music-r10.json')
