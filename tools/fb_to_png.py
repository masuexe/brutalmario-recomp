#!/usr/bin/env python3
"""Convert a host framebuffer BMP dump to a PNG image."""
import struct
import sys
import zlib
from pathlib import Path


def read_bmp(path, *, widescreen=False):
    """Return top-down RGB rows, optionally enforcing bm_ws_write_bmp's layout."""
    data = Path(path).read_bytes()
    if len(data) < 54 or data[:2] != b'BM':
        raise ValueError(f'{path}: invalid BMP header')
    size, offset, dib, width, height, planes, bits, compression, image_size = (
        struct.unpack_from('<I4xIIiiHHII', data, 2))
    if (dib < 40 or offset < 14 + dib or width <= 0 or height == 0 or
            planes != 1 or bits not in (24, 32) or compression != 0):
        raise ValueError(f'{path}: unsupported BMP layout')
    step = bits // 8
    stride = (width * step + 3) & ~3
    payload = stride * abs(height)
    if len(data) < offset + payload:
        raise ValueError(f'{path}: truncated BMP pixels')
    if widescreen:
        if bits != 32 or height > 0 or offset != 54:
            raise ValueError(f'{path}: expected a top-down 32-bit widescreen BMP')
        if size != len(data) or image_size != payload or offset + payload != size:
            raise ValueError(f'{path}: inconsistent widescreen BMP size')

    rows = []
    for start in range(offset, offset + payload, stride):
        line = data[start:start + width * step]
        rgb = bytearray(width * 3)
        rgb[0::3], rgb[1::3], rgb[2::3] = line[2::step], line[1::step], line[0::step]
        rows.append(bytes(rgb))
    if height > 0:
        rows.reverse()
    return width, abs(height), rows


def write_png(path, width, height, rows, scale=1, *, compression=9):
    def chunk(tag, payload):
        return (struct.pack('>I', len(payload)) + tag + payload +
                struct.pack('>I', zlib.crc32(tag + payload) & 0xFFFFFFFF))
    raw = bytearray()
    for row in rows:
        if scale == 1:
            raw += b'\x00' + row
        else:
            wide = b''.join(row[i:i + 3] * scale for i in range(0, len(row), 3))
            for _ in range(scale):
                raw += b'\x00' + wide
    png = (b'\x89PNG\r\n\x1a\n' +
           chunk(b'IHDR', struct.pack('>IIBBBBB', width * scale,
                                      height * scale, 8, 2, 0, 0, 0)) +
           chunk(b'IDAT', zlib.compress(bytes(raw), compression)) + chunk(b'IEND', b''))
    Path(path).write_bytes(png)


def main():
    args = sys.argv[1:]
    if not args:
        raise SystemExit('usage: fb_to_png.py IN.bmp [OUT.png] [scale]')
    source = Path(args[0])
    target = Path(args[1]) if len(args) > 1 else source.with_suffix('.png')
    scale = int(args[2]) if len(args) > 2 else 1
    width, height, rows = read_bmp(source)
    write_png(target, width, height, rows, scale)
    print(target)


if __name__ == '__main__':
    main()
