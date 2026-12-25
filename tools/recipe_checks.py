"""Validation and immutable JSON outputs for historical restoration tools."""
import json

from prepare_rom import write_new_or_verify


def require(condition, message):
    if not condition:
        raise ValueError(message)


def write_recipe(root, cfg):
    path = root / 'config/restorations' / (cfg['id'] + '.json')
    write_new_or_verify(path, (json.dumps(cfg, separators=(', ', ': ')) + '\n').encode())


def write_report(path, report):
    write_new_or_verify(path, (json.dumps(report, indent=2) + '\n').encode())
