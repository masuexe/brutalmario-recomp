#!/usr/bin/env python3
"""Review the type-3 SpriteTool records C0, C1 and C2.

The tool reads the newest official demos that carry the records. It pins each
record, its protected code block, the MAIN entry stub, the module body and the
outside calls. It also lists the rooms that place the slots. The output is a
static review. It does not install the records and it does not claim behavior.
"""
import argparse
import json
from pathlib import Path

from audit_star_boss_donors import rats_blocks, sprite_table
from audit_sprite_gaps import PLACEHOLDER, RECIPIENT, ROOT, custom_entries, record, verified_rom
from restore_star_world_1 import lorom, sha

SLOTS = (0xC0, 0xC1, 0xC2)
DONORS = ('7hero', 'boss')


def owner(blocks, address):
    offset = lorom(address)
    for start, end in blocks:
        if start <= offset < end:
            return start, end
    return None


def file_address(offset):
    """Convert a file offset into the LoROM address that maps it."""
    bank = offset // 0x8000
    return (bank << 16) | (0x8000 + (offset % 0x8000))


def main_entry(rom, block, magic=b'MAIN'):
    """Find the MAIN label and the stub that follows it."""
    start, end = block
    body = rom[start:end]
    index = body.find(magic)
    if index < 0:
        raise ValueError('no MAIN label in the block')
    label = start+index
    return label, label+len(magic)


def inventory(version, rom):
    constructor, _, table = sprite_table(rom)
    blocks = rats_blocks(rom)
    records = {}
    for slot in SLOTS:
        raw = record(rom, table, slot)
        entry = {'raw': raw.hex(), 'type': raw[0], 'pointer': f'{lorom(table)+slot*16:06X}'}
        init = int.from_bytes(raw[8:11], 'little')
        main = int.from_bytes(raw[11:14], 'little')
        init_block = owner(blocks, init)
        main_block = owner(blocks, main)
        if init_block is None or main_block is None:
            entry['status'] = 'code outside a protected block'
            records[f'{slot:02X}'] = entry
            continue
        label, stub = main_entry(rom, init_block)
        entry.update({
            'init_field': f'{init:06X}', 'main_field': f'{main:06X}',
            'block_start': f'{init_block[0]:06X}', 'block_end': f'{init_block[1]:06X}',
            'block_size': init_block[1]-init_block[0],
            'block_sha256': sha(rom[init_block[0]:init_block[1]]),
            'label': f'{label:06X}', 'stub': f'{stub:06X}',
            'label_address': f'{file_address(label):06X}',
            'stub_address': f'{file_address(stub):06X}',
            'same_block': main_block == init_block,
            'parameter_bytes': raw[14:16].hex(),
        })
        records[f'{slot:02X}'] = entry
    return {'id': version, 'rom_sha256': sha(rom),
            'constructor_address': f'{constructor:06X}', 'table_address': f'{table:06X}',
            'records': records}


def placements(rom):
    result = {slot: [] for slot in SLOTS}
    for room in range(0x200):
        for entry in custom_entries(rom, room):
            if entry[2] in result:
                result[entry[2]].append({'room': f'{room:03X}', 'raw': entry.hex(),
                                         'x': entry[0] >> 4, 'y': entry[1] >> 4})
    return result


def dependency_table(donor, recipient, rooms):
    """Compare the custom slot records that each room needs."""
    donor_table = sprite_table(donor)[2]
    recipient_table = sprite_table(recipient)[2]
    result = {}
    for room in rooms:
        rows = []
        for slot in sorted({entry[2] for entry in custom_entries(donor, room)}):
            donor_record = record(donor, donor_table, slot)
            recipient_record = record(recipient, recipient_table, slot)
            rows.append({'slot': f'{slot:02X}', 'donor_type': donor_record[0],
                         'recipient_type': recipient_record[0],
                         'recipient_placeholder': recipient_record.hex() == PLACEHOLDER})
        result[f'{room:03X}'] = rows
    return result


def audit():
    """Recompute the historical audit without reading or writing a saved report."""
    bodies = {name: verified_rom(name) for name in DONORS}
    base = verified_rom(RECIPIENT)
    base_table = sprite_table(base)[2]
    donor_slots = placements(bodies['7hero'])
    recipient_slots = placements(base)
    donors = {name: inventory(name, rom) for name, rom in bodies.items()}
    records = donors['7hero']['records']
    boss = donors['boss']['records']
    return {
        'scope': __doc__.strip(), 'recipient': RECIPIENT,
        'donor_rom_sha256': {name: donor['rom_sha256'] for name, donor in donors.items()},
        'recipient_rom_sha256': sha(base), 'donors': donors,
        'placements': {
            f'{slot:02X}': {'donor': donor_slots[slot], 'recipient_slots': recipient_slots[slot],
                            'recipient_record': record(base, base_table, slot).hex()}
            for slot in SLOTS
        },
        'room_dependencies': dependency_table(bodies['7hero'], base, (0x16B, 0x170)),
        'donor_block_identical': all(row.get('block_sha256') and row['block_sha256'] == boss[key].get('block_sha256')
                                     for key, row in records.items()),
        'donor_records_identical': all(row['raw'] == boss[key]['raw'] for key, row in records.items()),
        'placement_differences': [f'{slot:02X}' for slot in SLOTS if donor_slots[slot] != recipient_slots[slot]],
    }


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=ROOT / 'local/reports/native-sprite-type3.json')
    args = parser.parse_args()
    report = audit()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + '\n')
    print(args.output, sha(args.output.read_bytes()))
