"""Locate historical test inputs without replacing the original captures."""
from pathlib import Path

LOCAL = Path(__file__).resolve().parents[1] / 'local'


def capture_dir(name):
    recovered = LOCAL / 'recovered-captures' / name
    return recovered if recovered.is_dir() else LOCAL / 'captures' / name
