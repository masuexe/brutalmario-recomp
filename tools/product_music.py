"""Rebuild the five vanilla song blocks introduced in product r41."""

import adapt_song_base as songs
from restore_star_world_1 import sha

INHERITED_EDITS = 12

# The two songs share the former 6 KiB slot 1A allocation.
ROM_BLOCKS = ((0x1A, 0x26CBE8, 0x26D000), (0x02, 0x26D000, 0x26E3E8))


def install(smw, rom, old_pack, cfg):
    """Install the ROM blocks and return the new pack and remaining ROM edits."""
    bank = smw[songs.VANILLA_BANK_OFFSET:songs.VANILLA_BANK_OFFSET + songs.VANILLA_BANK_LENGTH]

    def block(slot, size):
        payload = songs.extract_vanilla_payload(bank, slot)
        return songs.wrap_star_block(songs.wrap_upload_block(payload), pad_to=size)

    # The first 12 edits are already in r40. The following two record
    # only the first 16 bytes of each replacement, including its STAR header.
    patches = cfg["code_patches"][INHERITED_EDITS:]
    for (slot, start, end), patch in zip(ROM_BLOCKS, patches[:len(ROM_BLOCKS)], strict=True):
        replacement = block(slot, end - start)
        if (int(patch["address"], 16) != start or rom[start:start+16].hex() != patch["before"]
                or replacement[:16].hex() != patch["after"]):
            raise ValueError(f"r41 song {slot:02X}: unexpected ROM block")
        rom[start:end] = replacement

    # Region offsets are virtual ROM addresses. The file is packed in list order.
    pack = bytearray()
    for region in cfg["music_region_pack"]["regions"]:
        slot, size = int(region["slot"], 16), region["size"]
        data = (block(slot, size) if slot in (0x03, 0x05, 0x06)
                else old_pack[len(pack):len(pack)+size])
        if len(data) != size or sha(data) != region["block_sha256"]:
            raise ValueError(f"r41 song {slot:02X}: unexpected music region")
        pack.extend(data)
    return bytes(pack), patches[len(ROM_BLOCKS):]
