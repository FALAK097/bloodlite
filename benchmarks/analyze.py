"""Regenerate descriptive statistics from full raw results, never pooled scores."""

import csv
import json
import math
import os
import statistics as st
from collections import defaultdict
from pathlib import Path

R = Path(os.getenv("RESULTS", "benchmarks/results"))


def read(name):
    return json.loads((R / (name + ".json")).read_text())


def measured(rows):
    return [r for r in rows if r.get("i", 0) >= 0]


def summary(values):
    x = sorted(values)

    def p(n):
        return x[math.ceil(n * len(x) / 100) - 1]

    return dict(
        n=len(x),
        minimum=x[0],
        maximum=x[-1],
        mean=st.mean(x),
        median=st.median(x),
        p90=p(90),
        p95=p(95),
        p99=p(99),
        p99_exploratory=len(x) < 100,
        stdev=st.stdev(x) if len(x) > 1 else None,
    )


def analyze():
    series = defaultdict(list)

    def add(key, values):
        for value in values:
            if type(value) in (int, float) and math.isfinite(value):
                series[key].append(value)

    def record(prefix, rows, fields):
        for f in fields.split():
            add(prefix + "." + f, (row.get(f) for row in rows))

    for f in ["before", "after"]:
        for mode in ["cold", "warm"]:
            rows = [x for x in measured(read(f)["samples"]) if x["phase"] == mode]
            record(
                f + "." + mode,
                rows,
                "ready fcp response js_end after_js transfer requests",
            )
    record("decode", measured(read("decode")["decoded"]), "native legacy")
    for name, item in read("matrix")["cases"].items():
        record("fixture." + name, measured(item["samples"]), "catalog dom paint rows")
    for name in ["open", "reopen", "replacement", "small"]:
        rows = [s[name] for s in measured(read("phases")["samples"])]
        record("phases." + name, rows, "dom paint")
        for key in [
            "headRead",
            "fullRead",
            "open",
            "catalog",
            "header",
            "columns",
            "foreign",
            "page",
            "buildDom",
            "instance",
            "linear",
            "transfer",
            "readBytes",
        ]:
            # Multiple worker responses can carry a sample. Use peak memory, final data transfer, and first instance.
            values = []
            for row in rows:
                arr = [r[key] for r in row["probe"]["replies"] if key in r]
                if arr:
                    values.append(max(arr) if key == "linear" else arr[-1])
            add("phases." + name + "." + key, values)
        add(
            "phases." + name + ".tbt",
            (sum(max(0, x[1] - 50) for x in row["probe"]["tasks"]) for row in rows),
        )
        add(
            "phases." + name + ".worker",
            (
                next(r["age"] for r in row["probe"]["replies"] if "instance" in r)
                for row in rows
            ),
        )
    for metric in ["compiles", "instances"]:
        add(
            "boot." + metric,
            (
                r["open"]["probe"][metric][0]
                for r in measured(read("phases")["samples"])
                if r["open"]["probe"][metric]
            ),
        )
    for f, k in [("wasm", "queries"), ("native", "data")]:
        for q, engines in read(f)[k].items():
            for engine, d in engines.items():
                if "error" not in d:
                    record(
                        "sql." + q + "." + engine,
                        d["samples"],
                        "total prepare first retrieve json rows_s linear",
                    )
    for site, rows in read("webapps")["sites"].items():
        for state in ["cold", "repeat"]:
            record(
                "web." + site.split("/")[2] + "." + state,
                [x for x in measured(rows) if x["phase"] == state and "error" not in x],
                "load fcp transfer requests Script application/wasm",
            )
    for app in ["dbbrowser", "studio"]:
        for mode in ["fresh", "repeat"]:
            record(
                "desktop." + app + "." + mode,
                [
                    x
                    for x in measured(read("desktop")["samples"])
                    if x["app"] == app and x["state"] == mode and "error" not in x
                ],
                "window menu rss pss uss profile",
            )
    for row in measured(read("ui")["samples"]):
        for category in ["demo", "data"]:
            for label, result in row[category].items():
                record("ui." + category + "." + label, [result], "dom paint")
    for label, entry in read("browsers")["targets"].items():
        record("browser." + label, measured(entry["samples"]), "ready paint")
    for count, item in read("export")["cases"].items():
        for r in measured(item["samples"]):
            key = "export." + count + "." + r["kind"]
            record(key, [r], "total bytes rows_s mib_s denied")
            record(key, [r["worker"]], "export transfer linear")
    for r in measured(read("cancel")["samples"]):
        if "error" in r:
            continue
        record("cancel." + r["method"], [r], "dispatch close recover")
        if r.get("input") and r["input"]["stillBusy"]:
            record("input." + r["method"], [r["input"]], "paint")
    scroll = read("scroll")
    period = st.median(scroll["cadence"])
    for r in measured(scroll["samples"]):
        key = "rapid" if r["rapid"] else "scroll"
        frames = r["frames"]
        add(key + ".frame", frames)
        dropped = sum(max(0, round(t / period) - 1) for t in frames)
        add(key + ".missed_pct", [dropped * 100 / (len(frames) + dropped)])
        record(key, [r], "fps cells rows nodes")
        for k in ["LayoutDuration", "RecalcStyleDuration", "TaskDuration"]:
            add(key + "." + k, [1000 * (r["after"][k] - r["before"][k])])
        add(key + ".long", [len(r["longTasks"])])
        add(
            key + ".tbt", [sum(max(0, duration - 50) for _, duration in r["longTasks"])]
        )
        add(key + ".p95_per_run", [summary(frames)["p95"]])
    for row in read("resources")["profiles"]:
        record(
            "cpu." + row["label"],
            [row],
            "seconds percent peak_percent cpu_s_op incremental peak_pss",
        )
    for name in ["cycles", "stress"]:
        for r in read(name)["memory"]:
            group = r["label"].rstrip("0123456789")
            record(name + "." + group, [r], "pss uss rss_sum workers")
    out = {k: summary(v) for k, v in sorted(series.items()) if v}
    (R / "statistics.json").write_text(
        json.dumps(out, indent=1, allow_nan=False) + "\n"
    )
    with (R / "statistics.csv").open("w") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["series", *next(iter(out.values())).keys()])
        for key, v in out.items():
            w.writerow([key, *v.values()])
    with (R / "measurements.csv").open("w") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["series", "observation", "value"])
        for key, values in sorted(series.items()):
            w.writerows((key, i, v) for i, v in enumerate(values, 1))
    return out


if __name__ == "__main__":
    analyze()
