#!/usr/bin/env python3
"""Stage the active product from its pinned BMPT file or replay an explicit historical range."""
import argparse
import json
from pathlib import Path
import tempfile

import build_smw_delta as delta
import native_runtime
import native_sprite_gap
from prepare_rom import verify
from restoration_targets import ACTIVE_PRODUCT, add_product_target
from restore_star_world_1 import sha

ROOT = Path(__file__).resolve().parents[1]


def add_input_options(parser):
    parser.add_argument("--from-target", help="replay recipes from an already prepared ancestor")
    parser.add_argument("--base-rom", type=Path, help="US SMW base file, with or without copier header")
    parser.add_argument("--patch", type=Path, help="brutalmario.bmpatch from the active public beta")


def plan(target, from_target=None, base_rom=None, patch=None):
    if target == ACTIVE_PRODUCT and from_target is None:
        return ActivePreparation(base_rom, patch)
    if base_rom is not None or patch is not None:
        raise ValueError("--base-rom and --patch apply only to the active product without --from-target")
    from product_history import Preparation
    return Preparation(target, from_target)


class ActivePreparation:
    """Reconstruct the release assets without consulting any previous product."""

    def __init__(self, base_rom=None, patch=None):
        self.base = base_rom or ROOT.parent / "roms/Super Mario World (U) [!].smc"
        self.patch = patch or ROOT / "local/inputs/active/brutalmario.bmpatch"
        self.directory = ROOT / "local/restoration" / ACTIVE_PRODUCT
        self.pin = json.loads((ROOT / "config/products/active.json").read_text())
        if self.pin["target"] != ACTIVE_PRODUCT:
            raise ValueError("active release pin differs from ACTIVE_PRODUCT")
        if self.base == self.patch:
            raise ValueError("the base ROM and patch must be separate files")
        self.inputs = {
            self.base: ("US SMW", dict(size=delta.BASE_SIZE, sha256=delta.BASE_SHA256)),
            self.patch: ("BMPT", self.pin["patch"]),
        }

    def decode(self):
        base = delta.normalize_base_rom(self.base.read_bytes())
        patch = self.patch.read_bytes()
        verify(patch, self.pin["patch"], "active BMPT")
        decoded = delta.apply_patch_bytes(base, patch)

        recipe = ROOT / "config/restorations" / f"{ACTIVE_PRODUCT}.json"
        symbols = ROOT / "recomp/targets" / ACTIVE_PRODUCT / "symbols.toml"
        if sha(recipe.read_bytes()) != self.pin["recipe_sha256"] or sha(symbols.read_bytes()) != self.pin["symbols_sha256"]:
            raise ValueError("active recipe or symbols differ from the reviewed release")
        if native_runtime.provider(ACTIVE_PRODUCT) is not native_sprite_gap:
            raise ValueError("unexpected active content provider")
        cfg = json.loads(recipe.read_text())
        packs = native_runtime.product_packs(ACTIVE_PRODUCT)
        expected = {"data/rom.sfc": cfg["output"]}
        for pack in packs:
            expected["data/packs/" + pack["pack_file"]] = pack
        if (len(packs) != self.pin["pack_count"] or len(expected) != 1 + len(packs)
                or decoded.keys() != expected.keys()):
            raise ValueError("BMPT file list differs from active recipe")

        # Only filenames from the pinned recipe can become output paths.
        files = {}
        for relative, pin in expected.items():
            name = "rom.sfc" if relative == "data/rom.sfc" else pin["pack_file"]
            if not name or name in (".", "..", "input-manifest.json") or "/" in name or "\\" in name or name in files:
                raise ValueError(f"invalid or duplicate output name {name!r}")
            verify(decoded[relative], pin, relative)
            files[name] = decoded[relative]
        receipt = dict(config=cfg, content=native_sprite_gap.identity(ACTIVE_PRODUCT),
                       module_receipt_sha256={})
        files["input-manifest.json"] = (json.dumps(receipt, indent=2) + "\n").encode()
        return files

    def validate(self):
        files = self.decode()
        if self.directory.is_symlink():
            raise ValueError(f"refusing symlink at {self.directory}")
        if self.directory.exists():
            for name, data in files.items():
                path = self.directory / name
                if path.is_symlink() or not path.is_file() or path.read_bytes() != data:
                    raise ValueError(f"incomplete or differing output at {path}, use a fresh workspace")
        return files

    def prepare(self):
        files = self.validate()
        if not self.directory.exists():
            parent = self.directory.parent
            parent.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryDirectory(dir=parent) as tmp:
                for name, data in files.items():
                    (Path(tmp) / name).write_bytes(data)
                Path(tmp).rename(self.directory)
        print(f"Verified {ACTIVE_PRODUCT}: rom_sha256={sha(files['rom.sfc'])}, packs={len(files)-2}")


def prepare(target=ACTIVE_PRODUCT, from_target=None, base_rom=None, patch=None):
    plan(target, from_target, base_rom, patch).prepare()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    add_product_target(parser)
    add_input_options(parser)
    args = parser.parse_args()
    try:
        prepare(args.target, args.from_target, args.base_rom, args.patch)
    except (OSError, ValueError, KeyError) as exc:
        parser.error(str(exc))
