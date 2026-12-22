"""Select the native content provider once for builds, captures and play."""
import json
from pathlib import Path

import native_content
import native_mazo
import native_seven
import native_seven_child
import native_sprite
import native_sprite_gap
import native_sprite_graphics
from prepare_rom import verify

ROOT = Path(__file__).resolve().parents[1]


def provider(target):
    if target in ('demo-1-1', 'demo-only-1'):
        return None
    cfg = json.loads((ROOT / 'config/restorations' / (target + '.json')).read_text())
    if cfg['id'] != target or cfg['schema'] != 1:
        raise ValueError(f'{target}: restoration identity differs')
    if 'music_region_pack' in cfg:
        verify_music_manifest(cfg['music_region_pack'])
    providers = {
        'native_content': native_content,
        'native_sprite': native_sprite,
        'native_seven_child': native_seven_child,
        'native_seven': native_seven,
        'native_sprite_gap': native_sprite_gap,
    }
    selected = [module for key, module in providers.items() if key in cfg]
    if len(selected) > 1:
        raise ValueError(f'{target}: conflicting native providers')
    if not selected:
        return None
    # Mazo recipes share the native_seven key but use a different manifest format.
    if selected[0] is native_seven and native_mazo.settings(target):
        return native_mazo
    return selected[0]


def verify_music_manifest(region):
    """The host compiles this separate file while packagers use the recipe."""
    manifest = ROOT / region['manifest']
    spec = json.loads(manifest.read_text())
    expected = dict(size=region['pack_size'], sha256=region['pack_sha256'])
    blocks = [{k: entry[k] for k in ('offset', 'size', 'block_sha256')}
              for entry in region['regions']]
    if (spec['schema'] != 1 or spec['id'] != region['id'] or
            spec['pack_file'] != region['pack_file'] or spec['payload'] != expected or
            spec['regions'] != blocks or sum(b['size'] for b in blocks) != expected['size']):
        raise ValueError(f'{manifest}: music regions or payload differ from recipe')


def product_packs(target):
    """Return pinned packs in launcher/manifest order, without reading payloads."""
    settings = native_sprite_gap.settings(target)
    if settings is None:
        raise ValueError(f'{target}: expected a sprite-gap product recipe')
    cfg, _ = settings
    packs = native_sprite_gap.packs(target)
    region = cfg.get('music_region_pack')
    if region:
        verify_music_manifest(region)
        packs.append(dict(variable='BM_NATIVE_CONTENT_PACK', pack_file=region['pack_file'],
                          size=region['pack_size'], sha256=region['pack_sha256']))
    packs.extend(native_sprite_graphics.packs(target))
    if len({p['variable'] for p in packs}) != len(packs):
        raise ValueError(f'{target}: duplicate pack variable')
    return packs


def verified_product_packs(target):
    directory = ROOT / 'local/restoration' / target
    for pack in product_packs(target):
        path = directory / pack['pack_file']
        verify(path.read_bytes(), pack, pack['variable'])
        yield pack, path


def mount(module, target, env):
    if module is native_sprite_gap:
        env.update({pack['variable']: str(path) for pack, path in verified_product_packs(target)})
    elif module is native_content:
        spec = native_content.settings(target)[1]
        path = ROOT / 'local/restoration' / target / spec['pack_file']
        verify(path.read_bytes(), spec['payload'], 'native external pack')
        env['BM_NATIVE_CONTENT_PACK'] = str(path)
    elif module is not None:
        module.environment(target, env)
