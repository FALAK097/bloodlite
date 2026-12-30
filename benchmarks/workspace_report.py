"""Generate evidence only from matching production assets and complete runs."""

import csv
import json
from analyze import R, measured, read, summary
from charts import bars

startup = read("startup")
matrix = read("matrix")
lookup = read("lookup")
privacy = read("privacy")
assert all(x["build"] == startup["build"] for x in (matrix, lookup, privacy))
assert not startup["errors"] and not lookup["errors"] and lookup["source_unchanged"]
results = {}


def record(name, values):
    values = list(values)
    assert len(values) >= 30
    results[name] = summary(values)


for phase in ["cold", "warm"]:
    for key in ["ready", "fcp", "transfer"]:
        record(
            phase + " " + key,
            (row[key] for row in measured(startup["samples"]) if row["phase"] == phase),
        )
for key, item in matrix["cases"].items():
    assert item["unchanged"] and "error" not in item
    rows = measured(item["samples"])
    reject = key == "mib17"
    assert all(
        ("16 MiB" in r["outcome"] if reject else r["outcome"] == "rows") for r in rows
    )
    record(("Reject " if reject else "Open ") + key, (r["paint"] for r in rows))
record("SQL primary key", (r["paint"] for r in measured(lookup["samples"])))
assert lookup["fixture"] == matrix["cases"]["rows1000000"]["fixture"]["sha256"]
assert len(privacy["sessions"]) == 2
for session in privacy["sessions"]:
    assert not session["marker_in_logs"] and session["unchanged"]
    assert all(r["phase"] == "boot" and not r["body"] for r in session["requests"])
(R / "statistics.json").write_text(json.dumps(results, indent=2) + "\n")
with (R / "statistics.csv").open("w") as out:
    w = csv.writer(out, lineterminator="\n")
    w.writerow(["case", *next(iter(results.values()))])
    for k, v in results.items():
        w.writerow([k, *v.values()])
bars(
    R / "open.svg",
    "Opening a snapshot",
    "Milliseconds to rows in local Chromium · 30 measured trials per file",
    [(k, [v["median"], v["p95"]]) for k, v in results.items() if k.startswith("Open ")],
    ["Median", "P95"],
)
lines = [
    "# Workspace preview",
    "",
    f"Production build {startup['commit'][:8]} · {startup['browser']} · Linux VM. See [reproduction](../README.md), [statistics](statistics.csv) and the individual runs below.",
    "",
    "![Opening trials](open.svg)",
    "",
    "Milliseconds except transfer in bytes. One separate warm-up per case. Statistics include every measured observation. P99 is exploratory.",
    "",
    "| Case | n | Median | P95 |",
    "|---|---:|---:|---:|",
]
for key, v in results.items():
    lines.append(f"| {key} | {v['n']} | {v['median']:,.2f} | {v['p95']:,.2f} |")
lines.extend(
    [
        "",
        "[Startup](startup.json) uses gzip loopback in paired empty and populated HTTP cache contexts. This is not a Cloudflare result. [Opening trials](matrix.json) run offline after startup, closing the previous worker between opens. File dispatch to mounted rows plus two animation frames approximates paint. The 17 MiB case times rejection only. All source hashes matched after testing.",
        "",
        "[SQL trials](lookup.json) use a previously opened one-million-row table. A seeded sample supplies distinct integer primary keys. Timing runs from Run to the rendered result plus two animation frames, excluding typing. Upstream SQLite checked both cells of each result.",
        "",
        "[Privacy checks](privacy.json) used synthetic canaries online and offline, including editor input. No post-ready HTTP events or uploaded request bodies were observed. The tests do not certify arbitrary input safety or a live deployment.",
    ]
)
(R / "README.md").write_text("\n".join(lines) + "\n")
