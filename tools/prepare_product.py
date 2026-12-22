#!/usr/bin/env python3
"""Prepare one frozen product or a consecutive range from a verified parent."""
import argparse
import json
from pathlib import Path

import audit_localization
import native_runtime
import native_sprite_gap
import prepare_product_r47 as r47
import prepare_product_r49 as r49
from prepare_rom import verify
from restoration_targets import RESTORATIONS, add_product_target
from restore_star_world_1 import lorom, sha, write_verified

ROOT = Path(__file__).resolve().parents[1]
PREFIX = "demo11-native-product-r"
R51_SHA = "be82cf49edd22a975fbce35ac7d570260494fc7812715fd2862f497504ce5948"
ROM_SHA = {
    46: r47.R46_SHA,
    47: "2123f5e3415364d3a5def92b8ac3ab1f581ec68f0cf6469ffda12f4a9da80b0a",
    48: r49.R48_SHA,
    49: r49.R48_SHA,
    50: "81ef0720233c18a2fa687f3d0d69768ce7c94904e21f00cceaed5379e88909a4",
    51: R51_SHA,
    52: R51_SHA,
}
TARGETS = {f"{PREFIX}{v}": v for v in ROM_SHA}
MUSIC_SHA = "b054d450165eb0f4a32f7a15f2f6c65e41389616da8a336b42bf9ec9bb032c47"
SAVE = bytes.fromhex("00000200020068009801680098010600190006001900")
MUSIC = bytes.fromhex("1e232225292726")
# These slots were compared to official donors when the recipes were reviewed.
REFERENCES = {
    50: ("demo7", [(lorom(0x009EF0), SAVE)]),
    51: ("demo-only-1", [(lorom(0x048D8A), MUSIC), (lorom(0x04DBC8), MUSIC)]),
}
LANGUAGE = {47: r47, 49: r49}


def revisions(target, from_target=None):
    end = TARGETS.get(target)
    if end is None or end <= 46:
        raise ValueError("product preparation supports r47 through r52")
    base = end - 1 if from_target is None else TARGETS.get(from_target)
    if base is None or base >= end:
        raise ValueError(f"expected a prepared parent from r46 through r{end-1}")
    return range(base + 1, end + 1)


def donor(name):
    if name == "boss":
        pin = json.loads((ROOT / "config/boss-donor.json").read_text())["output"]
    else:
        versions = json.loads((ROOT / "config/content-versions.json").read_text())["versions"]
        pin = next((v["output"] for v in versions if v["id"] == name), None)
    path, digest = audit_localization.PINNED_ROMS[name]
    if pin != {"size": 4194304, "sha256": digest}:
        raise ValueError(f"{name}: official ROM pin differs")
    return ROOT / "local" / path, pin


def check_recipe(version, cfg, parent, pairs):
    target, base = f"{PREFIX}{version}", f"{PREFIX}{version-1}"
    pin = {"size": 4194304, "sha256": ROM_SHA[version-1]}
    if (cfg["target"] != RESTORATIONS[target]["title"] or
            cfg["base_restoration"] != base or cfg["parent_restoration"] != base or
            cfg["base_output"] != pin or parent["output"] != pin or
            cfg["output"] != dict(pin, sha256=ROM_SHA[version]) or
            bool(cfg.get("native_enhancements")) != (version >= 52)):
        raise ValueError(f"{target}: unexpected parent, output or host settings")
    gap = cfg["native_sprite_gap"]
    if (gap["manifests"] != parent["native_sprite_gap"]["manifests"] or
            gap["frozen_manifests"] != [path for path, _ in pairs] or
            cfg["native_sprite_graphics"] != parent["native_sprite_graphics"] or
            cfg["music_region_pack"] != parent["music_region_pack"] or
            cfg["music_region_pack"]["pack_sha256"] != MUSIC_SHA):
        raise ValueError(f"{target}: frozen content changed")
    patches = gap["extra_patches"]
    if cfg["code_patches"] != [
        dict(address=f"{p['offset']:06X}", before=p["before"], after=p["after"], role=p["role"])
        for p in patches
    ] or (cfg["output"] == pin and patches):
        raise ValueError(f"{target}: inconsistent patch records")

    extras = parent["native_sprite_gap"]["extra_packs"]
    if version in LANGUAGE:
        lang = LANGUAGE[version]
        extras = [p for p in extras if p["variable"] not in (r47.DATA_PACK_VAR, r47.CODE_PACK_VAR)]
        extras.extend([
            dict(variable=r47.DATA_PACK_VAR, pack_file=r47.DATA_PACK_FILE,
                 address=f"{r47.DATA_PACK_ADDRESS:06X}", source=lang.PACK_SOURCE,
                 size=lang.EXPECTED_BMLG_SIZE, sha256=lang.EXPECTED_BMLG_SHA, executable=False),
            dict(variable=r47.CODE_PACK_VAR, pack_file=r47.CODE_PACK_FILE,
                 address=f"{r47.CODE_PACK_ADDRESS:06X}", source=lang.PACK_SOURCE,
                 size=r47.CODE_PACK_SIZE, sha256=r49.EXPECTED_CODE_SHA, executable=True),
        ])
    if gap["extra_packs"] != extras:
        raise ValueError(f"{target}: unexpected external pack change")
    symbols = ROOT / "recomp/targets"
    if version == 47:
        _, entries = r47.build_code_pack_and_entrypoints()
        if patches != r47.build_patches(entries):
            raise ValueError("r47 patches differ from language entry points")
        expected = r47.symbol_map(entries)
    else:
        expected = (symbols / base / "symbols.toml").read_text().replace(
            f"Product R{version-1}.", f"Product R{version}.", 1)
    if (symbols / target / "symbols.toml").read_text() != expected:
        raise ValueError(f"{target}: symbols differ")


def preview_rom(version, cfg, rom):
    """Verify the complete output and donor ranges before materializing any step."""
    target = cfg["id"]
    for patch in cfg["native_sprite_gap"]["extra_patches"]:
        offset = patch["offset"]
        before, after = bytes.fromhex(patch["before"]), bytes.fromhex(patch["after"])
        if (not before or offset < 0 or len(before) != len(after) or
                rom[offset:offset+len(before)] != before):
            raise ValueError(f"{target}: invalid patch at {offset:#x}")
        rom[offset:offset+len(after)] = after
    verify(rom, cfg["output"], target)
    if version in REFERENCES:
        name, ranges = REFERENCES[version]
        reference = donor(name)[0].read_bytes()
        for offset, expected in ranges:
            if (reference[offset:offset+len(expected)] != expected or
                    rom[offset:offset+len(expected)] != expected):
                raise ValueError(f"{target}: {name} mismatch at {offset:#x}")
    if version >= 50 and rom[lorom(0x009EF0):lorom(0x009EF0)+len(SAVE)] != SAVE:
        raise ValueError(f"{target}: initial save data differs")


class Preparation:
    """Only files not produced by an earlier step are external inputs."""

    def __init__(self, target, from_target=None):
        self.steps = []
        self.inputs = {}
        self.outputs = {}
        for version in revisions(target, from_target):
            self.add_step(version)

    def require(self, label, path, pin):
        prior = self.outputs.get(path)
        if path in self.inputs:
            prior = self.inputs[path][1]
        if prior is None:
            self.inputs[path] = label, pin
        elif (prior["sha256"], prior["size"]) != (pin["sha256"], pin["size"]):
            raise ValueError(f"conflicting input pins at {path}")

    def add_step(self, version):
        target, base = f"{PREFIX}{version}", f"{PREFIX}{version-1}"
        if native_runtime.provider(target) is not native_sprite_gap:
            raise ValueError(f"{target}: expected a frozen sprite gap recipe")
        cfg, pairs = native_sprite_gap.settings(target)
        parent, _ = native_sprite_gap.settings(base)
        check_recipe(version, cfg, parent, pairs)
        packs = native_runtime.product_packs(target)
        if len(packs) != 71 or len({p["pack_file"] for p in packs}) != 71:
            raise ValueError(f"{target}: expected 71 distinct packs")
        if version == 47:
            banks = {int(p["address"], 16) >> 16 for p in native_sprite_gap.packs(base)}
            if banks.intersection({r47.CODE_PACK_ADDRESS >> 16, r47.DATA_PACK_ADDRESS >> 16}):
                raise ValueError("language bank already occupied")
        root = ROOT / "local/restoration"
        self.require("ROM", root / base / "rom.sfc", cfg["base_output"])
        self.outputs[root / target / "rom.sfc"] = cfg["output"]
        if version in REFERENCES:
            name, _ = REFERENCES[version]
            self.require(name, *donor(name))
        if version in LANGUAGE:
            self.require("boss", *donor("boss"))
            path, digest = audit_localization.PINNED_ROMS["r46"]
            self.require("r46", ROOT / "local" / path, dict(size=4194304, sha256=digest))
        sources = {p["variable"]: ROOT / p["source"] for p in cfg["native_sprite_gap"]["extra_packs"]}
        for p in packs:
            variable = p["variable"]
            directory = ROOT / p["source"] if "source" in p else sources.get(variable, root / base)
            path = directory / p["pack_file"]
            if version in LANGUAGE and variable in (r47.DATA_PACK_VAR, r47.CODE_PACK_VAR):
                self.outputs[path] = p
            else:
                self.require(variable, path, p)
            self.outputs[root / target / p["pack_file"]] = p
        self.steps.append((version, cfg))

    def validate(self):
        """Replay patches and build language data in memory before any writes."""
        for path, (label, pin) in self.inputs.items():
            verify(path.read_bytes(), pin, f"{label} at {path}")
        for path, pin in self.outputs.items():
            if path.exists():
                verify(path.read_bytes(), pin, f"existing output at {path}")
        base = self.steps[0][1]["base_restoration"]
        rom = bytearray((ROOT / "local/restoration" / base / "rom.sfc").read_bytes())
        generated = {}
        for version, cfg in self.steps:
            target = cfg["id"]
            identity = native_sprite_gap.identity(target)
            receipt = ROOT / "local/restoration" / target / "input-manifest.json"
            if receipt.exists():
                # Frozen recipes have no newly prepared sprite modules. Mirror
                # the receipt comparison in native_sprite_gap before any writes.
                receipts = {}
                for directory in native_sprite_gap.module_dirs(target):
                    source = directory / "preparation-receipt.json"
                    if source.is_file():
                        receipts[str(directory.relative_to(ROOT))] = sha(source.read_bytes())
                expected = dict(config=cfg, content=identity, module_receipt_sha256=receipts)
                if receipt.read_bytes() != (json.dumps(expected, indent=2) + "\n").encode():
                    raise ValueError(f"historical receipt differs at {receipt}, use a fresh workspace")
            if version in LANGUAGE:
                lang = LANGUAGE[version]
                folder = ROOT / lang.PACK_SOURCE
                generated[folder / r47.DATA_PACK_FILE] = lang.build_data_pack()
                generated[folder / r47.CODE_PACK_FILE] = r47.build_code_pack_and_entrypoints()[0]
            preview_rom(version, cfg, rom)
        for path, data in generated.items():
            verify(data, self.outputs[path], str(path))
        return generated

    def prepare(self):
        for path, data in self.validate().items():
            path.parent.mkdir(parents=True, exist_ok=True)
            write_verified(path, data)
        for _, cfg in self.steps:
            target = cfg["id"]
            native_sprite_gap.prepare(target)
            root = ROOT / "local/restoration"
            music = cfg["music_region_pack"]["pack_file"]
            write_verified(root / target / music, (root / cfg["base_restoration"] / music).read_bytes())
            count = sum(1 for _ in native_runtime.verified_product_packs(target))
            print(f"Prepared {target}: rom_sha256={cfg['output']['sha256']}, packs={count}")


def prepare(target, from_target=None):
    Preparation(target, from_target).prepare()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    add_product_target(parser)
    parser.add_argument("--from-target", help="prepared ancestor to start from (default: immediate parent)")
    args = parser.parse_args()
    try:
        prepare(args.target, args.from_target)
    except (OSError, ValueError, KeyError) as exc:
        parser.error(str(exc))
