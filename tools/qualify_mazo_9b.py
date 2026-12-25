#!/usr/bin/env python3
"""Check the bounded mazo 9B entry and preserved native routes.

The recipient already supplies room 190 level data and its sprite list. This
check covers the installed 9B record, the A2 module view and the room 190 entry
window. It does not prove attack damage, a fight clear, a saved completion or
the B0 corridor module. The transient intro actors differ between hosts; the
three persistent 9B parts and the settled state match.
"""
import argparse
import json

from capture_dumps import body, read, require, room
from mazo_capture_checks import DONOR_ROM, donor_capture, entry_execution, regressions
from native_mazo import ROOT, packs
from prepare_rom import verify
from restore_star_world_1 import sha, write_verified

TARGET = 'demo11-native-mazo-9b'
DONOR = 'mazo-9b-entry-v2-donor'
DONOR_SCRIPT = 'recomp/inputs/mazo-9b-donor-fixture.script'
NATIVE_SCRIPT = 'recomp/inputs/mazo-9b-native-fixture.script'
PERSISTENT = (6, 7, 9)


def parts(data):
    slots = [slot for slot in range(12) if data[0x14c8+slot] == 8
             and data[0x1ab10+slot] & 8 and data[0x1ab9e+slot] == 0x9b]
    positions = {slot: (data[0xe4+slot] | (data[0x14e0+slot] << 8),
                        data[0xd8+slot] | (data[0x14d4+slot] << 8)) for slot in slots}
    return slots, positions


def entry(source, native):
    donor = donor_capture(source, DONOR_SCRIPT)
    resolutions, instructions = entry_execution(native, TARGET, NATIVE_SCRIPT)

    approach = body(native, 'approach146')
    require(approach[0x100] == 0x14 and room(approach) == 0x146, 'native approach differs')

    donor_150 = body(source, 'fight150')
    native_150 = body(native, 'fight150')
    for host, data in (('donor', donor_150), ('native', native_150)):
        require(data[0x100] == 0x14 and room(data) == 0x190, host+' room 190 entry differs')
    donor_slots, donor_positions = parts(donor_150)
    native_slots, native_positions = parts(native_150)
    require(set(PERSISTENT) <= set(donor_slots) and set(PERSISTENT) <= set(native_slots),
            'persistent 9B part is absent')
    require({slot: donor_positions[slot] for slot in PERSISTENT} ==
            {slot: native_positions[slot] for slot in PERSISTENT},
            'persistent 9B part position differs')

    donor_600 = body(source, 'fight600')
    native_600 = body(native, 'fight600')
    require(donor_600[0x100] == 0x14 and native_600[0x100] == 0x14, 'settled mode differs')
    donor_settled, donor_settled_positions = parts(donor_600)
    native_settled, native_settled_positions = parts(native_600)
    require(donor_settled == native_settled == list(PERSISTENT), 'settled part set differs')
    require(donor_settled_positions == native_settled_positions,
            'settled part position differs')

    donor_late = body(source, 'fight1200')
    native_late = body(native, 'fight1200')
    require(donor_late[0x100] == native_late[0x100] == 0x0e, 'map return differs')

    transient_differences = []
    for frame in range(150, 601, 30):
        tag = f'fight{frame:03d}'
        d_slots, d_pos = parts(body(source, tag))
        n_slots, n_pos = parts(body(native, tag))
        for slot in range(6):
            if (slot in d_pos) != (slot in n_pos) or (slot in d_pos and d_pos[slot] != n_pos[slot]):
                transient_differences.append({'sample': tag, 'slot': slot,
                                              'donor': list(d_pos.get(slot, ())) or None,
                                              'native': list(n_pos.get(slot, ())) or None})
    require(transient_differences, 'recorded transient intro difference is absent')

    return {'donor_receipt_sha256': sha((source / 'receipt.json').read_bytes()),
            'donor_script_sha256': donor['script_sha256'],
            'donor_rom_sha256': donor['rom_sha256'],
            'native_receipt_sha256': sha((native / 'receipt.json').read_bytes()),
            'native_script_sha256': sha((ROOT / NATIVE_SCRIPT).read_bytes()),
            'native_a2_resolutions': resolutions,
            'native_a2_executed_page_instructions': instructions,
            'persistent_slots': list(PERSISTENT),
            'persistent_positions': {str(slot): donor_positions[slot] for slot in PERSISTENT},
            'settled_positions': {str(slot): donor_settled_positions[slot] for slot in PERSISTENT},
            'transient_differences': transient_differences,
            'map_return_modes': [f'{donor_late[0x100]:02X}', f'{native_late[0x100]:02X}']}


def qualify(args):
    cfg = read(ROOT / 'config/restorations' / (TARGET+'.json'))
    module = read(ROOT / 'config/native-content/mazo-9b-module.json')
    verify((ROOT / 'local/restoration' / TARGET / 'rom.sfc').read_bytes(), cfg['output'],
           'mazo native ROM')
    captures = ROOT / 'local/captures'
    entry_facts = entry(captures / args.donor_capture, captures / args.entry_capture)
    comparisons = regressions(TARGET, args.prefix, args.parent_prefix)
    report = {'scope': __doc__.strip(), 'target': TARGET, 'rom': cfg['output'],
              'module': {'recipe_sha256': sha((ROOT / 'config/native-content/mazo-9b-module.json').read_bytes()),
                         'adapted_code_sha256': module['code']['adapted_sha256'],
                         'record': module['record'],
                         'packs': packs(TARGET)},
              'donor': {'manifest_sha256': sha((ROOT / 'config/mazo-donor.json').read_bytes()),
                        'rom_sha256': DONOR_ROM},
              'entry': entry_facts, 'regressions': comparisons,
              'scope_note': 'The entry window ends at the first map return. No attack damage, '
                            'fight clear, saved completion or B0 corridor is qualified.',
              'deferred': ['Full mazo 9B attack and damage behavior.',
                           'Transient intro actor trajectories and shared-helper closure.',
                           'B0 corridor namespace conflict with ForestStar.']}
    write_verified(ROOT / args.output, (json.dumps(report, indent=2)+'\n').encode())
    print(args.output, sha((ROOT / args.output).read_bytes()))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--entry-capture', default='mazo-9b-entry-v3-native')
    parser.add_argument('--donor-capture', default=DONOR)
    parser.add_argument('--prefix', default='mazo-9b-regression-v2')
    parser.add_argument('--parent-prefix', default='mazo-9c-parent')
    parser.add_argument('--output', default='local/reports/native-mazo-9b-final.json')
    qualify(parser.parse_args())
