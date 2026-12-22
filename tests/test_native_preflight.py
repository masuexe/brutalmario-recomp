"""Catalog, preparation, host and package checks for the PC restoration line."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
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
import product_history as product
from restore_star_world_1 import lorom


R46 = "demo11-native-product-r46"
R51 = "demo11-native-product-r51"
R52 = "demo11-native-product-r52"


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
        self.assertEqual(audit.RESTORATIONS[R52]['binary'],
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
        later = recipes[R52]['music_region_pack']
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
            with patch.object(audit, 'ROOT', root), patch.object(audit, 'catalog', return_value={R52: {}}), \
                 patch.object(product, 'Preparation') as plan:
                plan.return_value.inputs = {missing: ('absent', pin), wrong: ('altered', pin)}
                issues = audit.inspect(R52, 'prepare', R51)['issues']
                plan.return_value.validate.assert_not_called()
            self.assertEqual(len(issues), 2)
            self.assertIn('missing.bin', issues[0])
            self.assertIn('SHA-256 mismatch', issues[1])
            self.assertEqual(wrong.read_bytes(), b'bad')
            self.assertFalse(missing.exists())

    def test_frozen_r52_inputs_have_one_source_per_pack(self):
        paths = {name: path for path, (name, _) in product.Preparation(R52).inputs.items()}
        self.assertEqual(len(paths), 72)
        self.assertEqual(paths['ROM'].parent.name, R51)
        self.assertEqual(paths['BM_NATIVE_CONTENT_PACK'].parent.name, R51)
        self.assertEqual(paths['BM_LANG_R47_DATA_PACK'].parent.name, 'lang-r47-v2')
        self.assertEqual(paths['BM_SPRITE_GRAPHICS_PACK'].parent.name, 'sprite-graphics-175-obj')

    def test_range_inputs_exclude_intermediates_and_generated_language_packs(self):
        plan = product.Preparation(R52, R46)
        self.assertEqual([v for v, _ in plan.steps], list(range(47, 53)))
        self.assertEqual(len(plan.inputs), 73)
        self.assertEqual(len(plan.outputs), 6 * 72 + 4)
        self.assertFalse(plan.inputs.keys() & plan.outputs.keys())
        self.assertEqual({path.parent.name for path in plan.inputs if path.name == "rom.sfc"},
                         {R46, "demo7", "boss", "demo-only-1"})
        self.assertEqual([len(product.Preparation(f"demo11-native-product-r{v}").inputs)
                          for v in range(47, 53)], [71, 72, 72, 73, 73, 72])

    def test_unsupported_and_backwards_ranges_are_rejected(self):
        for target, base in [(R46, None), (R52, R52), (R51, R52), (R52, 'demo-only-1')]:
            with self.subTest(target=target, base=base), self.assertRaises(ValueError):
                product.Preparation(target, base)
        with self.assertRaisesRegex(ValueError, 'requires --stage prepare'):
            audit.inspect(R52, 'build', R46)

    def test_recipe_and_symbol_drift_cannot_be_silently_repaired(self):
        cfg, pairs = native_runtime.native_sprite_gap.settings(R52)
        parent, _ = native_runtime.native_sprite_gap.settings(R51)
        cfg['native_sprite_gap']['extra_packs'][0]['source'] += '-other'
        with self.assertRaisesRegex(ValueError, 'external pack'):
            product.check_recipe(52, cfg, parent, pairs)
        cfg, pairs = native_runtime.native_sprite_gap.settings(R52)
        cfg['code_patches'] = [{'address': '000000'}]
        with self.assertRaisesRegex(ValueError, 'patch records'):
            product.check_recipe(52, cfg, parent, pairs)
        cfg['code_patches'] = []
        with patch.object(Path, 'read_text', side_effect=['parent', 'unrelated']):
            with self.assertRaisesRegex(ValueError, 'symbols'):
                product.check_recipe(52, cfg, parent, pairs)

    def test_clean_range_replay_and_late_conflicts_under_optimized_python(self):
        plan = product.Preparation(R52, R46)
        cart = ROOT / 'local/upstream/snesrecomp/runner/src/snes/cart.c'
        if not all(p.is_file() for p in [cart, *plan.inputs]):
            self.skipTest('requires verified r46 packs, official donors and cartridge source')
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for folder in ('config', 'tools', 'recomp', 'patches'):
                shutil.copytree(ROOT / folder, root / folder, ignore=shutil.ignore_patterns('__pycache__'))
            for src in [cart, *plan.inputs]:
                dst = root / src.relative_to(ROOT)
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(src, dst)

            def run(*args):
                return subprocess.run([sys.executable, '-B', '-O', *args], cwd=root,
                                      capture_output=True, text=True)

            def snapshot():
                return {p.relative_to(root): hashlib.sha256(p.read_bytes()).digest()
                        for p in root.rglob('*') if p.is_file()}

            args = ['--target', R52, '--from-target', R46]
            initial = snapshot()
            check = run('tools/native_preflight.py', '--stage', 'prepare', '--json', *args)
            self.assertEqual(check.returncode, 0, check.stdout + check.stderr)
            self.assertEqual(len(json.loads(check.stdout)['steps']), 6)
            self.assertEqual(initial, snapshot())

            # A late failure must leave even the first language module absent.
            receipt = root / 'local/restoration' / R52 / 'input-manifest.json'
            receipt.parent.mkdir(parents=True)
            receipt.write_text('{}')
            ref = root / 'local/content-versions/demo-only-1/rom.sfc'
            original = ref.read_bytes()
            ref.write_bytes(original[:-1] + bytes([original[-1] ^ 1]))
            for failure in ('demo-only-1', 'historical receipt'):
                before = snapshot()
                result = run('tools/prepare_product.py', *args)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(failure, result.stderr)
                self.assertEqual(before, snapshot())
                ref.write_bytes(original)
            receipt.unlink()
            result = run('tools/prepare_product.py', *args)
            self.assertEqual(result.returncode, 0, result.stderr)
            for path, pin in plan.outputs.items():
                data = (root / path.relative_to(ROOT)).read_bytes()
                self.assertEqual(len(data), pin['size'])
                self.assertEqual(hashlib.sha256(data).hexdigest(), pin['sha256'])
            prepared = snapshot()
            self.assertEqual(initial, {p: prepared[p] for p in initial})
            for v in range(47, 53):
                target = f'demo11-native-product-r{v}'
                args = ['--target', target]
                if target == R52:
                    args.extend(['--from-target', R51])
                result = run('tools/prepare_product.py', *args)
                self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(prepared, snapshot())

    def test_package_and_windows_match_the_original_runtime(self):
        if not (ROOT / 'local/restoration' / R52 / 'rom.sfc').is_file():
            self.skipTest('requires prepared r52 assets')
        original = {}
        native_runtime.native_sprite_gap.environment(R52, original)
        packed = build_smw_delta.collect_target_packs(R52)
        self.assertEqual([(p['variable'], str(p['source_path'])) for p in packed], list(original.items()))
        with patch.object(play_windows_target, 'win', side_effect=str):
            self.assertEqual(play_windows_target.pack_environment(R52), original)
        self.assertEqual(len(original), 71)
