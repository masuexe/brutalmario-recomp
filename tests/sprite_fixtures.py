"""Independent donor audits and byte comparisons for the r42 and r43 records."""
import hashlib
import json
from pathlib import Path

import prepare_sprite_module
from restore_star_world_1 import lorom

ROOT = Path(__file__).resolve().parents[1]
PRODUCT = "demo11-native-product-r"


class SpriteChecks:
    def check_module(self, name, *, donor, parent, slot, raw, native, source, address, size, calls):
        recipe = json.loads((ROOT / f"config/native-content/{name}.json").read_text())
        self.assertEqual(recipe["id"], name)
        record = recipe["record"]
        self.assertEqual((record["slot"], record["raw"], record["native_raw"]), (slot, raw, native))
        code = recipe["code"]
        self.assertEqual((code["source_address"], code["native_address"], code["size"]),
                         (source, address, size))
        self.assertEqual(recipe["base_restoration"], f"{PRODUCT}{parent}")
        image = ROOT / f"local/content-versions/{donor}/rom.sfc"
        base = ROOT / f"local/restoration/{PRODUCT}{parent}/rom.sfc"
        if image.is_file() and base.is_file():
            rom = image.read_bytes()
            self.assertEqual(prepare_sprite_module.check_record(rom, recipe)["slot"], slot)
            data, audit = prepare_sprite_module.build_code(rom, base.read_bytes(), recipe)
            self.assertEqual(len(data), size)
            self.assertEqual(hashlib.sha256(data).hexdigest(), code["adapted_sha256"])
            self.assertEqual(audit["outside_calls"], calls.split())
            pack = ROOT / f"local/restoration/{PRODUCT}{parent+1}" / code["pack_file"]
            if pack.is_file():
                self.assertEqual(pack.read_bytes(), data)

    def check_records(self, version, modules, patches):
        target, parent = f"{PRODUCT}{version}", f"{PRODUCT}{version-1}"
        cfg = json.loads((ROOT / f"config/restorations/{target}.json").read_text())
        self.assertEqual(cfg["id"], target)
        self.assertEqual(cfg["base_restoration"], PRODUCT + "22")
        self.assertEqual(cfg["parent_restoration"], parent)
        self.assertEqual(cfg["native_sprite_gap"]["manifests"][-len(modules):],
                         [f"config/native-content/{name}.json" for name in modules.values()])
        self.assertEqual(cfg["code_patches"], patches)
        base = ROOT / f"local/restoration/{parent}/rom.sfc"
        result = ROOT / f"local/restoration/{target}/rom.sfc"
        if base.is_file() and result.is_file():
            expected = bytearray(base.read_bytes())
            for slot, patch in zip(modules, patches, strict=True):
                offset = lorom(0x318272) + slot * 16
                self.assertEqual(offset, int(patch["address"], 16))
                self.assertEqual(expected[offset:offset+16].hex(), patch["before"])
                expected[offset:offset+16] = bytes.fromhex(patch["after"])
            data = result.read_bytes()
            self.assertEqual(hashlib.sha256(data).hexdigest(), cfg["output"]["sha256"])
            self.assertEqual(expected, data)
