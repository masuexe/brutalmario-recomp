"""Assemble the reviewed r44 and r45 ExGFX streams in pack order."""
from dataclasses import dataclass

from restore_star_world_1 import graphics_pointer, lorom, lz2, pointer_offset, sha


@dataclass(frozen=True)
class Stream:
    gid: int
    donor: str
    donor_ptr: int
    stream_size: int
    pc_offset: int
    added_tiles: int | None = None


# Order within each pack determines the new 24-bit pointers.
STREAMS = {
    44: (
        Stream(0x1B2, "demo-only-1", 0x20F10C, 2175, 0x0A021E, 16),
    ),
    45: (
        Stream(0x257, "boss",        0x3C921A, 2204, 0x0A040D),
        Stream(0x1E3, "boss",        0x32E5D0, 2551, 0x0A02B1, 105),
        Stream(0x163, "demo-only-1", 0x20C8CA, 1148, 0x0A0131, 1),
        Stream(0x18F, "demo-only-1", 0x20D41C, 1213, 0x0A01B5, 8),
        Stream(0x192, "demo-only-1", 0x20DBB6,  917, 0x0A01BE, 8),
        Stream(0x1AE, "demo-only-1", 0x20DF53, 1548, 0x0A0212, 5),
        Stream(0x0DA, "boss",        0x4A94A6, 2768, 0x07F70E),
        Stream(0x0BE, "demo-only-1", 0x28DCE8, 2181, 0x07F6BA),
    ),
}

# Both compressed and decoded identities were recorded for these repairs.
DIGESTS = {
    0x1B2: ("c045d50b8c107e807c9c661177940667f47b8c38ae0674203a035d8ee0f22778",
            "23c81a9ae6106d21facd642e54e1a6b9ec338c2f19ca1b03f06548198b14d529"),
    0x257: ("ffed9c3992e3ecad0e65ef8104c2c7a7256ead4f10f2a5ec061d43d183574cc7",
            "a62fe2a792e7f230f26bd492ed7d26ff5afe88fb59faa6c782f71a5b59404895"),
}


def check_replacement(spec, parent, decoded):
    gid = spec.gid
    ptr = graphics_pointer(parent, gid)
    if gid in (0x0DA, 0x0BE):
        if ptr != 0:
            raise ValueError(f"ExGFX {gid:03X}: expected an empty low-table pointer")
        return
    old, _ = lz2(parent, ptr, limit=0x10000)
    if gid == 0x257:
        if len(old) == 4096:
            raise ValueError("ExGFX 257: expected the damaged r34 stream")
        return
    if len(old) != 4096:
        raise ValueError(f"ExGFX {gid:03X}: unexpected parent size")
    added = 0
    for offset in range(0, 4096, 32):
        tile = old[offset:offset + 32]
        if tile != decoded[offset:offset + 32]:
            if any(tile):
                raise ValueError(f"ExGFX {gid:03X}: modified an occupied tile")
            added += 1
    if added != spec.added_tiles:
        raise ValueError(f"ExGFX {gid:03X}: unexpected number of added tiles")


def build_pack(version, parent, donors, gap):
    address = int(gap["extra_packs"][-1]["address"], 16)
    data = bytearray()
    for spec, patch in zip(STREAMS[version], gap["extra_patches"], strict=True):
        gid = spec.gid
        rom = donors[spec.donor]
        if graphics_pointer(rom, gid) != spec.donor_ptr:
            raise ValueError(f"ExGFX {gid:03X}: donor pointer differs")
        decoded, stream = lz2(rom, spec.donor_ptr, limit=0x10000)
        if len(stream) != spec.stream_size or len(decoded) != 4096 or not any(decoded):
            raise ValueError(f"ExGFX {gid:03X}: unexpected stream")
        if gid in DIGESTS and (sha(stream), sha(decoded)) != DIGESTS[gid]:
            raise ValueError(f"ExGFX {gid:03X}: graphics digest differs")
        check_replacement(spec, parent, decoded)
        offset = lorom(0x0FF600) + (gid - 0x80) * 3 if gid < 0x100 else pointer_offset(gid)
        if offset != spec.pc_offset or patch["offset"] != offset or (
                patch["after"] != (address + len(data)).to_bytes(3, "little").hex()):
            raise ValueError(f"ExGFX {gid:03X}: patch does not point at the stream")
        data.extend(stream)
    return bytes(data)
