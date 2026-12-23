"""Build host commands and environments for native and WSL sessions."""
import os
from pathlib import Path
import subprocess
import sys


def host_path(path: Path, platform: str) -> str:
    if platform == "windows" and sys.platform != "win32":
        return subprocess.check_output(["wslpath", "-w", str(path)], text=True).strip()
    return str(path)


def host_command(platform, executable, *, config, rom, script):
    # WSL runs the executable by its Linux path. The host opens the other files.
    return [str(executable), "--no-launcher", "--config", host_path(config, platform),
            "--rom", host_path(rom, platform), "--script", host_path(script, platform)]


def pack_environment(target, platform):
    from native_runtime import verified_product_packs
    return {pack["variable"]: host_path(path, platform)
            for pack, path in verified_product_packs(target)}


def host_environment(platform, packs, *, dump_dir=None, settings=None):
    """Forward verified paths once. Headless probes own all game settings."""
    env = os.environ.copy()
    values = dict(packs)
    if dump_dir is not None:
        env = {k: v for k, v in env.items()
               if not k.startswith(("BM_", "M1_", "SNESRECOMP_", "SDL_"))}
        values.update(SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy",
                      SNESRECOMP_APU_MASTER_CLOCK="1", SNESRECOMP_REWIND="0",
                      SNESRECOMP_DUMP_DIR=host_path(dump_dir, platform))
    if settings:
        values.update(settings)
    env.update(values)
    if platform == "windows" and sys.platform != "win32":
        # A pre-existing /p flag would translate our Windows paths a second time.
        inherited = env.get("WSLENV", "").split(":") if dump_dir is None else []
        keep = [key for key in inherited if key and key.partition("/")[0] not in values]
        env["WSLENV"] = ":".join([*keep, *sorted(values)])
    return env
