"""Opt-in pinned Linux artifacts, extracted without root or package scripts."""

import hashlib
import json
import subprocess
import sys
from pathlib import Path

root = Path("benchmarks/tools")
root.mkdir(exist_ok=True)
for name, (url, sha, group) in json.load(open("benchmarks/packages.json")).items():
    if group not in sys.argv[1:]:
        continue
    target = root / group
    target.mkdir(exist_ok=True)
    f = target / name
    if not f.exists():
        subprocess.run(["curl", "--retry", "2", "-fsSL", url, "-o", str(f)], check=True)
    with f.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != sha:
            raise ValueError(
                f"Unexpected checksum for {name}, version may have changed"
            )
    if name.endswith(".deb"):
        subprocess.run(["dpkg-deb", "-x", f, target], check=True)
    else:
        subprocess.run(["tar", "-xf", f, "-C", target], check=True)
