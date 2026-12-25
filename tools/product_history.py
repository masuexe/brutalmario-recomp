#!/usr/bin/env python3
"""Prepare one historical product or a consecutive range from a verified parent."""
import json
from pathlib import Path

import audit_localization
import build_smw_delta as delta
import native_runtime
import native_sprite_gap
import prepare_sprite_module
import product_exgfx
import product_intro
import product_language as language
import product_music
from prepare_rom import verify
from restoration_targets import RESTORATIONS
from restore_star_world_1 import lorom, sha

ROOT = Path(__file__).resolve().parents[1]
PREFIX = "demo11-native-product-r"
R48_SHA = "bbd52ff43fe86e872ee2c55da7adf40ca0eb52e117d529bc5449f3aae5b1bc52"
R51_SHA = "be82cf49edd22a975fbce35ac7d570260494fc7812715fd2862f497504ce5948"
# Before r47 there were no target-specific symbol maps. Pin the approved
# recipes, including the patch metadata and external pack destinations.
RECIPE_SHA = {
    40: "afb574f540adc45c65f79413ff5c73e1a61eaa7d012ec7ff4a019fd8942ea5f6",
    41: "0404c7133f9fc3509f2740fd95def5a3fff0313c8f045efda1cb014fe9372cbf",
    42: "b3181b78daea128f671b946c22e867814ed53eeb26d0f6befcdb5e638c0c770c",
    43: "fb3e1d91e02c155ceff85dd2f8ff5327033b96575542050e090b39cd0f399087",
    44: "6b4561330ec47985c7fd94c2ae68d4ee3ea4a56223f79b8da074c06e2a4bb661",
    45: "e29efc4270b6940181e18439eb98a9e61d6dc60f5c37710722cdea49dc7d847a",
    46: "e41805dd4124d0093952cdbd51866023cf1fbc1b351aa0917173e133b8348c86",
}
# These additions copy unmodified programs. Pin the complete module recipes,
# including the donor record, entry points and mapping.
SPRITES = {
    42: ("cheap-demo", ["0afac603125235109320d84ece55622051c227591dcb0e038c55e21b383624b4"]),
    43: ("boss", ["e85fe7cbeddcc2cdfa8ced04430de22cabe06ae4860c4979c1959db8dcb1940d",
                  "9c54812c2df0e140b4a173bb840f63de60429d9c5d3705a559d034b82d62d56f"]),
}
SPRITE_UPDATES = {
    53: [
        (34, "cheap-demo", "e2b1d2c21ed707460ebb1967ed7cacdc3afb8e1f7399bf08e5f36be70152c785"),
    ],
    54: [
        (1, "cheap-demo", "072ac8e9b59f68877743c6088877242e9a5a3cf31081b1a8d051829d1cf3f076"),
        (2, "cheap-demo", "cbde215c43d0fd63138c140084462e753971a6ba6345ce97e805ad3844108c1e"),
        (4, "cheap-demo", "2d5dd73ee1132fd52be75879e566c3aeabc8c44ace1cdda82faf94ebd9e06d6c"),
        (10, "cheap-demo", "1df8ed86449825e9f9dacdaabfb7818a317a01aa3f5f6c4e7b4bce6af08fe619"),
        (11, "cheap-demo", "1ad4af151bec07c6a47fb4bfd2b4ca65be5331f4506573d0ca0da5d5ce1ca8f1"),
        (20, "cheap-demo", "284dc1f70fc29766f1b05b96e3dd70e641a03dcb1bea7b97958b0d8ea71d909c"),
        (33, "cheap-demo", "c95db0b0716ffd0d213b1d8400ea1358038f0ae5e63ed73762eead88cae7fa1c"),
        (39, "boss", "7cc927935d3c688c9dbc568d1949de098e8ff0d5b6ef7f3602dfeaed4bbe89a1"),
        (40, "boss", "e3ce2f52698d9a33d6405fe7479f1f2481e06e35d9048fa6167919a99ea3ef52"),
    ],
}
PACK_COUNTS = {41: 62, 42: 63, 43: 65, 44: 66, 45: 67, 46: 69}
ROM_SHA = {
    40: "183752725fb83056eb6cd0cc141483d7ff44dc17d24e5ba886ec13c11109455a",
    41: "220c00cbafab815a9ec194d250c6ba330dd580032c806caa46c06a21144d36d6",
    42: "9f5403a46186d6f7415b98deb7a65646358c05837d77bb6c4d1836032329daa7",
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
    53: R51_SHA,
    54: R51_SHA,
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
    if end is None or end <= 40:
        raise ValueError(f"product preparation supports r41 through r{max(ROM_SHA)}")
    base = end - 1 if from_target is None else TARGETS.get(from_target)
    if base is None or base >= end:
        raise ValueError(f"expected a prepared parent from r40 through r{end-1}")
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


def encode(record):
    return (json.dumps(record, indent=2) + "\n").encode()


def check_recipe(version, cfg, parent, pairs):
    target, base = f"{PREFIX}{version}", f"{PREFIX}{version-1}"
    pin = {"size": 4194304, "sha256": ROM_SHA[version-1]}
    # r41 through r43 retain the r22 ancestry pin. Replay starts from
    # the verified content parent for each step.
    ancestor = f"{PREFIX}22" if version <= 43 else base
    ancestor_pin = native_sprite_gap.settings(ancestor)[0]["output"] if ancestor != base else pin
    if (cfg["target"] != RESTORATIONS[target]["title"] or
            cfg["base_restoration"] != ancestor or cfg["parent_restoration"] != base or
            cfg["base_output"] != ancestor_pin or parent["output"] != pin or
            cfg["output"] != dict(pin, sha256=ROM_SHA[version]) or
            bool(cfg.get("native_enhancements")) != (version >= 52)):
        raise ValueError(f"{target}: unexpected parent, output or host settings")
    gap = cfg["native_sprite_gap"]
    previous = parent["native_sprite_gap"]
    if (cfg["native_sprite_graphics"] != parent["native_sprite_graphics"] or
            (version != 41 and cfg["music_region_pack"] != parent["music_region_pack"]) or
            cfg["music_region_pack"]["pack_sha256"] != MUSIC_SHA):
        raise ValueError(f"{target}: frozen content changed")
    if version in RECIPE_SHA and sha(encode(cfg)) != RECIPE_SHA[version]:
        raise ValueError(f"{target}: reviewed recipe differs")
    if version == 41:
        if (sha(encode(parent)) != RECIPE_SHA[40] or gap != previous or
                cfg["code_patches"][:product_music.INHERITED_EDITS] != parent["code_patches"]):
            raise ValueError("r41: unexpected r40 music or sprite inputs")
        native_runtime.verify_music_manifest(parent["music_region_pack"])
        return
    if version in SPRITES:
        _, pins = SPRITES[version]
        if (gap["manifests"][:-len(pins)] != previous["manifests"] or
                gap["extra_packs"] != previous["extra_packs"] or
                gap["frozen_manifests"] != previous["frozen_manifests"]):
            raise ValueError(f"{target}: inherited sprite content differs")
        additions = pairs[-len(pins):]
        for (_, recipe), digest, patch in zip(additions, pins, cfg["code_patches"], strict=True):
            record = recipe["record"]
            offset = lorom(0x318272) + int(record["slot"], 16) * 16
            if (sha(encode(recipe)) != digest or recipe["base_restoration"] != base or
                    recipe["base_output"] != pin or patch["after"] != record["native_raw"] or
                    int(patch["address"], 16) != offset):
                raise ValueError(f"{target}: sprite recipe or record differs")
        return
    if version in SPRITE_UPDATES:
        updates = SPRITE_UPDATES[version]
        indices = {index for index, _, _ in updates}
        if (len(gap["manifests"]) != len(previous["manifests"]) or
                any(i not in indices and gap["manifests"][i] != previous["manifests"][i]
                    for i in range(len(previous["manifests"]))) or
                gap["frozen_manifests"] != [path for path, _ in pairs]):
            raise ValueError(f"{target}: replaced sprite manifests differ")
        _, parent_pairs = native_sprite_gap.settings(base)
        for index, donor_name, digest in updates:
            _, recipe = pairs[index]
            _, prior = parent_pairs[index]
            if (sha(encode(recipe)) != digest or recipe["base_restoration"] != base or
                    recipe["base_output"] != pin or recipe["unapplied_rom_patches"] or
                    recipe.get("donor_manifest") != f"config/{donor_name}-donor.json" or
                    recipe["record"]["slot"] != prior["record"]["slot"] or
                    recipe["record"]["native_raw"] != prior["record"]["native_raw"] or
                    recipe["code"]["native_address"] != prior["code"]["native_address"] or
                    recipe["code"]["pack_file"] != prior["code"]["pack_file"]):
                raise ValueError(f"{target}: updated sprite recipe differs")
    elif (gap["manifests"] != previous["manifests"] or
            gap["frozen_manifests"] != [path for path, _ in pairs]):
        raise ValueError(f"{target}: frozen manifests differ")
    if version in RECIPE_SHA:
        inherited = previous["extra_packs"]
        if gap["extra_packs"][:len(inherited)] != inherited:
            raise ValueError(f"{target}: inherited packs differ")
        return
    patches = gap["extra_patches"]
    if cfg["code_patches"] != [
        dict(address=f"{p['offset']:06X}", before=p["before"], after=p["after"], role=p["role"])
        for p in patches
    ] or (cfg["output"] == pin and patches):
        raise ValueError(f"{target}: inconsistent patch records")

    extras = previous["extra_packs"]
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


def preview_rom(version, cfg, rom, donors, patches):
    """Verify the complete output and donor ranges before materializing any step."""
    target = cfg["id"]
    for patch in patches:
        offset = int(patch["address"], 16)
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


def build_packs(version, gap, parent_rom, donors, modules):
    """Build only the modules introduced or replaced by this step."""
    if version in SPRITES:
        source = donors[SPRITES[version][0]]
        blobs = []
        for module in modules:
            recipe = module["recipe"]
            prepare_sprite_module.check_record(source, recipe)
            code = recipe["code"]
            start = lorom(int(code["source_address"], 16))
            blobs.append(source[start:start + code["size"]])
        return blobs
    if version in SPRITE_UPDATES:
        blobs = []
        for module in modules:
            source = donors[module["donor"]]
            recipe = module["recipe"]
            prepare_sprite_module.check_record(source, recipe)
            blob, _ = prepare_sprite_module.build_code(source, parent_rom, recipe)
            blobs.append(blob)
        return blobs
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

    def __init__(self, target, from_target=None, base_rom=None):
        self.steps = []
        self.inputs = {}
        self.outputs = {}
        self.modules = {}
        self.copies = {}
        self.donor_names = {}
        versions = revisions(target, from_target)
        self.base = None
        if 41 in versions:
            self.base = base_rom or delta.DEFAULT_BASE_ROM
            self.require("US SMW", self.base, dict(size=delta.BASE_SIZE, sha256=delta.BASE_SHA256))
        elif base_rom is not None:
            raise ValueError("--base-rom in historical replay requires the r41 music step")
        for version in versions:
            self.add_step(version)
        if self.inputs.keys() & self.outputs.keys():
            raise ValueError("historical inputs and outputs must be separate")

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
            raise ValueError(f"{target}: expected a sprite gap recipe")
        cfg, pairs = native_sprite_gap.settings(target)
        parent, _ = native_sprite_gap.settings(base)
        check_recipe(version, cfg, parent, pairs)
        packs = native_runtime.product_packs(target)
        expected = PACK_COUNTS.get(version, 71)
        if len(packs) != expected or len({p["pack_file"] for p in packs}) != expected:
            raise ValueError(f"{target}: expected {expected} distinct packs")

        inherited = parent["native_sprite_gap"]["extra_packs"]
        modules = [p for p in cfg["native_sprite_gap"]["extra_packs"] if p not in inherited]
        root = ROOT / "local/restoration"
        if version in SPRITES:
            name, pins = SPRITES[version]
            self.require_donor(name)
            by_file = {p["pack_file"]: p for p in packs}
            modules = [dict(by_file[r["code"]["pack_file"]], source=root / target, recipe=r)
                       for _, r in pairs[-len(pins):]]
        elif version in SPRITE_UPDATES:
            updates = SPRITE_UPDATES[version]
            for donor_name in sorted({name for _, name, _ in updates}):
                self.require_donor(donor_name)
            by_file = {p["pack_file"]: p for p in packs}
            modules = [dict(by_file[pairs[index][1]["code"]["pack_file"]], source=root / target,
                            recipe=pairs[index][1], donor=donor_name)
                       for index, donor_name, _ in updates]
        self.modules[version] = modules
        if modules and version not in (49, *SPRITE_UPDATES):  # r49 and sprite updates replace existing banks in place.
            occupied = {int(p["address"], 16) >> 16 for p in native_sprite_gap.packs(base)}
            for module in modules:
                bank = int(module["address"], 16) >> 16
                if bank in occupied:
                    raise ValueError(f"{target}: native bank {bank:02X} already occupied")
                occupied.add(bank)
        self.require("ROM", root / base / "rom.sfc", parent["output"])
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
        generated = {p["variable"]: ROOT / p["source"] for p in modules}
        sources = {p["variable"]: ROOT / p["source"] for p in cfg["native_sprite_gap"]["extra_packs"]}
        for p in packs:
            variable = p["variable"]
            filename = p["pack_file"]
            if Path(filename).name != filename or filename in ("", "..", "rom.sfc", "input-manifest.json"):
                raise ValueError(f"{target}: invalid pack filename")
            if version == 41 and variable == "BM_NATIVE_CONTENT_PACK":
                music = parent["music_region_pack"]
                self.require(variable, root / base / music["pack_file"],
                             dict(size=music["pack_size"], sha256=music["pack_sha256"]))
                self.outputs[root / target / filename] = p
                continue
            source = ROOT / p["source"] if "source" in p else sources.get(variable, root / base)
            path = generated.get(variable, source) / filename
            if variable in generated:
                self.outputs[path] = p
            else:
                self.require(variable, path, p)
            destination = root / target / filename
            self.outputs[destination] = p
            if destination != path:
                self.copies[destination] = path
        self.steps.append((version, cfg))

    def validate(self):
        """Resolve all files once, including intermediate ROMs, before any writes."""
        data = {}
        for path, (label, pin) in self.inputs.items():
            data[path] = path.read_bytes()
            if path == self.base:
                data[path] = delta.normalize_base_rom(data[path])
            else:
                verify(data[path], pin, f"{label} at {path}")
        receipts = {}
        for version, cfg in self.steps:
            target = cfg["id"]
            directory = ROOT / "local/restoration" / target
            parent = directory.parent / cfg["parent_restoration"]
            rom = bytearray(data[parent / "rom.sfc"])
            donors = {name: data[path] for path, name in self.donor_names.items() if path in data}
            blobs = build_packs(version, cfg["native_sprite_gap"], rom, donors, self.modules[version])
            for module, blob in zip(self.modules[version], blobs, strict=True):
                data[ROOT / module["source"] / module["pack_file"]] = blob
            patches = cfg["code_patches"]
            if version == 41:
                filename = cfg["music_region_pack"]["pack_file"]
                data[directory / filename], patches = product_music.install(
                    data[self.base], rom, data[parent / filename], cfg)
            preview_rom(version, cfg, rom, donors, patches)
            data[directory / "rom.sfc"] = bytes(rom)
            receipts[directory / "input-manifest.json"] = receipt_bytes(cfg)

        for path, source in self.copies.items():
            data[path] = data[source]
        files = {}
        for path, pin in self.outputs.items():
            verify(data[path], pin, str(path))
            files[path] = data[path]
        files.update(receipts)
        for path, blob in files.items():
            if path.is_symlink() or path.parent.is_symlink():
                raise ValueError(f"refusing symlink at output {path}")
            if path.parent.exists() and not path.parent.is_dir():
                raise ValueError(f"invalid output directory at {path.parent}")
            if path.exists() and (not path.is_file() or path.read_bytes() != blob):
                label = "historical receipt" if path in receipts else "existing output"
                raise ValueError(f"{label} differs at {path}, use a fresh workspace")
        return files

    def prepare(self):
        for path, data in self.validate().items():
            if path.exists():
                continue
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("xb") as out:
                out.write(data)
        for _, cfg in self.steps:
            target = cfg["id"]
            count = sum(1 for _ in native_runtime.verified_product_packs(target))
            print(f"Prepared {target}: rom_sha256={cfg['output']['sha256']}, packs={count}")


def receipt_bytes(cfg):
    """Preserve the native sprite gap receipt format for historical targets."""
    target = cfg["id"]
    receipts = {}
    for directory in native_sprite_gap.module_dirs(target):
        source = directory / "preparation-receipt.json"
        if source.is_file():
            receipts[str(directory.relative_to(ROOT))] = sha(source.read_bytes())
    return encode(dict(config=cfg, content=native_sprite_gap.identity(target),
                       module_receipt_sha256=receipts))
