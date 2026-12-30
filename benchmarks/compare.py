"""Compare matched startup variants in disposable Git archives using identical tool binaries."""

import json
import os
import statistics
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

from common import R, digest, save, sh

extended = os.getenv("ROUND2") == "1"
refs = sys.argv[1:]
if len(refs) != (3 if extended else 2):
    raise SystemExit("Usage: python benchmarks/compare.py OLD NEW")
root = Path.cwd()
for idx, ref in enumerate(refs):
    commit = sh("git rev-parse --verify " + ref + "^{commit}")
    with tempfile.TemporaryDirectory() as tmp:
        target = Path(tmp)
        with subprocess.Popen(
            ["git", "archive", commit], stdout=subprocess.PIPE
        ) as proc:
            with tarfile.open(fileobj=proc.stdout, mode="r|") as ar:
                ar.extractall(tmp, filter="data")
        if proc.returncode:
            raise RuntimeError("git archive failed")
        for file in [
            "viewer.blood",
            "chrome.blood",
            "web.sh",
            "bootstrap.sh",
        ]:
            if digest(file) != digest(target / file):
                raise ValueError(
                    "Native source differs. Rebuild that commit before comparing."
                )
        compiler = (target / "compile.sh").read_text()
        known = Path("compile.sh").read_text()
        original = known.split('cd "$root"')[0].replace(
            "engine.raw.wasm", "engine.wasm"
        )
        if compiler not in (known, original):
            raise ValueError("Unrecognized compiler configuration")
        if (target / "optimize.sh").exists():
            for tool in ("optimize.sh", "optimizer/package-lock.json"):
                if digest(target / tool) != digest(tool):
                    raise ValueError("Optimizer changed. Rebuild each revision.")
        # The pre-Binaryen compiler emitted the same raw Blood module.
        for file in ["engine.wasm", "chrome.wasm", "patcher.js"]:
            if file == "engine.wasm" and not (target / "optimize.sh").exists():
                (target / file).write_bytes(Path("engine.raw.wasm").read_bytes())
                continue
            (target / file).write_bytes(Path(file).read_bytes())
        subprocess.run([sys.executable, "build.py"], cwd=tmp, check=True)

        def trial(script, *args, shaped=False):
            dest = R / ["before", "after", "packed"][idx] if extended else R
            subprocess.run(
                [sys.executable, str(root / ("benchmarks/" + script + ".py")), *args],
                cwd=tmp,
                check=True,
                env=dict(
                    os.environ,
                    RESULTS=str(dest.absolute()),
                    SOURCE_COMMIT=commit,
                    SHAPED=str(int(shaped)),
                ),
            )

        if extended:
            fixtures = target / "benchmarks/fixtures"
            fixtures.mkdir(exist_ok=True, parents=True)
            for name in ["mib1.db", "mib5.db"]:
                (fixtures / name).write_bytes(
                    (root / "benchmarks/fixtures" / name).read_bytes()
                )
            trial("revisit")
            trial("startup", "startup")
            trial("startup", "shaped", shaped=True)
            trial("phases")
        else:
            trial("startup", "variant" + str(idx))
if extended:
    subprocess.run([sys.executable, "benchmarks/round2.py", str(R)], check=True)
    sys.exit()
out = {}
for mode in ["cold", "warm"]:
    vals = []
    for idx in [0, 1]:
        rows = json.load(open(R / f"variant{idx}.json"))
        if rows["errors"]:
            raise ValueError(rows["errors"])
        vals.append(
            statistics.median(
                r["ready"]
                for r in rows["samples"]
                if r["phase"] == mode and r["i"] >= 0
            )
        )
    out[mode] = dict(
        medians_ms=vals,
        speedup=vals[0] / vals[1],
        reduction_percent=(vals[0] - vals[1]) * 100 / vals[0],
    )
print(out)
save("comparison", out)
