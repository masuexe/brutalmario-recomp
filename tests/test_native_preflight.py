"""Catalog, preparation, host and package checks for the PC restoration line."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))

import build_smw_delta
import native_preflight as audit
import native_runtime
import play_windows_target
import prepare_product_r52 as r52
from restore_star_world_1 import lorom


class CatalogTests(unittest.TestCase):
    def test_all_registered_targets_have_recipes_and_consistent_pins(self):
        recipes = audit.catalog()
        self.assertEqual(set(recipes), set(audit.RESTORATIONS))
        for target in recipes:
            with self.subTest(target=target):
                native_runtime.provider(target)
        for missing in ['demo11-native-room10c2', 'demo11-gfx-boss80',
                        'demo11-native-product-r4', 'demo11-native-product-r23']:
            self.assertNotIn(missing, recipes)
        self.assertEqual(audit.RESTORATIONS['demo11-native-product-r14']['binary'],
                         'BrutalMarioDemo11NativeProductR14SNESRecomp')
        self.assertEqual(audit.RESTORATIONS[r52.TARGET]['binary'],
                         'BrutalMarioDemo11ProductR52SNESRecomp')

    def test_rom_ancestry_is_independent_of_content_parent(self):
        recipes = audit.catalog()
        r43 = 'demo11-native-product-r43'
        self.assertEqual(recipes[r43]['parent_restoration'], 'demo11-native-product-r42')
        self.assertEqual(audit.lineage(recipes, r43)[1], 'demo11-native-product-r22')

    def test_missing_parent_mismatched_pin_and_cycle(self):
        pin = dict(size=2, sha256='a' * 64)
        recipes = {'one': dict(output=pin, base_restoration='two', base_output=pin)}
        with self.assertRaisesRegex(ValueError, 'missing base'):
            audit.lineage(recipes, 'one')
        recipes['two'] = dict(output=dict(pin, size=1))
        with self.assertRaisesRegex(ValueError, 'base_output'):
            audit.lineage(recipes, 'one')
        recipes['two'] = dict(output=pin, base_restoration='one', base_output=pin)
        with self.assertRaisesRegex(ValueError, 'cyclic'):
            audit.lineage(recipes, 'one')

    def test_earlier_product_cannot_compile_with_later_music_map(self):
        recipes = audit.catalog()
        earlier = recipes['demo11-native-product-r37']['music_region_pack']
        later = recipes[r52.TARGET]['music_region_pack']
        with self.assertRaisesRegex(ValueError, 'music regions'):
            native_runtime.verify_music_manifest(dict(earlier, manifest=later['manifest']))

    def test_legacy_music_pilot_replays_against_the_pinned_base(self):
        cfg = audit.catalog()['demo11-music-pack']
        base = ROOT / 'local/restoration' / cfg['base_restoration'] / 'rom.sfc'
        if not base.is_file():
            self.skipTest('requires the historical music retarget ROM')
        image = bytearray(base.read_bytes())
        self.assertEqual(hashlib.sha256(image).hexdigest(), cfg['base_output']['sha256'])
        regions = cfg['music_region_pack']['regions']
        track, = cfg['music_tracks_extra']
        self.assertEqual(track['id'], regions[0]['slot'])
        self.assertEqual(track['allocation'], {k: regions[0][k] for k in ('offset', 'size')})
        for block in regions:
            start, size = block['offset'], block['size']
            self.assertEqual(hashlib.sha256(image[start:start + size]).hexdigest(),
                             block['source_block_sha256'])
            image[start:start + size] = bytes(size)
        offset = int(track['pointer_address'], 16)
        self.assertEqual(offset, lorom(0x0FE000) + int(track['id'], 16) * 3)
        self.assertEqual(image[offset:offset + 3].hex(), track['before'])
        self.assertEqual(lorom(int(track['pointer'], 16)), regions[0]['offset'] + 8)
        image[offset:offset + 3] = bytes.fromhex(track['pointer'])
        self.assertEqual(hashlib.sha256(image).hexdigest(), cfg['output']['sha256'])

    def test_each_music_block_matches_its_product(self):
        checked = 0
        for target, cfg in audit.catalog().items():
            region = cfg.get('music_region_pack')
            if not region:
                continue
            path = ROOT / 'local/restoration' / target / region['pack_file']
            if not path.is_file():
                continue
            with self.subTest(target=target):
                data = path.read_bytes()
                self.assertEqual(hashlib.sha256(data).hexdigest(), region['pack_sha256'])
                cursor = 0
                for block in region['regions']:
                    end = cursor + block['size']
                    self.assertEqual(hashlib.sha256(data[cursor:end]).hexdigest(), block['block_sha256'])
                    cursor = end
                self.assertEqual(cursor, len(data))
                checked += 1
        if not checked:
            self.skipTest('requires prepared music packs')


class NativeInputTests(unittest.TestCase):
    def test_missing_and_corrupt_sources_reported_together_without_writes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            missing = root / 'missing.bin'
            wrong = root / 'wrong.bin'
            wrong.write_bytes(b'bad')
            pin = dict(size=3, sha256=hashlib.sha256(b'abc').hexdigest())
            files = [('absent', missing, pin), ('altered', wrong, pin)]
            with patch.object(audit, 'ROOT', root), patch.object(audit, 'catalog', return_value={r52.TARGET: {}}), \
                 patch.object(r52, 'preparation_inputs', return_value=files), patch.object(native_runtime, 'provider'):
                issues = audit.inspect(r52.TARGET, 'prepare')['issues']
            self.assertEqual(len(issues), 2)
            self.assertIn('missing.bin', issues[0])
            self.assertIn('SHA-256 mismatch', issues[1])
            self.assertEqual(wrong.read_bytes(), b'bad')
            self.assertFalse(missing.exists())

    def test_frozen_r52_inputs_have_one_source_per_pack(self):
        paths = {name: path for name, path, _ in r52.preparation_inputs()}
        self.assertEqual(len(paths), 72)
        self.assertEqual(paths['ROM'].parent.name, r52.PARENT)
        self.assertEqual(paths['BM_NATIVE_CONTENT_PACK'].parent.name, r52.PARENT)
        self.assertEqual(paths['BM_LANG_R47_DATA_PACK'].parent.name, 'lang-r47-v2')
        self.assertEqual(paths['BM_SPRITE_GRAPHICS_PACK'].parent.name, 'sprite-graphics-175-obj')

    def test_package_and_windows_match_the_original_runtime(self):
        if not (ROOT / 'local/restoration' / r52.TARGET / 'rom.sfc').is_file():
            self.skipTest('requires prepared r52 assets')
        original = {}
        native_runtime.native_sprite_gap.environment(r52.TARGET, original)
        packed = build_smw_delta.collect_target_packs(r52.TARGET)
        self.assertEqual([(p['variable'], str(p['source_path'])) for p in packed], list(original.items()))
        with patch.object(play_windows_target, 'win', side_effect=str):
            self.assertEqual(play_windows_target.pack_environment(r52.TARGET), original)
        self.assertEqual(len(original), 71)
