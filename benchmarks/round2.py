"""Report the matched optimization trial separately from the historical suite."""

import csv
import json
from pathlib import Path
import sys
from analyze import measured, summary
from charts import bars

root = Path(sys.argv[1] if len(sys.argv) > 1 else "benchmarks/round2")
stats = {}
versions = []
variants = ["before", "after"]
if (root / "packed").exists():
    variants.append("packed")
for version in variants:
    folder = root / version

    def load(name):
        return json.loads((folder / (name + ".json")).read_text())

    values = stats[version] = {}
    startup = load("startup")
    versions.append(startup["commit"][:7])

    def samples(name):
        data = load(name)
        assert not data["errors"], data["errors"]
        assert data["build"] == startup["build"]
        assert data["browser"] == startup["browser"]
        return measured(data["samples"])

    def record(key, array):
        data = list(array)
        assert len(data) == 30, (key, len(data))
        values[key] = summary(data)

    for name, prefix in [("startup", "Local"), ("shaped", "Emulated")]:
        trials = samples(name)
        for phase in ["cold", "warm"]:
            rows = [r for r in trials if r["phase"] == phase]
            for field in ["ready", "fcp", "transfer"]:
                record(f"{prefix} {phase} {field}", (r[field] for r in rows))
    assert load("phases")["fixture"] == load("revisit")["fixture"]
    for action in ["open", "replacement", "reopen", "small"]:
        for field in ["dom", "paint"]:
            trials = samples("phases")
            assert all(r[action]["outcome"] == "rows" for r in trials)
            record(action + " " + field, (r[action][field] for r in trials))
    for action in ["scan", "clear"]:
        for field in ["dom", "paint"]:
            record(action + " " + field, (r[action][field] for r in samples("revisit")))
before, after = stats["before"], stats[variants[-1]]
(root / "statistics.json").write_text(json.dumps(stats, indent=2) + "\n")
with (root / "statistics.csv").open("w") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(["variant", "metric", *next(iter(before.values()))])
    for name, items in stats.items():
        for key, row in items.items():
            w.writerow([name, key, *row.values()])
bars(
    root / "ready.svg",
    "Time to usable controls",
    "Median milliseconds across 30 trials per build and condition.",
    [
        (key, [s[key + " ready"]["median"] for s in stats.values()])
        for key in ["Local cold", "Local warm", "Emulated cold", "Emulated warm"]
    ],
    versions,
)
lines = [
    "# Optimization trials",
    "",
    "![Startup comparison](ready.svg)",
    "",
    "The same Linux VM ran the builds in separate blocks. Values are milliseconds except transfer in bytes. Positive changes mean a lower median in the final build compared with the original. Each series has 30 observations after one warm-up. Browser timing includes the complete worker readiness check. See [statistics](statistics.csv) and the raw runs below.",
    "",
    " · ".join(
        f"[{variant} ({commit})]({variant})"
        for variant, commit in zip(variants, versions)
    ),
    "",
    "| Metric | "
    + " | ".join(v + " median" for v in versions)
    + " | Change | Original p95 | Final p95 |",
    "|---|" + "---:|" * (len(versions) + 3),
]
for key, a in before.items():
    b = after[key]
    medians = " | ".join(f"{s[key]['median']:,.2f}" for s in stats.values())
    lines.append(
        f"| {key} | {medians} | {100 * (1 - b['median'] / a['median']):+.1f}% | {a['p95']:,.2f} | {b['p95']:,.2f} |"
    )
lines.extend(
    [
        "",
        "Local uses gzip loopback. Emulated adds Chromium CDP latency of 40 ms and a throughput limit of 50 Mbps in each direction. Neither includes a Cloudflare deployment. Cold and warm refer to HTTP cache state in paired navigations. OS caches are shared. FCP is first contentful paint. P99 in the CSV is exploratory.",
        "",
        "Open, replace and reopen use the 5 MiB snapshot. Small uses 1 MiB after close. These diagnostic trials include controller probes. DOM records detection of mounted results, paint includes two animation frames. Scan applies the same unindexed no-match predicate to 10,000 orders after the warm-up. Clear restores the original 100 rows, checked against the initial page each time. No user file is used. Repeated access deliberately measures cache hits. It does not represent new searches.",
        "",
        "Use the [reproduction instructions](../README.md). The changes were tested together. Individual contributions and physical display latency are unknown.",
    ]
)
(root / "README.md").write_text("\n".join(lines) + "\n")

# The packed and unpacked builds carry the same WASM once decoded.
engine_file = root / "after" / "wasm.json"
if engine_file.exists():
    benchmark = json.loads(engine_file.read_text())
    queries = benchmark["queries"]
    labels = ["blood", "official", "sqljs"]
    engine_lines = [
        "# Optimized module",
        "",
        "Complete result retrieval in Node, milliseconds at median across 30 trials. Each trial checked all values against upstream SQLite. The fixed SQL corpus runs outside the user interface. No UI cache applies. See [environment and SQL](after/engine-env.json), [raw trials](after/wasm.json), [statistics](engine.csv) and [adapter methodology](../../COMPARISON.md).",
        "",
        "WASM SHA-256 after unpacking and memory capping is `"
        + benchmark["versions"]["binary"]
        + "`.",
        "",
        "| Query | bsqlite | Official SQLite | sql.js |",
        "|---|---:|---:|---:|",
    ]
    with (root / "engine.csv").open("w") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["workload", "adapter", "metric", *next(iter(before.values()))])
        for workload, group in queries.items():
            totals = []
            for adapter in labels:
                rows = group[adapter]["samples"]
                assert len(rows) == 30 and "error" not in group[adapter]
                for field in rows[0]:
                    values = [row[field] for row in rows if row[field] is not None]
                    if values:
                        distribution = summary(values)
                        writer.writerow(
                            [workload, adapter, field, *distribution.values()]
                        )
                        if field == "total":
                            totals.append(f"{distribution['median']:.3f}")
            engine_lines.append("| " + workload + " | " + " | ".join(totals) + " |")
    (root / "ENGINE.md").write_text("\n".join(engine_lines) + "\n")
