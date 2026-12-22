#!/usr/bin/env python3
"""Check one historical Demo 1-1 sprite batch and its assisted room samples."""
import argparse
import json
from typing import NamedTuple

from capture_fixtures import capture_dir
from m1 import ROOT
from qualify_world1_next_course import require, sha
from restoration_targets import RESTORATIONS
from restore_star_world_1 import lorom, lz2, sprite_rooms

DEFAULT = bytes.fromhex('0000ffffffffffff218001218001ffff')
FRONTEND = 'b4ccacbbf74f4f4f0816b3f9dd6199c9cd20ec1ad070c4e21ea74a8b36b9f679'
CORE = '39aff6a57c370035486e1b5ca3d33b99ac31ed5e809a883984bce9be51aecf7c'


class Sample(NamedTuple):
    room: int
    frame: str | None = 'active'  # None checks only the capture and room.
    same_hud: bool = True


class Batch(NamedTuple):
    parent: str
    ids: str
    relocations: int
    prefix: str = ''
    samples: tuple[Sample, ...] = ()
    suffix: str = 'fixed'


BATCHES = {
    'cc': Batch('demo11-hp-bars', '63 65', 0),
    'cc-lobby': Batch('demo11-hp-room146', '69', 0, 'lobby', (Sample(0xDA, 'later'),)),
    'cc-lobby-full': Batch('demo11-sprites-cc-lobby', '67 68 6A 71 5B', 9, 'lobbyfull',
                           (Sample(0xD3, 'later'), Sample(0xD8, 'later'), Sample(0xC4, 'later'),
                            Sample(0xC1)), suffix='full'),
    'remaining-free': Batch('demo11-sprites-cc-lobby-full',
                            '1A 27 3D 4F 51 53 5C 6B 6D 70 73 77 7B 7D 8B', 0, 'remfree',
                            (Sample(0x89, 'later'), Sample(0x62, 'later'), Sample(0x96),
                             Sample(0x7C, 'later', same_hud=False)), suffix='free'),
    'fireball': Batch('demo11-hp-roomcf', '56', 2),
    'snowflake': Batch('demo11-sprites-fireball', '5A', 1),
    'free-two': Batch('demo11-sprites-snowflake', '03 1D 2F 41 59 84 85', 0),
    'blocked-one': Batch('demo11-sprites-free-two', '1E 1F 21 42 52 62 6F 72 87 8C 8E 8F', 13,
                         'blk1', (Sample(0x8F), Sample(0x95), Sample(0xB0), Sample(0x1D))),
    'blocked-two': Batch('demo11-sprites-blocked-one', '6E 0E 5F 40 01 39 80 91 75 88', 10,
                         'blk2', (Sample(0xAC, same_hud=False), Sample(0xF5, None),
                                  Sample(0xA6, None), Sample(0x94, None))),
    'blocked-three': Batch('demo11-sprites-blocked-two', '74 86 46 6C', 4, 'blk3',
                           (Sample(0x3B), Sample(0x2C), Sample(0x7B), Sample(0x95, same_hud=False))),
    'blocked-four': Batch('demo11-sprites-blocked-three', '1B 0C', 1,
                          'blk4', (Sample(0x82), Sample(0x2D, same_hud=False))),
}

PLACEMENTS = {
    'cc': {'63': [0xCC, 0xCF, 0xD0, 0xD1],
           '65': [0xCC, 0xCF, 0xD0, 0xD1, 0xD2, 0xD5, 0xD6, 0xDB]},
    'cc-lobby': {'69': [0xD6, 0xDA, 0xDB, 0xE0, 0xE2, 0x155]},
    'cc-lobby-full': {
        '67': [0xCD, 0xD6, 0xD7, 0xD8, 0xD9, 0xDA, 0xDB, 0xDC, 0xDD, 0xDE, 0xDF, 0xE1, 0xE5, 0xE6, 0xE7],
        '68': [0xD3, 0xD4],
        '6A': [0xD8, 0xE2, 0xE3, 0xE4],
        '71': [0x3A, 0x55, 0x99, 0xC4],
        '5B': [0xC1],
    },
    'fireball': {'56': [0xB7]},
    'snowflake': {'5A': [0x1C]},
}

# The CC entry fixture stops earlier than the projectile route in the same room.
CC_ENTRY_SCRIPT = '23818eb2d00938b15ee56607cde4fc2d34a2dbed11765732e7ad2af02e9006a4'
SCRIPTS = {
    0x1D: '9096764f1b5cff61175db75de97ae075c2888df32d01c62536ead81913387594',
    0x2C: '38caee619276882619143dbba67f6fe367c9f3dd1753064b7b714444ddcfb6d9',
    0x2D: '3f9365a0e8445204a587283dcdfdcbcdbfbb71a6770f87f0ce2fc87a8016ca9e',
    0x3B: 'ce31306bebbaa86d1bb5db38f24ff7929f9edbc0980c0a28277b050359c22f51',
    0x62: '27b649de16c940b03ef0667d414f1326847bf5cfedf099a80f89716868595ee6',
    0x7B: '90f0149052de98aba9436edf38f4d1984caed60d6428dab4ba5824e6e0843fb6',
    0x7C: '4ce2bef63225b073219d748cd77bfb126df73b9619c76364f3c5145e40f0fd82',
    0x82: '997b46d612191d387249f68cb6d630aef41dbc76c56119d7a4d282640ceef799',
    0x89: 'f9347a1a7264e824e60c9416737e474168ecc69d9f56f2dfba58759f72a93aa3',
    0x8F: 'feb38873e9f449ee8bda4d852b04b409f5cfb1bc99afd083de33485e12f5cb31',
    0x94: 'bf74e82eb79d730bc0438b4f8378408919d922f3189d1f336405a141622f230d',
    0x95: '2b3dac41cc7f8c1629dc1e633b7d8617fd83ec63a8358691c6f3870ef6f14546',
    0x96: '62c6f6f47e404a5cf703eda68c0b771e8d4da189700ad7c8a96fadbfd815a914',
    0xA6: 'c09c66bd5bee5bd5c706e4ff01d4e1ec5c059db4905d61140ba728e7981fdbea',
    0xAC: '47385cf42458cdc45cdb76ff0f429e4803bd0833cdd761dd5ade59b1f3b54c08',
    0xB0: '70ab79481176be16343344f7dc79e1287646dc70e57ee7b89ca5ee3a37f10c9e',
    0xC1: '18c6dbd1a70cf28393fda92d8beab49c87ff958aeb6fbb676ccad611f7775421',
    0xC4: '7810e1f150094606793c328c003e94ac8f4dbcb6e1f1dc29f470203d5fc5a2b5',
    0xCC: '02c60f5b28970e9936bd8a922e188f450a7e3acbc1f3173cdb0fb89f8515d599',
    0xD3: '9043c7d85c5ac17a52d89d3ab1cdbaf95a497723ea4eee2d3f3f19acd36cab92',
    0xD8: '97baf71ac5a521d5c1a142d940043251e8f6a92be04d0b069e2fcc35c0bef97e',
    0xDA: 'fa995da2527f689a91dad4e75949c671adfb564ae706f74841f6931c650efeb7',
    0xF5: '896c10e908b7ae93604127114b52734311d73f5a897ffcb963dd5f3fb5cc6220',
}


def check_sprite(sprite, base, rom, donor):
    key = sprite['id']
    sprite_id = int(key, 16)
    require(sprite_rooms(base, sprite_id) == sprite['rooms'], f'base room dependencies differ: {key}')
    slot = 0x188272 + sprite_id * 16
    require(base[slot:slot + 16] == DEFAULT, f'base record was not default: {key}')
    require(rom[slot:slot + 16].hex() == sprite['record_after'], f'installed record differs: {key}')
    source = lorom(int(sprite['source_address'], 16))
    block = donor[source:source + sprite['block']['size']]
    require(sha(block) == sprite['block']['sha256'], f'donor block differs: {key}')
    destination = lorom(int(sprite['destination_address'], 16))
    require(rom[destination:destination + len(block)] == block, f'installed block differs: {key}')
    for item in sprite['shared_dependencies']:
        offset = lorom(int(item['address'], 16))
        for data in (rom, donor):
            require(sha(data[offset:offset + item['size']]) == item['sha256'],
                    'shared dependency differs: ' + item['address'])
    return destination, block


def check_relocation(item, base, rom, placements, *, paired):
    source, dest, size = item['source_offset'], item['destination_offset'], item['size']
    data = base[source:source + size]
    require(sha(data) == item['sha256'], 'relocation source differs')
    require(rom[dest:dest + size] == data, 'relocation destination differs')
    for offset in range(source, source + size):
        if rom[offset]:
            require(any(start <= offset < start + len(block) and block[offset - start] == rom[offset]
                        for start, block in placements),
                    f'unexpected byte outside a sprite block: {offset:#x}')

    # Batch four patches a six-byte pair. Only the single pointers address LZ2 streams.
    slot = item['pointer_offset']
    width = 6 if paired else 3
    before, after = base[slot:slot + width], rom[slot:slot + width]
    require(before.hex() == item['pointer_before'], 'relocation pointer source differs')
    require(after.hex() == item['pointer_after'], 'relocation pointer result differs')
    if not paired:
        require(lz2(base, int.from_bytes(before, 'little'))[0] ==
                lz2(rom, int.from_bytes(after, 'little'))[0], 'relocated graphics decode differently')


def capture(name, rom_hash, script_hash):
    directory = capture_dir(name)
    receipt = json.loads((directory / 'receipt.json').read_text())
    require(receipt['rom_sha256'] == receipt['target_manifest']['output']['sha256'] == rom_hash,
            f'{name} capture ROM differs')
    require(receipt['script_sha256'] == sha((directory / 'input.script').read_bytes()) == script_hash,
            f'{name} capture script differs')
    require(receipt['frontend_sha256'] == FRONTEND and receipt['core_sha256'] == CORE
            and receipt['reference_core_options'] == 'defaults', f'{name} reference host differs')
    return directory


def wram(directory, tag, room, *, modes=(0x14,)):
    body = (directory / f'{tag}.wram.bin').read_bytes()
    require(len(body) == 131072, f'{directory.name}/{tag} WRAM size differs')
    require(int.from_bytes(body[0x10B:0x10D], 'little') == room, f'{directory.name}/{tag} wrong room')
    if modes is not None:
        require(body[0x100] in modes, f'{directory.name}/{tag} did not reach gameplay')
    return body


def check_frame(old, new, tag, *, same_hud):
    left, right = [(d / f'{tag}.fb.bgrx').read_bytes() for d in (old, new)]
    require(len(left) == len(right) == 256 * 224 * 4, f'{new.name} frame size differs')

    def changed(first, last):
        return any(left[i:i+3] != right[i:i+3] for i in range(first * 1024, last * 1024, 4))

    require(changed(24, 224), f'{new.name} gameplay frame did not change')
    if same_hud:
        require(not changed(0, 24), f'{new.name} HUD changed')


def check_activity(old, new, room, ids):
    # Both captures spawn the actors. Only the port should keep them active.
    for directory, later_status in ((old, 0), (new, 8)):
        for tag, expected in (('active', 8), ('later', later_status)):
            body = wram(directory, tag, room)
            for sprite in ids:
                statuses = [body[0x14C8 + slot] for slot in range(12)
                            if body[0x1AB9E + slot] == sprite]
                require(statuses == [expected],
                        f'{directory.name}/{tag} sprite {sprite:02X} status differs: {statuses}')


def check_rooms(name, base_hash, rom_hash):
    batch = BATCHES[name]
    for room, frame, same_hud in batch.samples:
        prefix = f'{batch.prefix}-{room:02X}'
        old = capture(prefix + '-base', base_hash, SCRIPTS[room])
        new = capture(f'{prefix}-{batch.suffix}', rom_hash, SCRIPTS[room])
        if name == 'cc-lobby':
            check_activity(old, new, room, (0x69,))
        else:
            # The full lobby also admits transitions. Presence controls only pin the room.
            modes = (0x12, 0x14) if name == 'cc-lobby-full' else (0x14,)
            for directory in (old, new):
                wram(directory, 'active', room, modes=modes if frame else None)
        if frame:
            check_frame(old, new, frame, same_hud=same_hud)


def check_cc(base_hash, rom_hash):
    old = capture('cc2-base', base_hash, CC_ENTRY_SCRIPT)
    new = capture('cc2-final', rom_hash, CC_ENTRY_SCRIPT)
    check_activity(old, new, 0xCC, (0x63, 0x65))
    check_frame(old, new, 'active', same_hud=True)


def positions(directory, sprite_id, count):
    samples = []
    for step in range(count):
        body = wram(directory, f'd{step:03}', 0xCC)
        for slot in range(12):
            if body[0x1AB9E + slot] == sprite_id:
                x = body[0xE4 + slot] | (body[0x14E0 + slot] << 8)
                y = body[0xD8 + slot] | (body[0x14D4 + slot] << 8)
                samples.append((step, x, y, body[0x14C8 + slot]))
    return samples


def check_fireball(base_hash, rom_hash, donor_hash):
    old = capture('cc-fight-base', base_hash, SCRIPTS[0xCC])
    new = capture('cc-fight-fixed', rom_hash, SCRIPTS[0xCC])
    cheap = capture('cheap-cc-fight', donor_hash, SCRIPTS[0xCC])
    control = positions(old, 0x56, 8)
    fixed = positions(new, 0x56, 13)
    reference = positions(cheap, 0x56, 13)
    require(len({p[1] for p in control}) == 1, 'expected one stationary fireball position')
    require(len({p[1] for p in fixed}) >= 4, 'fixed fireball does not move')
    check_frame(old, new, 'd012', same_hud=True)
    for step, x, y, _ in fixed[:5]:
        matches = [(cx, cy) for frame, cx, cy, _ in reference if frame == step]
        require(matches, f'cheap-demo has no sample at frame {step}')
        cx, cy = matches[0]
        require(abs(cx - x) <= 12 and abs(cy - y) <= 12, f'fire projectile path differs at frame {step}')


def check_snowflake(rom):
    # Forced placement replaces the first dragon in CC, bypassing the fight.
    fixture = bytearray(rom)
    word = lorom(0x05EC00) + 0xCC * 2
    address = int.from_bytes(rom[word:word + 2], 'little') | rom[lorom(0x0EF100) + 0xCC] << 16
    cursor = lorom(address) + 1
    while fixture[cursor] != 0xFF:
        if fixture[cursor + 2] == 0x65:
            fixture[cursor + 2] = 0x5A
            break
        cursor += 3
    else:
        raise ValueError('fixture did not find a dragon entry')
    samples = positions(capture('cc-5A-test', sha(fixture), SCRIPTS[0xCC]), 0x5A, 7)
    require(len({p[1] for p in samples}) >= 4, 'sprite 0x5A does not move on screen')
    require(all(p[3] == 8 for p in samples), 'sprite 0x5A status differs')


def main(name):
    batch = BATCHES[name]
    target = 'demo11-sprites-' + name
    recipes = ROOT / 'config/restorations'
    cfg = json.loads((recipes / f'{target}.json').read_text())
    parent = json.loads((recipes / f'{batch.parent}.json').read_text())
    require(cfg['base_restoration'] == batch.parent, 'base target differs')
    base = (ROOT / 'local/restoration' / batch.parent / 'rom.sfc').read_bytes()
    rom = (ROOT / 'local/restoration' / target / 'rom.sfc').read_bytes()
    donor = (ROOT / 'local/content-versions' / cfg['donor'] / 'rom.sfc').read_bytes()
    base_hash, rom_hash = sha(base), sha(rom)
    require(base_hash == cfg['base_output']['sha256'] == parent['output']['sha256'], 'base identity differs')
    require(rom_hash == cfg['output']['sha256'], 'candidate identity differs')
    sprites = cfg['custom_sprites']
    require([s['id'] for s in sprites] == batch.ids.split(), 'sprite list differs')
    if name in PLACEMENTS:
        require({s['id']: s['rooms'] for s in sprites} == PLACEMENTS[name], 'room set differs')
    if name == 'remaining-free':
        require(all(s['rooms'] for s in sprites), 'missing sprite placement')
    placements = [check_sprite(s, base, rom, donor) for s in sprites]
    relocations = cfg.get('relocations', [])
    require(len(relocations) == batch.relocations, 'relocation count differs')
    for item in relocations:
        check_relocation(item, base, rom, placements, paired=name == 'blocked-four')

    if name == 'cc':
        check_cc(base_hash, rom_hash)
    elif name == 'fireball':
        check_fireball(base_hash, rom_hash, sha(donor))
    elif name == 'snowflake':
        check_snowflake(rom)
    elif batch.samples:
        check_rooms(name, base_hash, rom_hash)

    build = ROOT / 'local/build' / target
    if (build / 'm1-build.json').exists():
        identity = json.loads((build / 'm1-build.json').read_text())
        binary = build / RESTORATIONS[target]['binary']
        require(identity['rom_sha256'] == rom_hash, 'native build ROM differs')
        require(identity['binary_sha256'] == sha(binary.read_bytes()), 'native binary differs')
    print(f'{target} passed with {len(sprites)} sprites and {len(relocations)} relocations')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('batch', choices=BATCHES)
    main(parser.parse_args().batch)
