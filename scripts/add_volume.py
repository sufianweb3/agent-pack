#!/usr/bin/env python3
"""Add one Docker volume to a Hermes config.yaml, unless the container path is already mounted.

    add_volume.py <config.yaml> <host path>:<container path>
"""
import shutil
import sys
from pathlib import Path


def main(path: str, volume: str) -> int:
    file = Path(path)
    if not file.exists():
        return 0
    import yaml

    cfg = yaml.safe_load(file.read_text(encoding="utf-8")) or {}
    term = cfg.get("terminal") or {}
    if term.get("backend") != "docker":
        return 0
    volumes = term.get("docker_volumes") or []
    target = volume.rsplit(":", 1)[1]
    if any(target in str(v).split(":")[1:2] for v in volumes):
        return 0
    backup = file.with_name(file.name + ".before-agent-pack")
    if not backup.exists():
        shutil.copy2(file, backup)
    term["docker_volumes"] = [*volumes, volume]
    cfg["terminal"] = term
    file.write_text(yaml.safe_dump(cfg, sort_keys=False), encoding="utf-8")
    print(f"Added Docker volume {volume} (backup: {backup.name})")
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:3]))
