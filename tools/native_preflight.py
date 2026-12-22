#!/usr/bin/env python3
"""Report native restoration dependencies without preparing or compiling anything."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys

import m1
import native_build
import native_runtime
import prepare_product
from restoration_targets import ACTIVE_PRODUCT, RESTORATIONS, add_product_target

ROOT = Path(__file__).resolve().parents[1]


def lineage(recipes, target, *, content=False):
    """Follow one declared relationship. Only ROM ancestry requires local images."""
    link, pin = (("parent_restoration", "parent_output") if content
                 else ("base_restoration", "base_output"))
    chain = []
    while target:
        if target in chain:
            raise ValueError(f"cyclic {link} at {target}")
        chain.append(target)
        cfg = recipes[target]
        if link not in cfg:
            break
        parent = cfg[link]
        if parent not in recipes:
            raise ValueError(f"{target}: missing {link} {parent}")
        if (not content or pin in cfg) and cfg.get(pin) != recipes[parent]["output"]:
            raise ValueError(f"{target}: {pin} differs from {parent}")
        target = parent
    return chain


def catalog():
    recipes = {p.stem: json.loads(p.read_text())
               for p in sorted((ROOT / "config/restorations").glob("*.json"))}
    unmatched = recipes.keys() ^ RESTORATIONS.keys()
    if unmatched:
        raise ValueError(f"unpaired restoration names: {sorted(unmatched)}")
    if ACTIVE_PRODUCT not in recipes:
        raise ValueError(f"unregistered active product {ACTIVE_PRODUCT}")
    binaries = set()
    for name, cfg in recipes.items():
        registered = RESTORATIONS[name]
        if cfg["schema"] != 1 or cfg["id"] != name:
            raise ValueError(f"{name}: recipe identity differs")
        if registered["binary"] in binaries:
            raise ValueError(f"{name}: duplicate executable name")
        binaries.add(registered["binary"])
        if name.startswith("demo11-native-product-r") and cfg.get("target", registered["title"]) != registered["title"]:
            raise ValueError(f"{name}: product title differs")
        if "music_region_pack" in cfg:
            native_runtime.verify_music_manifest(cfg["music_region_pack"])
        lineage(recipes, name)
        lineage(recipes, name, content=True)
    return recipes


def inspect(target, stage, from_target=None, base_rom=None, patch=None):
    if from_target is not None and stage != "prepare":
        raise ValueError("--from-target requires --stage prepare")
    if stage != "prepare" and (base_rom is not None or patch is not None):
        raise ValueError("--base-rom and --patch require --stage prepare")
    if target not in RESTORATIONS:
        raise ValueError(f"unknown restoration {target}")
    issues = []
    files = []
    report = dict(target=target, stage=stage, files=files, issues=issues)
    if stage in ("history", "recipes"):
        recipes = catalog()
        chain = lineage(recipes, target)
        report.update(recipes=len(recipes), rom_chain=chain,
                      content_parent=recipes[target].get("parent_restoration"),
                      content_chain=lineage(recipes, target, content=True))

    def check(label, path, pin, *, base=False):
        relative = str(path.relative_to(ROOT) if path.is_relative_to(ROOT) else path)
        files.append(dict(label=label, path=relative, size=pin["size"], sha256=pin["sha256"]))
        if not path.is_file():
            issues.append(f"{label}: missing {relative}")
        elif base:
            try:
                prepare_product.delta.normalize_base_rom(path.read_bytes())
            except ValueError as exc:
                issues.append(f"{label}: {relative}: {exc}")
        elif path.stat().st_size != pin["size"] or native_build.digest(path) != pin["sha256"]:
            issues.append(f"{label}: size or SHA-256 mismatch at {relative}")

    def attempt(label, action, *args):
        try:
            action(*args)
        except (OSError, ValueError, subprocess.CalledProcessError) as exc:
            issues.append(f"{label}: {exc}")

    if stage == "history":
        for name in chain:
            check(name, ROOT / "local/restoration" / name / "rom.sfc", recipes[name]["output"])
    elif stage == "prepare":
        plan = prepare_product.plan(target, from_target, base_rom, patch)
        active = isinstance(plan, prepare_product.ActivePreparation)
        report["source"] = "BMPT" if active else "history"
        report["steps"] = [target] if active else [cfg["id"] for _, cfg in plan.steps]
        for path, (label, pin) in plan.inputs.items():
            check(label, path, pin, base=path == plan.base)
        if not issues:
            attempt("product preparation", plan.validate)
    elif stage == "build":
        cfg = json.loads((ROOT / "config/restorations" / f"{target}.json").read_text())
        directory = ROOT / "local/restoration" / target
        rom = directory / "rom.sfc"
        check("ROM", rom, cfg["output"])
        provider = native_runtime.provider(target)
        if provider:
            attempt("native provider", provider.identity, target)
            if "native_sprite_gap" in cfg:
                for pack in native_runtime.product_packs(target):
                    check(pack["variable"], directory / pack["pack_file"], pack)
            else:
                attempt("native packs", native_runtime.mount, provider, target, {})
        report["upstreams"] = json.loads((ROOT / "config/upstreams.json").read_text())["repositories"]
        attempt("upstreams", m1.verify_upstreams)
        attempt("runtime patches", m1.patch_plan)
        for tool in ("cmake", "ninja", "cc", "c++"):
            if not shutil.which(tool):
                issues.append(f"missing build tool {tool}")
        experiment = ROOT / "local/experiments" / RESTORATIONS[target]["binary"]
        if not (experiment / "rom_identity.txt").is_file():
            issues.append(f"missing scaffold for {target}, run tools/m1.py --target {target} scaffold")
        elif rom.is_file():
            attempt("scaffold", m1.verify_scaffold_rom, experiment, rom)
            attempt("generation", m1.verify_generation, target, experiment, rom)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    add_product_target(parser)
    parser.add_argument("--stage", choices=("recipes", "history", "prepare", "build"), default="build",
                        help="check the catalog, historical ROMs, preparation sources or staged Linux build inputs")
    prepare_product.add_input_options(parser)
    parser.add_argument("--json", action="store_true", help="include exact paths and expected input identities")
    args = parser.parse_args()
    try:
        report = inspect(args.target, args.stage, args.from_target, args.base_rom, args.patch)
    except (KeyError, OSError, ValueError) as exc:
        report = dict(target=args.target, stage=args.stage, issues=[str(exc)])
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        if "recipes" in report:
            print(f"{args.target} {args.stage}: {report['recipes']} recipes, "
                  f"{len(report['rom_chain'])} ROMs in lineage, {len(report['files'])} pinned inputs checked")
        elif "files" in report:
            source = report.get("source", "staged")
            print(f"{args.target} {args.stage} ({source}): {len(report['files'])} pinned inputs checked")
        for issue in report["issues"]:
            print(issue, file=sys.stderr)
        if report["issues"] and args.target == ACTIVE_PRODUCT and args.stage == "build":
            print("For missing assets, check --stage prepare before running tools/prepare_product.py",
                  file=sys.stderr)
    return int(bool(report["issues"]))


if __name__ == "__main__":
    sys.exit(main())
