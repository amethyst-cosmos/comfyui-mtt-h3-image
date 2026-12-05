#!/usr/bin/env python3
"""Resume the exact release weights and verify their original byte hashes."""

import argparse
import fcntl
import hashlib
import json
import shutil
import subprocess
from pathlib import Path
import os

ROOT = Path(__file__).resolve().parent
SPECS = json.loads((ROOT / "models.json").read_text())
SYSTEM = Path(os.getenv("H3_IMAGE_BUNDLED_MODELS", "/opt/h3-image-models"))
DATA = Path(os.getenv("H3_IMAGE_DATA", "/root/autodl-tmp/h3-image"))
RESERVE = 2 * 1024 ** 3


def path_for(role):
    folder = DATA / "models" if role == "diffusion" else SYSTEM
    return folder / SPECS[role]["file"]


def verify(path, spec):
    if path.stat().st_size != spec["bytes"]:
        raise ValueError(f"权重大小错误 · {path}")
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(8 * 1024 ** 2), b""):
            digest.update(chunk)
    if digest.hexdigest() != spec["sha256"]:
        raise ValueError(f"权重 SHA-256 错误 · {path}")


def stage(role):
    target = path_for(role)
    spec = SPECS[role]
    target.parent.mkdir(parents=True, exist_ok=True)
    with (target.parent / f".{target.name}.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if target.is_file():
            verify(target, spec)
            print(f"已校验 · {target}", flush=True)
            return
        partial = target.with_suffix(target.suffix + ".part")
        occupied = partial.stat().st_blocks * 512 if partial.exists() else 0
        if shutil.disk_usage(target.parent).free + occupied < spec["bytes"] + RESERVE:
            raise ValueError(f"磁盘空间不足 · {target.parent} · 权重 {spec['bytes']:,} 字节，预留 2 GiB")
        control = partial.with_name(partial.name + ".aria2")
        if not partial.exists() or control.exists() or partial.stat().st_size != spec["bytes"]:
            subprocess.run([
                "aria2c", "--no-conf", "--continue=true", "--file-allocation=none", "--auto-file-renaming=false",
                "--allow-overwrite=false", "--console-log-level=warn", "--summary-interval=20",
                "--max-connection-per-server=16", "--split=16", "--min-split-size=16M",
                "--connect-timeout=20", "--timeout=60", "--max-tries=5", "--retry-wait=5",
                "--dir", str(target.parent), "--out", partial.name, spec["url"],
            ], check=True)
        verify(partial, spec)
        partial.replace(target)
        print(f"已就绪 · {target}", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("roles", nargs="*", metavar="ROLE", help="diffusion、encoder 或 vae，默认 diffusion")
    parser.add_argument("--verify-only", action="store_true")
    parser.add_argument("--accept-model-licenses", action="store_true", help="确认同意 licenses/ 内的两份模型协议")
    args = parser.parse_args()
    if invalid := set(args.roles).difference(SPECS):
        parser.error(f"未知权重角色 · {', '.join(sorted(invalid))}")
    if not args.verify_only and not args.accept_model_licenses:
        parser.error("阅读 licenses/ 中的协议并确认许可范围后，可添加 --accept-model-licenses 下载模型")
    for role in args.roles or ["diffusion"]:
        if args.verify_only:
            verify(path_for(role), SPECS[role])
            print(f"已校验 · {path_for(role)}")
        else:
            stage(role)


if __name__ == "__main__":
    main()
