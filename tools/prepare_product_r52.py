#!/usr/bin/env python3
"""Materialize the reviewed r52 inputs without rewriting recipes or symbols."""
import json
from pathlib import Path

import native_runtime
import native_sprite_gap
from prepare_rom import verify
from restore_star_world_1 import write_verified

ROOT = Path(__file__).resolve().parents[1]
PARENT = "demo11-native-product-r51"
TARGET = "demo11-native-product-r52"
R51_SHA = "be82cf49edd22a975fbce35ac7d570260494fc7812715fd2862f497504ce5948"
MUSIC_PACK_SHA = "b054d450165eb0f4a32f7a15f2f6c65e41389616da8a336b42bf9ec9bb032c47"


def preparation_inputs():
    """List the exact source of each frozen pack, including external modules."""
    parent = json.loads((ROOT / "config/restorations" / f"{PARENT}.json").read_text())
    cfg, pairs = native_sprite_gap.settings(TARGET)
    pin = {"size": 4194304, "sha256": R51_SHA}
    if (cfg["base_restoration"] != PARENT or cfg["parent_restoration"] != PARENT or
            parent["output"] != pin or cfg["base_output"] != pin or cfg["output"] != pin or
            not cfg.get("native_enhancements") or cfg["code_patches"]):
        raise ValueError("r52 must inherit the pinned r51 ROM unchanged")
    gap = cfg["native_sprite_gap"]
    if gap["extra_patches"] or set(gap["frozen_manifests"]) != {path for path, _ in pairs}:
        raise ValueError("r52 must inherit all sprite records unchanged")
    packs = native_runtime.product_packs(TARGET)
    if (len(packs) != 71 or packs != native_runtime.product_packs(PARENT) or
            cfg["music_region_pack"]["pack_sha256"] != MUSIC_PACK_SHA):
        raise ValueError("r52 must retain all 71 r51 packs")
    symbols = ROOT / "recomp/targets"
    expected = (symbols / PARENT / "symbols.toml").read_text().replace("Product R51.", "Product R52.", 1)
    if (symbols / TARGET / "symbols.toml").read_text() != expected:
        raise ValueError("r52 symbols differ from reviewed r51 symbols")

    base = ROOT / "local/restoration" / PARENT
    sources = {item["variable"]: ROOT / item["source"] for item in gap["extra_packs"]}
    yield "ROM", base / "rom.sfc", pin
    for pack in packs:
        variable = pack["variable"]
        source = sources.get(variable, ROOT / pack["source"] if "source" in pack else base)
        yield variable, source / pack["pack_file"], pack


def prepare():
    music = None
    for label, path, pin in preparation_inputs():
        data = path.read_bytes()
        verify(data, pin, f"{label} at {path}")
        if label == "BM_NATIVE_CONTENT_PACK":
            music = (pin["pack_file"], data)
    if music is None:
        raise ValueError("r52 music pack missing")
    native_sprite_gap.prepare(TARGET)
    write_verified(ROOT / "local/restoration" / TARGET / music[0], music[1])
    count = sum(1 for _ in native_runtime.verified_product_packs(TARGET))
    print(f"Prepared {TARGET}: rom_sha256={R51_SHA}, packs={count}")


if __name__ == "__main__":
    prepare()
