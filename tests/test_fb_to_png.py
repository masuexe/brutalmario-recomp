"""Check the two BMP formats emitted by the native host without a game build."""
from pathlib import Path
import struct
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from fb_to_png import read_bmp


def bmp(height, bits, pixels):
    return struct.pack("<2sI4xIIiiHHII16x", b"BM", 54 + len(pixels), 54, 40,
                       1, height, 1, bits, 0, len(pixels)) + pixels


class FramebufferTests(unittest.TestCase):
    # One pixel and one padding or unused byte per row.
    red = b"\x00\x00\xff\x7f"
    blue = b"\xff\x00\x00\x01"

    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "title.bmp"

    def test_rgb_rows_ignore_padding_and_unused_channel(self):
        expected = (1, 2, [b"\xff\x00\x00", b"\x00\x00\xff"])
        self.path.write_bytes(bmp(2, 24, self.blue + self.red))
        self.assertEqual(read_bmp(self.path), expected)
        with self.assertRaises(ValueError):
            read_bmp(self.path, widescreen=True)
        self.path.write_bytes(bmp(-2, 32, self.red + self.blue))
        self.assertEqual(read_bmp(self.path, widescreen=True), expected)

    def test_reject_invalid_widescreen_dump(self):
        valid = bmp(-2, 32, self.red + self.blue)
        for name, offset in (("magic", 0), ("file size", 2), ("offset", 10),
                             ("DIB size", 14), ("width", 18), ("planes", 26),
                             ("depth", 28), ("compression", 30), ("image size", 34)):
            with self.subTest(name=name):
                data = bytearray(valid)
                data[offset] ^= 1
                self.path.write_bytes(data)
                with self.assertRaisesRegex(ValueError, "title.bmp"):
                    read_bmp(self.path, widescreen=True)
        for data in (valid[:53], valid[:-1], valid + b"x", bmp(2, 32, self.blue + self.red)):
            with self.subTest(length=len(data)):
                self.path.write_bytes(data)
                with self.assertRaisesRegex(ValueError, "title.bmp"):
                    read_bmp(self.path, widescreen=True)


if __name__ == "__main__":
    unittest.main()
