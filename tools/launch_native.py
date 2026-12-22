#!/usr/bin/env python3
"""Launch a native product build for interactive play.

The build needs the same environment variables that tools/m1.py sets for its
native stage. Without them the content packs are rejected at load. This tool
builds that environment, then starts the binary without a script so the user
can play.
"""
import argparse
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


sys.path.insert(0, str(ROOT / "tools"))
from native_session import check_build, prepare_session
from restoration_targets import add_product_target


def environment(target, *, interactive=False):
    """Return the environment that the native stage uses for this target."""
    import native_runtime

    env = os.environ.copy()
    env.setdefault("SNESRECOMP_APU_MASTER_CLOCK", "1")
    if not interactive:
        env["SNESRECOMP_REWIND"] = "0"
    module = native_runtime.provider(target)
    if module:
        module.identity(target)
    native_runtime.mount(module, target, env)
    return env


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    add_product_target(parser)
    parser.add_argument("--lang", choices=["en", "ja", "auto"],
                        help="override runtime language via BM_LANG (en, ja, or auto)")
    parser.add_argument("--rom", type=Path)
    parser.add_argument("--config", type=Path)
    parser.add_argument("--extra", nargs=argparse.REMAINDER,
                        help="arguments passed to the binary after the standard ones")
    args = parser.parse_args()
    binary, rom = check_build(args.target, args.rom)
    build = binary.parent
    env = environment(args.target)
    config = args.config.resolve() if args.config else prepare_session(binary, build)
    command = [str(binary), "--no-launcher",
               "--config", str(config), "--rom", str(rom)]
    if args.extra:
        command.extend(args.extra)
    if args.lang is not None:
        env["BM_LANG"] = args.lang
    print("launch:", " ".join(command))
    print("packs:", {k: v for k, v in env.items() if k.startswith("BM_")})
    return subprocess.call(command, cwd=str(build), env=env)


if __name__ == "__main__":
    sys.exit(main())
