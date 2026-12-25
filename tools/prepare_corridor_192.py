"""Extend the accepted room 191 foreground adaptation to room 192 only."""
import json
from pathlib import Path

from recipe_checks import require, write_recipe
from restore_star_world_1 import sha

ROOT = Path(__file__).resolve().parents[1]
R6_SHA = '5ff22880ebd044930867b4e5eb2b637cf74c2cd57abb7c4ba348eb56c56926b7'
ROOM_191 = 679720
ROOM_192 = 679752
RECORD_SIZE = 32


def prepare():
    cfg = json.loads((ROOT / 'config/restorations/demo11-native-product-r6.json').read_text())
    rom = bytearray((ROOT / 'local/restoration/demo11-native-product-r6/rom.sfc').read_bytes())
    require(sha(rom) == cfg['output']['sha256'] == R6_SHA, 'r6 parent ROM differs')
    patches = cfg['native_sprite_gap']['extra_patches']
    record = next(p['after'] for p in patches if p['offset'] == ROOM_191)
    target = next(p for p in patches if p['offset'] == ROOM_192)
    require(rom[ROOM_191:ROOM_191 + RECORD_SIZE].hex() == record, 'room 191 graphics differ')
    require(target['after'] == '0100' + 'ffff' * 15, 'room 192 graphics already assigned')
    target['after'] = record
    target['role'] = 'Room192 private foreground graphics; preserve original sprites'
    rom[ROOM_192:ROOM_192 + RECORD_SIZE] = bytes.fromhex(record)
    cfg['id'] = 'demo11-native-product-r7'
    cfg['output']['sha256'] = sha(rom)
    write_recipe(ROOT, cfg)
    print(sha(rom))


if __name__ == '__main__':
    prepare()
