#!/usr/bin/env python3
"""Prepare one frozen product or a consecutive range from a verified parent."""
import json
from pathlib import Path

import audit_localization
import native_runtime
import native_sprite_gap
import product_exgfx
import product_intro
import product_language as language
from prepare_rom import verify
from restoration_targets import RESTORATIONS
from restore_star_world_1 import lorom, sha, write_verified

ROOT = Path(__file__).resolve().parents[1]
PREFIX = "demo11-native-product-r"
R48_SHA = "bbd52ff43fe86e872ee2c55da7adf40ca0eb52e117d529bc5449f3aae5b1bc52"
R51_SHA = "be82cf49edd22a975fbce35ac7d570260494fc7812715fd2862f497504ce5948"
# Before r47 there were no target-specific symbol maps. Pin the approved
# recipes, including the patch metadata and external pack destinations.
RECIPE_SHA = {
    44: "6b4561330ec47985c7fd94c2ae68d4ee3ea4a56223f79b8da074c06e2a4bb661",
    45: "e29efc4270b6940181e18439eb98a9e61d6dc60f5c37710722cdea49dc7d847a",
    46: "e41805dd4124d0093952cdbd51866023cf1fbc1b351aa0917173e133b8348c86",
}
PACK_COUNTS = {44: 66, 45: 67, 46: 69}
ROM_SHA = {
    43: "8400f89dcc552170373548d1f10a6dd147df9e7c7622e1ecf3ceb6f0b8180dbd",
    44: "8014c789ac9bf9f79d2972f7100ae2c677d7f7489e49c87801dadd4340d4a69b",
    45: "d13003a1e9a7c0a473f97af885a0740cdb40539d2b10b30c4f5fa676de7611e2",
    46: "142ee768d1d5cd436a17d459719b30a02ba5dafaa79271b9d3c37da4965a0b7e",
    47: "2123f5e3415364d3a5def92b8ac3ab1f581ec68f0cf6469ffda12f4a9da80b0a",
    48: R48_SHA,
    49: R48_SHA,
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


def revisions(target, from_target=None):
    end = TARGETS.get(target)
    if end is None or end <= 43:
        raise ValueError("product preparation supports r44 through r52")
    base = end - 1 if from_target is None else TARGETS.get(from_target)
    if base is None or base >= end:
        raise ValueError(f"expected a prepared parent from r43 through r{end-1}")
    return range(base + 1, end + 1)


def donor(name):
    if name == "r46":
        return ROOT / "local/restoration" / f"{PREFIX}46/rom.sfc", dict(size=4194304, sha256=ROM_SHA[46])
    if name == "boss":
        pin = json.loads((ROOT / "config/boss-donor.json").read_text())["output"]
    else:
        versions = json.loads((ROOT / "config/content-versions.json").read_text())["versions"]
        pin = next((v["output"] for v in versions if v["id"] == name), None)
    path, digest = audit_localization.PINNED_ROMS[name]
    if pin != {"size": 4194304, "sha256": digest}:
        raise ValueError(f"{name}: official ROM pin differs")
    source = ROOT / "local" / path
    fallback = ROOT / "local/roms" / f"{name}.sfc"
    if not source.exists() and fallback.is_file():
        source = fallback
    return source, pin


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
    if version in RECIPE_SHA:
        # r44 uses distinct wording for the two descriptions of its one patch.
        if sha((json.dumps(cfg, indent=2) + "\n").encode()) != RECIPE_SHA[version]:
            raise ValueError(f"{target}: reviewed recipe differs")
        inherited = parent["native_sprite_gap"]["extra_packs"]
        if gap["extra_packs"][:len(inherited)] != inherited:
            raise ValueError(f"{target}: inherited packs differ")
        return
    patches = gap["extra_patches"]
    if cfg["code_patches"] != [
        dict(address=f"{p['offset']:06X}", before=p["before"], after=p["after"], role=p["role"])
        for p in patches
    ] or (cfg["output"] == pin and patches):
        raise ValueError(f"{target}: inconsistent patch records")

    extras = parent["native_sprite_gap"]["extra_packs"]
    if version in language.PACKS:
        lang = language.PACKS[version]
        extras = [p for p in extras if p["variable"] not in (language.DATA_PACK_VAR, language.CODE_PACK_VAR)]
        extras.extend([
            dict(variable=language.DATA_PACK_VAR, pack_file=language.DATA_PACK_FILE,
                 address=f"{language.DATA_PACK_ADDRESS:06X}", source=lang.source,
                 size=language.DATA_PACK_SIZE, sha256=lang.sha256, executable=False),
            dict(variable=language.CODE_PACK_VAR, pack_file=language.CODE_PACK_FILE,
                 address=f"{language.CODE_PACK_ADDRESS:06X}", source=lang.source,
                 size=language.CODE_PACK_SIZE, sha256=language.CODE_PACK_SHA, executable=True),
        ])
    if gap["extra_packs"] != extras:
        raise ValueError(f"{target}: unexpected external pack change")
    symbols = ROOT / "recomp/targets"
    if version == 47:
        _, entries = language.build_code_pack_and_entrypoints()
        if patches != language.build_patches(entries):
            raise ValueError("r47 patches differ from language entry points")
        expected = language.symbol_map(entries)
    else:
        expected = (symbols / base / "symbols.toml").read_text().replace(
            f"Product R{version-1}.", f"Product R{version}.", 1)
    if (symbols / target / "symbols.toml").read_text() != expected:
        raise ValueError(f"{target}: symbols differ")


def preview_rom(version, cfg, rom, donors):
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
        reference = donors[name]
        for offset, expected in ranges:
            if (reference[offset:offset+len(expected)] != expected or
                    rom[offset:offset+len(expected)] != expected):
                raise ValueError(f"{target}: {name} mismatch at {offset:#x}")
    if version >= 50 and rom[lorom(0x009EF0):lorom(0x009EF0)+len(SAVE)] != SAVE:
        raise ValueError(f"{target}: initial save data differs")


def build_packs(version, gap, parent_rom, donors):
    """Build only the modules introduced or replaced by this step."""
    if version in product_exgfx.STREAMS:
        return [product_exgfx.build_pack(version, parent_rom, donors, gap)]
    if version == 46:
        return [product_intro.build_data_pack(donors["cheap-demo"], parent_rom),
                product_intro.build_code_pack()]
    if version in language.PACKS:
        return [language.PACKS[version].build(donors["boss"], donors["r46"]),
                language.build_code_pack_and_entrypoints()[0]]
    return []


class Preparation:
    """Only files not produced by an earlier step are external inputs."""

    def __init__(self, target, from_target=None):
        self.steps = []
        self.inputs = {}
        self.outputs = {}
        self.modules = {}
        self.donor_names = {}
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

    def require_donor(self, name):
        # r46 may be the starting ROM, a separate input, or an earlier output.
        path, pin = donor(name)
        self.require(name, path, pin)
        self.donor_names[path] = name

    def add_step(self, version):
        target, base = f"{PREFIX}{version}", f"{PREFIX}{version-1}"
        if native_runtime.provider(target) is not native_sprite_gap:
            raise ValueError(f"{target}: expected a frozen sprite gap recipe")
        cfg, pairs = native_sprite_gap.settings(target)
        parent, _ = native_sprite_gap.settings(base)
        check_recipe(version, cfg, parent, pairs)
        packs = native_runtime.product_packs(target)
        expected = PACK_COUNTS.get(version, 71)
        if len(packs) != expected or len({p["pack_file"] for p in packs}) != expected:
            raise ValueError(f"{target}: expected {expected} distinct packs")

        inherited = parent["native_sprite_gap"]["extra_packs"]
        modules = [p for p in cfg["native_sprite_gap"]["extra_packs"] if p not in inherited]
        self.modules[version] = modules
        if modules and version != 49:  # r49 replaces both r47 language packs in place.
            occupied = {int(p["address"], 16) >> 16 for p in native_sprite_gap.packs(base)}
            for module in modules:
                bank = int(module["address"], 16) >> 16
                if bank in occupied:
                    raise ValueError(f"{target}: native bank {bank:02X} already occupied")
                occupied.add(bank)
        root = ROOT / "local/restoration"
        self.require("ROM", root / base / "rom.sfc", cfg["base_output"])
        self.outputs[root / target / "rom.sfc"] = cfg["output"]
        if version in product_exgfx.STREAMS:
            for name in sorted({spec.donor for spec in product_exgfx.STREAMS[version]}):
                self.require_donor(name)
        if version == 46:
            self.require_donor("cheap-demo")
        if version in REFERENCES:
            name, _ = REFERENCES[version]
            self.require_donor(name)
        if version in language.PACKS:
            self.require_donor("boss")
            self.require_donor("r46")
        generated = {p["variable"] for p in modules}
        sources = {p["variable"]: ROOT / p["source"] for p in cfg["native_sprite_gap"]["extra_packs"]}
        for p in packs:
            variable = p["variable"]
            directory = ROOT / p["source"] if "source" in p else sources.get(variable, root / base)
            path = directory / p["pack_file"]
            if variable in generated:
                self.outputs[path] = p
            else:
                self.require(variable, path, p)
            self.outputs[root / target / p["pack_file"]] = p
        self.steps.append((version, cfg))

    def validate(self):
        """Replay patches and build language data in memory before any writes."""
        donors = {}
        for path, (label, pin) in self.inputs.items():
            data = path.read_bytes()
            verify(data, pin, f"{label} at {path}")
            if path in self.donor_names:
                donors[self.donor_names[path]] = data
        for path, pin in self.outputs.items():
            if path.is_symlink() or path.parent.is_symlink():
                raise ValueError(f"refusing symlink at output {path}")
            if path.exists():
                verify(path.read_bytes(), pin, f"existing output at {path}")
        base = self.steps[0][1]["base_restoration"]
        rom = bytearray((ROOT / "local/restoration" / base / "rom.sfc").read_bytes())
        generated = {}
        for version, cfg in self.steps:
            target = cfg["id"]
            identity = native_sprite_gap.identity(target)
            receipt = ROOT / "local/restoration" / target / "input-manifest.json"
            if receipt.is_symlink():
                raise ValueError(f"refusing symlink at receipt {receipt}")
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
            blobs = build_packs(version, cfg["native_sprite_gap"], rom, donors)
            for module, blob in zip(self.modules[version], blobs, strict=True):
                generated[ROOT / module["source"] / module["pack_file"]] = blob
            preview_rom(version, cfg, rom, donors)
            if version == 46:
                donors["r46"] = bytes(rom)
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
