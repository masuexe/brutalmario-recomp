"""Exercise historical sprite acceptance rules without the private ROMs."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import qualify_demo11_sprite_batches as batches


class SpriteBatchTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def test_capture_requires_the_reviewed_rom_and_script(self):
        route = self.root / 'input.script'
        route.write_bytes(b'wait 1\n')
        digest = batches.sha(route.read_bytes())
        receipt = dict(rom_sha256='current', target_manifest={'output': {'sha256': 'current'}},
                       script_sha256=digest, frontend_sha256=batches.FRONTEND,
                       core_sha256=batches.CORE, reference_core_options='defaults')
        path = self.root / 'receipt.json'
        path.write_text(json.dumps(receipt))
        with patch.object(batches, 'capture_dir', return_value=self.root):
            self.assertEqual(batches.capture('fixed', 'current', digest), self.root)
            with self.assertRaisesRegex(ValueError, 'ROM differs'):
                batches.capture('fixed', 'other', digest)
            route.write_bytes(b'wait 2\n')
            receipt['script_sha256'] = batches.sha(route.read_bytes())
            path.write_text(json.dumps(receipt))
            with self.assertRaisesRegex(ValueError, 'script differs'):
                batches.capture('fixed', 'current', digest)

    def test_presence_check_still_requires_complete_wram_in_the_right_room(self):
        path = self.root / 'active.wram.bin'
        body = bytearray(131072)
        body[0x100], body[0x10B] = 0x12, 0x94
        path.write_bytes(body)
        batches.wram(self.root, 'active', 0x94, modes=None)
        with self.assertRaisesRegex(ValueError, 'gameplay'):
            batches.wram(self.root, 'active', 0x94)
        with self.assertRaisesRegex(ValueError, 'wrong room'):
            batches.wram(self.root, 'active', 0x95, modes=None)
        path.write_bytes(body[:-1])
        with self.assertRaisesRegex(ValueError, 'size'):
            batches.wram(self.root, 'active', 0x94, modes=None)

    def test_boss_sprites_must_stay_active_only_in_the_port(self):
        fixed = self.root / 'fixed'
        fixed.mkdir()
        body = bytearray(131072)
        body[0x100], body[0x10B] = 0x14, 0xCC
        body[0x1AB9E:0x1ABA0] = bytes([0x63, 0x65])
        body[0x14C8:0x14CA] = bytes([8, 8])
        for directory in (self.root, fixed):
            (directory / 'active.wram.bin').write_bytes(body)
        (fixed / 'later.wram.bin').write_bytes(body)
        body[0x14C8:0x14CA] = bytes([0, 0])
        (self.root / 'later.wram.bin').write_bytes(body)
        batches.check_activity(self.root, fixed, 0xCC, (0x63, 0x65))
        body[0x14C8] = 8
        (fixed / 'later.wram.bin').write_bytes(body)
        with self.assertRaisesRegex(ValueError, 'later sprite 65'):
            batches.check_activity(self.root, fixed, 0xCC, (0x63, 0x65))
        (self.root / 'later.wram.bin').write_bytes(body)
        with self.assertRaisesRegex(ValueError, 'later sprite 63'):
            batches.check_activity(self.root, fixed, 0xCC, (0x63, 0x65))

    def test_remaining_free_uses_the_reviewed_frame_and_hud_per_room(self):
        for room in (0x89, 0x62, 0x96, 0x7C):
            body = bytearray(131072)
            body[0x100], body[0x10B] = 0x14, room
            tag = 'active' if room == 0x96 else 'later'
            for suffix in ('base', 'free'):
                directory = self.root / f'remfree-{room:02X}-{suffix}'
                directory.mkdir()
                (directory / 'active.wram.bin').write_bytes(body)
                frame = bytearray(256 * 224 * 4)
                if suffix == 'free':
                    frame[24 * 1024] = 1
                    if room == 0x7C:
                        frame[0] = 1
                (directory / f'{tag}.fb.bgrx').write_bytes(frame)
        with patch.object(batches, 'capture', side_effect=lambda name, *_: self.root / name):
            batches.check_rooms('remaining-free', 'base', 'target')
            path = self.root / 'remfree-89-free/later.fb.bgrx'
            path.write_bytes(b'\x01' + path.read_bytes()[1:])
            with self.assertRaisesRegex(ValueError, 'HUD changed'):
                batches.check_rooms('remaining-free', 'base', 'target')

    def test_gameplay_and_hud_compare_only_color_channels(self):
        fixed = self.root / 'fixed'
        fixed.mkdir()
        frame = bytearray(256 * 224 * 4)
        (self.root / 'active.fb.bgrx').write_bytes(frame)
        path = fixed / 'active.fb.bgrx'
        frame[24 * 1024 + 3] = 1
        path.write_bytes(frame)
        with self.assertRaisesRegex(ValueError, 'did not change'):
            batches.check_frame(self.root, fixed, 'active', same_hud=False)
        frame[24 * 1024] = 1
        path.write_bytes(frame)
        batches.check_frame(self.root, fixed, 'active', same_hud=True)
        frame[24 * 1024 - 2] = 1
        path.write_bytes(frame)
        batches.check_frame(self.root, fixed, 'active', same_hud=False)
        with self.assertRaisesRegex(ValueError, 'HUD changed'):
            batches.check_frame(self.root, fixed, 'active', same_hud=True)

    def test_fourth_batch_checks_both_halves_of_the_patch(self):
        item = dict(source_offset=0, destination_offset=1, size=1, sha256=batches.sha(b'a'),
                    pointer_offset=2, pointer_before=b'123456'.hex(), pointer_after=b'abcdef'.hex())
        base, rom = b'a0123456', b'\0aabcdef'
        batches.check_relocation(item, base, rom, [], paired=True)
        with self.assertRaisesRegex(ValueError, 'pointer result'):
            batches.check_relocation(item, base, rom[:-1] + b'g', [], paired=True)
        with self.assertRaisesRegex(ValueError, 'outside'):
            batches.check_relocation(item, base, b'x' + rom[1:], [], paired=True)
