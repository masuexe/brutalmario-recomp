"""Compare assisted practice entry on prepared Linux and Windows hosts from WSL."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess
import sys
import uuid

from active_host import ROOT, TARGET, WINDOWS_BINARY, run_session
import native_build
from practice_script import FAST_STARTUP
from sprite_gap_checks import require
from sprite_replay import check_timing, native_host, outputs

# Script end frame, room (None for overworld), additional launcher options.
CASES = {
    "fresh": (2034, 0x0FF, []),
    "reload": (982, 0x0FF, []),
    "overworld-save": (984, 0x0FF, []),
    "legacy": (2501, 0x0FF, ["--legacy-entry"]),
    "complete": (2046, 0x0FF, ["--complete-all"]),
    "complete-legacy": (2513, 0x0FF, ["--complete-all", "--legacy-entry"]),
    "stars": (2036, 0x0FF, ["--stars", "99"]),
    "map": (2066, None, ["--map", "6", "--x", "0x128", "--y", "0x1e8"]),
    "room151": (2042, 0x151, []),
    "swim": (2038, 0x0FF, ["--invincible", "--air-swim"]),
    "swim190": (2025, 0x190, ["--invincible", "--air-swim"]),
}
PROBE = "dump arrival\nturbo on\nwait 60\ndump first\nwait 60\ndump later\nquit\n"


def emit_pair(directory, play_dir, options):
    scripts = []
    for launcher in ("play_native_cheats", "play_windows_target"):
        path = directory / (launcher + ".script")
        subprocess.run([sys.executable, "-B", str(ROOT / "tools" / (launcher + ".py")),
                        "--target", TARGET, "--play-dir", str(play_dir), *options, "--emit", str(path)],
                       check=True, stdout=subprocess.DEVNULL)
        scripts.append(path.read_bytes())
    require(scripts[0] == scripts[1], f"{directory}: launcher scripts differ")
    return scripts[0].decode()


def run_probe(path, script, times, *, platform="linux", seed=None):
    proc, session = run_session(path, script, capture_pixels=False, seed_save=seed,
                                platform=platform, extra_env={"BM_LANG": "en"})
    require(proc.returncode == 0, f"{path}: {proc.stderr[-1000:]}")
    hashes = outputs(session, script.encode())
    check_timing(session, times)
    return hashes


def check_entry(path, room, options, tags):
    positions = []
    for tag in tags:
        w = (path / (tag + ".wram.bin")).read_bytes()
        where = f"{path}/{tag}"
        if room is None:
            require(w[0x100] == 0x0E and w[0x1F11:0x1F13] == b"\x06" * 2 and
                    w[0x1F17:0x1F1F] == bytes.fromhex("2801e801") * 2 and
                    w[0x1F1F:0x1F27] == bytes.fromhex("12001e00") * 2, f"{where}: wrong map position")
            continue
        require(w[0x100] == 0x14 and not w[0x71] and int.from_bytes(w[0x10B:0x10D], "little") == room,
                f"{where}: room {room:03x} not active")
        if "--complete-all" in options:
            require(w[0x1EA2:0x1F02] == b"\x9f" * 96 and w[0x1F02:0x1F11] == b"\xff" * 15 and
                    w[0x1F27:0x1F2B] == b"\x01" * 4, f"{where}: missing completion flags")
        if "--stars" in options:
            require(w[0xF48] == 99, f"{where}: incorrect star count")
        if "--air-swim" in options:
            require((w[0x85], w[0x1490]) == (1, 0x40), f"{where}: swim or invincibility inactive")
        if room == 0x0FF:
            for slot in (8, 9):
                require((w[0x14C8 + slot], w[0x1AB9E + slot]) == (8, 0x2A),
                        f"{where}: incorrect actor in slot {slot}")
            positions.append(w[0xD8 + 9] | (w[0x14D4 + 9] << 8))
        if room == 0x151 and tag != "arrival":
            actors = [w[0x1AB9E + s] for s in range(12) if w[0x14C8 + s]]
            require(actors == [0x9C] * 3, f"{where}: missing room 151 actors")
    if positions:
        require(positions[1] != positions[2], f"{path}: stationary actor in slot 9")


def run_case(root, name, *, windows=False):
    frame, room, flags = CASES[name]
    directory = root / name
    directory.mkdir(parents=True)
    options = (["--room", hex(room)] if room is not None else []) + flags
    fresh = root / "fresh/linux"
    profile = {"reload": fresh, "overworld-save": root / "seed"}.get(name, directory)
    seed = profile / "saves/save.srm" if profile != directory else None
    # Completion launches select fresh startup even with a save in the profile.
    script = emit_pair(directory, fresh if "--complete-all" in flags else profile, options)
    if room is None or "--legacy-entry" in flags:
        script = "turbo on\n" + script
    script += PROBE
    times = {"arrival": frame, "first": frame + 60, "later": frame + 120}
    if not windows:
        run_probe(directory / "linux", script, times, seed=seed)
    else:
        with ThreadPoolExecutor(max_workers=2) as pool:
            jobs = [pool.submit(run_probe, directory / host, script, times, platform=host, seed=seed)
                    for host in ("linux", "windows")]
            linux, win = [job.result() for job in jobs]
        for tag in times:
            filename = tag + ".wram.bin"
            require(linux[filename] == win[filename], f"{directory}: {filename} differs")
        (directory / "outputs.json").write_text(json.dumps({"linux": linux, "windows": win}, indent=2))
    check_entry(directory / "linux", room, flags, times)


def main():
    hosts = {"linux": native_host(TARGET),
             "windows": native_build.verify_binary(TARGET, WINDOWS_BINARY, windows=True)}
    root = ROOT / "local/captures" / f"{TARGET}-parity-{uuid.uuid4().hex[:12]}"
    root.mkdir(parents=True)
    print(root, flush=True)
    (root / "hosts.json").write_text(json.dumps(hosts, indent=2))
    # Generate a second save by walking to 1-1, independent of the assisted room save.
    seed = FAST_STARTUP + ("wait 60\npress left 30\nwait 150\npress y 2\n"
                           "until 0100 == 14 600\nwait 30\ndump entry\nquit\n")
    run_probe(root / "seed", seed, {"entry": 2058})
    for name in CASES:
        run_case(root, name, windows=True)
        print(f"{name}: matching arrival, +60 and +120 WRAM", flush=True)


if __name__ == "__main__":
    main()
