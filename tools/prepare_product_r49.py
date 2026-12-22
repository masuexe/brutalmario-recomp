#!/usr/bin/env python3
"""Prepare demo11-native-product-r49: cumulative r48 + Demo 7 English Overworld names."""
import json
from pathlib import Path

import audit_localization
from prepare_rom import verify

ROOT = Path(__file__).resolve().parents[1]
TARGET = "demo11-native-product-r49"
R48_SHA = "bbd52ff43fe86e872ee2c55da7adf40ca0eb52e117d529bc5449f3aae5b1bc52"
AUDIT_JSON = ROOT / "config/native-content/localization-audit-r49.json"
PACK_SOURCE = "local/native-modules/lang-r47-v2"
EXPECTED_BMLG_SHA = "1fe91ec2d233cb300251461b93ca869fe3a6f5a641e32894f92e6c026a7cca3f"
EXPECTED_BMLG_SIZE = 30814
EXPECTED_CODE_SHA = "ea1c8cef78d1f32b68fa9db0dfdc5767f11d3ad36fa9f94aff9df75555e0deb8"
EXPECTED_CODE_SIZE = 4096


def build_data_pack() -> bytes:
    """Build deterministic BMLG v1 pack (81 EN OW names) for $D5:8000 from pinned r49 audit."""
    audit = json.loads(AUDIT_JSON.read_text(encoding="utf-8"))
    pack = audit_localization.build_bmlg_pack(audit, local_dir=ROOT / "local")
    verify(pack, {"size": EXPECTED_BMLG_SIZE, "sha256": EXPECTED_BMLG_SHA}, "r49 language data")
    return pack


def prepare():
    from prepare_product import prepare as prepare_target
    prepare_target(TARGET)


if __name__ == "__main__":
    prepare()
