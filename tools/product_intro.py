"""Generate the room 1C5 opening assets and bank 89 DMA routines for r46."""
from prepare_rom import verify
from restore_star_world_1 import graphics_pointer, lorom, lz2

DATA_PACK_ADDRESS = 0xD48000
DATA_PACK_SIZE = 14181
DATA_PACK_FILE = "room1c5-r46-data.bin"
DATA_PACK_VAR = "BM_ROOM1C5_R46_DATA_PACK"

CODE_PACK_ADDRESS = 0x89B000
CODE_PACK_FILE = "room1c5-r46-code.bin"
CODE_PACK_VAR = "BM_ROOM1C5_R46_CODE_PACK"

JP_GFX02A_SHA = "2f0619a305c515d72c4707dd7f18a792dcc376d3a5ac65adab35e68e75e15e1f"
EN_GFX02A_SHA = "310facf09c5f280859dcfcf4da215c63089377af4802aabea31e49ce5f09d0fa"

EXGFX_23A_PTR = 0x45CF66
EXGFX_239_PTR = 0x43EB1E
EXGFX_23C_PTR = 0x45E484
PAL_1C5_PTR = 0x57DA95
L1_1C5_PTR = 0x57A065
L2_1C5_PTR = 0x57A28F
SPR_1C5_PTR = 0x57DC9F

DATA_OFFSETS = {
    "exgfx_23a": 0x0000,   # $D4:8000 (3099 B)
    "exgfx_239": 0x0C1B,   # $D4:8C1B (3250 B)
    "exgfx_23c": 0x18CD,   # $D4:98CD (2655 B)
    "pal_1c5": 0x232C,     # $D4:A32C (514 B)
    "l1_1c5": 0x252E,      # $D4:A52E (546 B)
    "l2_1c5": 0x2750,      # $D4:A750 (16 B Layer 2 BG RLE stream)
    "spr_1c5": 0x2760,     # $D4:A760 (5 B)
    "jp_gfx02a": 0x2765,   # $D4:A765 (2048 B)
    "en_gfx02a": 0x2F65,   # $D4:AF65 (2048 B)
}


def _dma2_gfx02a_routine(src_addr: int, tail_hex: str) -> bytes:
    """Emit 65816 routine that DMAs 2048 B from $D4:src_addr to VRAM word $4800,
    preserving full 16-bit C (including hidden B), X, Y, DB, D, and P before
    replaying the replaced instruction bytes in tail_hex and returning via RTL."""
    lo = src_addr & 0xFF
    hi = (src_addr >> 8) & 0xFF
    bank = (src_addr >> 16) & 0xFF
    return (
        bytes.fromhex(
            "08"        # PHP
            "c220"      # REP #$20
            "48"        # PHA (16-bit C)
            "e220"      # SEP #$20
            "a9808d1521"        # LDA #$80; STA $2115
            "c220"              # REP #$20
            "a900488d1621"      # LDA #$4800; STA $2116
            "a901188d2043"      # LDA #$1801; STA $4320
        )
        + bytes([0xA9, lo, hi, 0x8D, 0x22, 0x43])   # LDA #src_lo16; STA $4322
        + bytes.fromhex("a900088d2543" "e220")      # LDA #$0800; STA $4325; SEP #$20
        + bytes([0xA9, bank, 0x8D, 0x24, 0x43])     # LDA #src_bank; STA $4324
        + bytes.fromhex(
            "a9048d0b42"        # LDA #$04; STA $420B
            "c220"              # REP #$20
            "68"                # PLA (16-bit C)
            "28"                # PLP
            + tail_hex
            + "6b"              # RTL
        )
    )


def build_code_pack() -> bytes:
    """Build BM_ROOM1C5_R46_CODE_PACK ($89:B000):
    - $89:B000: upload Japanese GFX 0x02A ($D4:A765) -> replay LDA #$FF; STA $18BD; RTL
    - $89:B040: restore English GFX 0x02A ($D4:AF65) -> replay STZ $18BD; LDA #$A0; RTL
    """
    init_fn = _dma2_gfx02a_routine(
        DATA_PACK_ADDRESS + DATA_OFFSETS["jp_gfx02a"],
        "a9ff8dbd18",  # LDA #$FF; STA $18BD
    )
    exit_fn = _dma2_gfx02a_routine(
        DATA_PACK_ADDRESS + DATA_OFFSETS["en_gfx02a"],
        "9cbd18a9a0",  # STZ $18BD; LDA #$A0
    )
    if len(init_fn) > 0x40:
        raise ValueError("room 1C5 init overlaps the exit routine")
    buf = bytearray(0x40 + len(exit_fn))
    buf[0 : len(init_fn)] = init_fn
    buf[0x40 : 0x40 + len(exit_fn)] = exit_fn
    return bytes(buf)


def build_data_pack(cheap_rom: bytes, r45_rom: bytes) -> bytes:
    """Assemble the 14,181-byte room data pack at $D4:8000."""
    buf = bytearray()

    def append(name, chunk):
        if len(buf) != DATA_OFFSETS[name]:
            raise ValueError(f"room 1C5: wrong offset for {name}")
        buf.extend(chunk)

    for gid, ptr, size in ((0x23A, EXGFX_23A_PTR, 3099),
                           (0x239, EXGFX_239_PTR, 3250),
                           (0x23C, EXGFX_23C_PTR, 2655)):
        if graphics_pointer(cheap_rom, gid) != ptr:
            raise ValueError(f"room 1C5: ExGFX {gid:03X} pointer differs")
        decoded, raw = lz2(cheap_rom, ptr, limit=0x10000)
        if len(decoded) != 4096 or len(raw) != size:
            raise ValueError(f"room 1C5: ExGFX {gid:03X} length differs")
        append(f"exgfx_{gid:03x}", raw)

    def read(address, size):
        offset = lorom(address)
        data = cheap_rom[offset:offset + size]
        if len(data) != size:
            raise ValueError(f"room 1C5: short read at {address:06X}")
        return data

    append("pal_1c5", read(PAL_1C5_PTR, 514))
    layer = read(L1_1C5_PTR, 546)
    if layer[-4:] != bytes.fromhex("406044ff"):
        raise ValueError("room 1C5: unexpected Layer 1 song command")
    # Map legacy song $43 to recipient slot $59 (object parameters $44 and $5A).
    append("l1_1c5", layer[:-4] + bytes.fromhex("40605aff"))
    layer2 = read(L2_1C5_PTR, 16)
    sprites = read(SPR_1C5_PTR, 5)
    if layer2.hex() != "ff00ff00ff00ff00ff00ff00df00ffff" or sprites.hex() != "00e83000ff":
        raise ValueError("room 1C5: unexpected Layer 2 or sprite list")
    append("l2_1c5", layer2)
    append("spr_1c5", sprites)

    for name, rom, digest in (("jp_gfx02a", cheap_rom, JP_GFX02A_SHA),
                              ("en_gfx02a", r45_rom, EN_GFX02A_SHA)):
        gfx, _ = lz2(rom, graphics_pointer(rom, 0x2A), limit=0x10000)
        verify(gfx, dict(size=2048, sha256=digest), name)
        append(name, gfx)
    if len(buf) != DATA_PACK_SIZE:
        raise ValueError("room 1C5: wrong data pack length")
    return bytes(buf)
