#!/usr/bin/env python3
"""Check the bounded mazo 9C entry and preserved native routes.

The recipient already supplies room 151 level data, its sprite list and the
eight matching graphics streams. This check covers the installed 9C record, the
A2 module view and the room entry window. It does not prove attack damage, a
fight clear, a saved completion or the room 190 and B0 modules.
"""
import argparse
import json

from capture_dumps import body, read, require, room
from mazo_capture_checks import DONOR_ROM, donor_capture, entry_execution, regressions
from native_mazo import ROOT, packs
from prepare_rom import verify
from restore_star_world_1 import sha, write_verified

TARGET = 'demo11-native-mazo-9c'
DONOR = 'boss-deps-final-mazo-fixture-v1'
DONOR_SCRIPT = 'recomp/inputs/boss-dependency-mazo151-entry.script'
NATIVE_SCRIPT = 'recomp/inputs/mazo-9c-native-fixture.script'


def actors(data, custom):
    return [slot for slot in range(12) if data[0x14c8+slot] == 8
            and data[0x1ab10+slot] & 8 and data[0x1ab9e+slot] == custom]


def position(data, slot):
    return (data[0xe4+slot] | (data[0x14e0+slot] << 8),
            data[0xd8+slot] | (data[0x14d4+slot] << 8))


def entry(source, native):
    donor = donor_capture(source, DONOR_SCRIPT)
    resolutions, instructions = entry_execution(native, TARGET, NATIVE_SCRIPT)

    castle = body(source, 'castle_idle')
    require(castle[0x100] == 0x14 and room(castle) == 0x190, 'donor room 190 entry differs')
    require(len(actors(castle, 0x9b)) == 3, 'donor 9B actor count differs')
    donor_fight = body(source, 'fight180')
    require(donor_fight[0x100] == 0x14 and room(donor_fight) == 0x151,
            'donor room 151 entry differs')
    donor_slots = actors(donor_fight, 0x9c)
    require(donor_slots == [7, 9], 'donor 9C actors differ')
    donor_positions = {slot: position(donor_fight, slot) for slot in donor_slots}
    require(donor_positions == {7: (168, 272), 9: (144, 320)},
            'donor 9C placement differs')

    approach = body(native, 'approach146')
    require(approach[0x100] == 0x14 and room(approach) == 0x146,
            'native approach room differs')
    native_fight = body(native, 'fight180')
    require(native_fight[0x100] == 0x14 and room(native_fight) == 0x151,
            'native room 151 entry differs')
    native_slots = actors(native_fight, 0x9c)
    require(native_slots == donor_slots, 'native 9C actor slots differ')
    require({slot: position(native_fight, slot) for slot in native_slots} == donor_positions,
            'native 9C placement differs')

    donor_late = body(source, 'fight1200')
    native_late = body(native, 'fight1200')
    require(donor_late[0x100] == 0x0e and native_late[0x100] == 0x0e,
            'map return differs')
    donor_fade = body(source, 'fight600')[0x100]
    native_fade = body(native, 'fight600')[0x100]
    require((donor_fade, native_fade) == (0x0d, 0x0e),
            'recorded fade timing difference differs')

    return {'donor_receipt_sha256': sha((source / 'receipt.json').read_bytes()),
            'donor_script_sha256': donor['script_sha256'],
            'donor_rom_sha256': donor['rom_sha256'],
            'native_receipt_sha256': sha((native / 'receipt.json').read_bytes()),
            'native_script_sha256': sha((ROOT / NATIVE_SCRIPT).read_bytes()),
            'native_a2_resolutions': resolutions,
            'native_a2_executed_page_instructions': instructions,
            'donor_custom_9b_slots': actors(castle, 0x9b),
            'donor_9c_slots': donor_slots, 'native_9c_slots': native_slots,
            'donor_9c_positions': {str(slot): donor_positions[slot] for slot in donor_positions},
            'donor_fade_mode': f'{donor_fade:02X}', 'native_fade_mode': f'{native_fade:02X}',
            'map_return_modes': [f'{donor_late[0x100]:02X}', f'{native_late[0x100]:02X}']}


def qualify(args):
    cfg = read(ROOT / 'config/restorations' / (TARGET+'.json'))
    module = read(ROOT / 'config/native-content/mazo-9c-module.json')
    verify((ROOT / 'local/restoration' / TARGET / 'rom.sfc').read_bytes(), cfg['output'],
           'mazo native ROM')
    captures = ROOT / 'local/captures'
    entry_facts = entry(captures / args.donor_capture, captures / args.entry_capture)
    comparisons = regressions(TARGET, args.prefix, args.parent_prefix)
    report = {'scope': __doc__.strip(), 'target': TARGET, 'rom': cfg['output'],
              'module': {'recipe_sha256': sha((ROOT / 'config/native-content/mazo-9c-module.json').read_bytes()),
                         'adapted_code_sha256': module['code']['adapted_sha256'],
                         'record': module['record'],
                         'packs': packs(TARGET)},
              'donor': {'manifest_sha256': sha((ROOT / 'config/mazo-donor.json').read_bytes()),
                        'rom_sha256': DONOR_ROM},
              'entry': entry_facts, 'regressions': comparisons,
              'scope_note': 'The entry window ends at the first map return. No attack damage, '
                            'fight clear, saved completion or room 190 and B0 module is qualified.',
              'deferred': ['Full mazo 9C attack and damage behavior.',
                           'Room 190 9B module and the B0 corridors.',
                           'Donor fade mode 0D versus native 0E at fight600.']}
    write_verified(ROOT / args.output, (json.dumps(report, indent=2)+'\n').encode())
    print(args.output, sha((ROOT / args.output).read_bytes()))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--entry-capture', default='mazo-9c-entry-v2-native')
    parser.add_argument('--donor-capture', default=DONOR)
    parser.add_argument('--prefix', default='mazo-9c-regression-v2')
    parser.add_argument('--parent-prefix', default='mazo-9c-parent')
    parser.add_argument('--output', default='local/reports/native-mazo-9c-final.json')
    qualify(parser.parse_args())
