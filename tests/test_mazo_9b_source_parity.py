#!/usr/bin/env python3
"""Compare the room 190 preview state between the mazo donor and native product."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))

from capture_fixtures import capture_dir


def state(directory, tag):
    data = (directory / (tag + '.wram.bin')).read_bytes()
    return (data[0x100], data[0x10B] | data[0x10C] << 8,
            data[0x94] | data[0x95] << 8, data[0x96] | data[0x97] << 8,
            data[0x0D85], data[0x0D8F])


class Mazo9bParityTests(unittest.TestCase):
    def test_preview_state_matches(self):
        for version, tags in (('v1', ('fight180', 'fight600')),
                              ('v2', ('fight180', 'fight240', 'fight600'))):
            donor = capture_dir(f'mazo-9b-entry-{version}-donor')
            native = capture_dir(f'mazo-9b-entry-{version}-native')
            with self.subTest(version=version):
                if not donor.is_dir() or not native.is_dir():
                    self.skipTest(f'missing {version} room 190 captures')
                for tag in tags:
                    self.assertEqual(state(donor, tag), state(native, tag), tag)

    def test_preview_holds_full_health(self):
        donor = capture_dir('mazo-9b-entry-v1-donor')
        if not (donor / 'castle_idle.wram.bin').is_file():
            self.skipTest('missing room 190 idle capture')
        mode, room, _x, _y, first, second = state(donor, 'castle_idle')
        self.assertEqual((mode, room, first, second), (0x14, 0x190, 64, 64))


if __name__ == '__main__':
    unittest.main()
