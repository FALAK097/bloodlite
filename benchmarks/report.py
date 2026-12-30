"""Render result tables and charts. All comparisons use the recorded raw arrays."""

import base64
import csv
import gzip
import hashlib
import json
import re
import statistics as st
from pathlib import Path

import brotli
from analyze import R, analyze, measured, read
from charts import bars, line

S = analyze()
root = Path(".") if R == Path("benchmarks/results") else R / "report"
root.mkdir(exist_ok=True, parents=True)
C = root / "benchmarks/charts"
C.mkdir(exist_ok=True, parents=True)


def med(key):
    return S[key]["median"]


def p95(key):
    return S[key]["p95"]


def pair(key):
    return f"{med(key):,.2f} / {p95(key):,.2f}"


def number(key):
    return f"{med(key):.3f}" if key in S else "NOT MEASURED"


def comp(a, b):
    return [med(a) / med(b), 100 * (med(a) - med(b)) / med(a)]


def write(name, body):
    if root != Path("."):
        # Analysis and launch copy refer only to the reviewed, archived run.
        if name == "BENCHMARK-SUMMARY":
            return
        body = "\n".join(
            line if line.startswith(("#", "|", "![")) else ""
            for line in body.splitlines()
        )
        body = re.sub(r"\n{3,}", "\n\n", body)
    (root / (name + ".md")).write_text(body.strip() + "\n")


def stats_table(names):
    s = "| Metric | n | Median | P95 |\n|---|---:|---:|---:|\n"
    for label, k in names:
        if k in S:
            s += f"| {label} | {S[k]['n']} | {med(k):,.2f} | {p95(k):,.2f} |\n"
        else:
            s += f"| {label} | 0 | NOT MEASURED | — |\n"
    return s


before, after = read("before"), read("after")
matrix = read("matrix")["cases"]
cycles = read("cycles")["memory"]
closed = [r["pss"] / 2**20 for r in cycles if r["label"].startswith("close")]
cold, warm = [
    comp("before." + x + ".ready", "after." + x + ".ready") for x in ("cold", "warm")
]
bars(
    C / "startup.svg",
    "Time to enabled file controls",
    "Median milliseconds · 30 runs per state · Chromium on loopback · lower is better",
    [
        (name, [med(t + "." + k + ".ready") for t in ["before", "after"]])
        for k, name in [("cold", "Empty cache"), ("warm", "Populated cache")]
    ],
    ["Original decoder", "Native decoder"]
    if R == Path("benchmarks/results")
    else ["Reference run", "Current run"],
)
line(
    C / "memory.svg",
    "Browser memory after close",
    "Process-tree PSS in MiB · 150 ms after each close · 5 MiB snapshot · cycle number",
    closed,
)
bars(
    C / "open.svg",
    "Opening a 5 MiB snapshot",
    "Milliseconds to mounted rows and two animation frames · 30 observations each",
    [
        (label, [med("phases." + k + ".paint"), p95("phases." + k + ".paint")])
        for label, k in [
            ("First open", "open"),
            ("Replace", "replacement"),
            ("Reopen", "reopen"),
        ]
    ],
    ["Median", "P95"],
)
queries = read("engine-env")
names = list(queries["queries"])
wasm = read("wasm")
native = read("native")
entries = []
table = ""
for q in names:
    k = "sql." + q + "."
    row = [q, str(queries["counts"][q])]
    for a in ["blood", "official", "sqljs", "bsqlite", "cli"]:
        row.append(number(k + a + ".total"))
    table += "| " + " | ".join(row) + " |\n"
    for other in ["official", "sqljs"]:
        b = k + "blood.total"
        c = k + other + ".total"
        if b in S and c in S and S[b]["n"] == S[c]["n"]:
            speed, reduction = comp(c, b)
            entries.append(
                dict(
                    workload=q,
                    competitor=other,
                    rows=queries["counts"][q],
                    blood_ms=med(b),
                    other_ms=med(c),
                    speedup=speed,
                    reduction_percent=reduction,
                )
            )
with (R / "ratios.csv").open("w") as f:
    w = csv.DictWriter(f, lineterminator="\n", fieldnames=list(entries[0]))
    w.writeheader()
    w.writerows(entries)
desk = read("desktop")
web = read("webapps")["sites"]
dtable = ""
for name, k in [("DB Browser", "dbbrowser"), ("SQLiteStudio", "studio")]:
    for mode in ["fresh", "repeat"]:
        key = "desktop." + k + "." + mode + "."
        dtable += (
            f"| {name} | {mode} | {pair(key + 'window')} | {number(key + 'menu')} | "
            + (
                f"{med(key + 'pss') / 2**20:.1f}"
                if key + "pss" in S
                else "NOT MEASURED"
            )
            + " | "
            + number(key + "profile")
            + " |\n"
        )
wtable = ""
for site in web:
    for phase in ["cold", "repeat"]:
        key = "web." + site.split("/")[2] + "." + phase + "."
        wtable += (
            "| "
            + site
            + " | "
            + phase
            + " | "
            + " | ".join(
                number(key + k)
                for k in [
                    "load",
                    "fcp",
                    "transfer",
                    "requests",
                    "Script",
                    "application/wasm",
                ]
            )
            + " |\n"
        )
write(
    "COMPARISON",
    f"""# Bloodlite comparisons

Three different measurement boundaries are reported separately. All runs used the same Linux VM. Only the first three engine adapters share a common timing harness.

## Browser applications

Medians across 30 fresh browser contexts and the repeat navigation in each. {after["browser"]}. Public sites ran over HTTPS through the host network in alternating order. Observations end two seconds after load. HTTP transfer uses CDP encoded lengths, including headers where reported. The script and WASM columns classify response types. Zero standalone WASM traffic says nothing about embedded bytes or lazy execution.

| Site | Cache | Load event ms | FCP ms | Bytes | Network requests | Script bytes | WASM MIME bytes |
|---|---|---:|---:|---:|---:|---:|---:|
{wtable}
Bloodlite's local gzip server delivered **{med("after.cold.transfer"):,.0f} bytes** cold and **{med("after.warm.transfer"):,.0f} bytes** warm. Its script contained the full engine and sample. The other sites transferred fewer bytes before the observation cutoff. Their engine readiness, local file support offline, query latency, cache disk usage and privacy are **NOT MEASURED**. No files were supplied. Public version numbers, release dates and build flags were unavailable. [Capture metadata](benchmarks/results/webapps.json) includes page titles, UTC times and response metadata. Local and public network timings are unsuitable for speedup claims.

## Desktop applications

Linux x86-64 on an isolated Xvfb display, 1440 × 900. The timer starts before process creation. Each fresh run uses a temporary home. The repeat shares that profile and starts a new process. File-system caches were not flushed. Menu timing requires a mapped popup following Alt+F. Window timings show median / p95 milliseconds. PSS samples cover the application process only, after the interaction probe. Profile bytes are logical files in the temporary home.

| Application | Profile | First window ms | Menu median ms | PSS MiB | Profile bytes |
|---|---|---:|---:|---:|---:|
{dtable}
DB Browser for SQLite 3.13.0 (2024-07-23 upstream, Debian 3.13.0-1+b1) used a {desk["packages"]["dbbrowser"]["bytes"]:,}-byte .deb with {desk["dbbrowser_install_bytes"]:,} bytes of declared installed size, excluding system dependencies. Additional packages included SQLCipher and QScintilla. Portable download size was NOT MEASURED.

SQLiteStudio 3.4.17 (2025-02-23) used a {desk["packages"]["studio"]["bytes"]:,}-byte official portable archive with {desk["studio_tree"]:,} logical extracted bytes including bundled libraries. Installer size was NOT MEASURED. Its first window was a language choice. Its repeat window was the application. The menu probe did not establish usable readiness. X11 focus races occurred on the language window. No desktop query or file-open timing is inferred. [Binary hashes, dependencies and windows](benchmarks/results/desktop.json).

## Engine workloads

All engines receive the same deterministic 5 MiB file. The input has 10,000 orders. Each adapter is validated against Python SQLite {queries["sqlite"]} with the complete ordered results before accepting timing samples. One untimed warm-up precedes 30 measured rounds. The WASM harness rotates engine order. The separate native harness alternates its two adapters. Browser policy remains unchanged. SQL in this harness is restricted to the checked-in test corpus.

- **Blood WASM** uses the production bsqlite module with a 128 MiB memory maximum. **Official WASM** uses @sqlite.org/sqlite-wasm 3.55.0-build1, published 2026-12-09, SQLite {wasm["versions"]["official"]}. **sql.js** 1.13.0, published 2025-03-15, uses SQLite {wasm["versions"]["sqljs"]}. Timings include prepare, stepping, conversion into JS arrays and finalization. JSON serialization is timed separately. Package builds use publisher defaults. Exact flags were unavailable.
- **Native Blood** uses the same pinned source compiled as a release shared library with Python ctypes cell access. **CLI** runs SQLite {native["cli"].split()[0]} from Debian 3.46.1-7+deb13u2 with -readonly -json. Each CLI timing includes process launch, database open and output capture. JSON decoding is outside its timer. The native columns are reference costs only. No speedups between different boundaries are reported.
- The dataset digest is `{queries["fixture"]}`. The test harness used Node {queries["node"]}. Counts below are returned rows. SQLite scan counters and isolated parser time were unavailable. The first-row timer includes preparation. Retrieval includes stepping and value conversion. See the [exact SQL](benchmarks/results/engine-env.json), [all statistics](benchmarks/results/statistics.csv) and [WASM ratios](benchmarks/results/ratios.csv).

### Median milliseconds

| Workload | Rows | Blood WASM | Official WASM | sql.js | Native Blood + ctypes | CLI end to end |
|---|---:|---:|---:|---:|---:|---:|
{table}
The adapters have different boundary costs. A result dominated by cell conversion cannot establish a language-wide advantage. Ratios use competitor median divided by Blood median. Reductions use 100 × (competitor median − Blood median) / competitor median. Negative reductions indicate slower performance.
""",
)
privacy = read("privacy")["sessions"]
unchanged = sum(c.get("unchanged", False) for c in matrix.values())
p_table = ""
for session in privacy:
    req = session["requests"]
    p_table += f"| {'Offline after Ready' if session['offline'] else 'Online'} | {sum(r['phase'] == 'boot' for r in req)} | {sum(r['phase'] != 'boot' for r in req)} | {sum(r['body'] for r in req)} | {sum(r['third_party'] for r in req)} | {session['marker_in_logs']} | {session['workers_remaining']} |\n"
write(
    "PRIVACY-REPORT",
    f"""# Local processing checks

Two clean Chromium contexts opened a loopback build with the repository CSP. One stayed online. The other disconnected after Ready. This is a functional test of each path, not a frequency estimate.

| Session | Startup requests | Later HTTP | Request body bytes | Third-party | Canary seen outside data | Workers after close |
|---|---:|---:|---:|---:|---|---:|
{p_table}
Each session generated a unique synthetic filename, table and cell value. The canary was also used as the search and filter text. Free-form SQL is unavailable, so markers in arbitrary query drafts were NOT MEASURED. The runner listened for context requests, console messages, page errors and navigation. Blob worker creation is local and excluded from HTTP counts.

Both sessions opened a file, browsed, searched table names, filtered and sorted, validated a typed JSON download, closed, ran the built-in Bookshop join, replaced the file and handled a bad header. The startup requests were GETs for the document, stylesheet, script and icon. No application analytics or database uploads were observed. No marker appeared in the captured URLs, headers, request bodies or console. The content was absent from the DOM after close.

At boot, after opening, after close and after the error, the runner checked cookies, local and session storage keys, IndexedDB databases, Cache API names, OPFS root entries and service worker registrations. Each inventory was empty. An empty Cache API does not imply an empty HTTP cache. Both source hashes matched after use. Independent input trials preserved **{unchanged}/{len(matrix)}** file hashes.

## Limits

There was no Cloudflare production URL to verify. No conclusion is drawn about injected scripts, hosting logs, extensions, device backups, back-forward cache or crash dumps. This is browser-event evidence, not packet capture or proof of secure erasure. Offline use starts after Ready. A fresh offline visit is NOT MEASURED. Tests used synthetic files only, never third-party viewers with a private database.

[Raw checks](benchmarks/results/privacy.json) · [Runner](benchmarks/privacy.py)
""",
)
close_delta = closed[-1] - closed[0]
stress = read("stress")
idle = read("idle")["samples"]
perf_table = stats_table(
    [
        ("Original empty cache", "before.cold.ready"),
        ("Optimized empty cache", "after.cold.ready"),
        ("Original populated cache", "before.warm.ready"),
        ("Optimized populated cache", "after.warm.ready"),
        ("Original warm FCP", "before.warm.fcp"),
        ("Optimized warm FCP", "after.warm.fcp"),
        ("Original full-engine decode", "decode.legacy"),
        ("Native full-engine decode", "decode.native"),
    ]
)
write(
    "PERFORMANCE",
    f"""# What changed and what still costs time

![Startup before and after](benchmarks/charts/startup.svg)

## Embedded engine decoding

The pre-change build spent a median {med("before.warm.after_js"):.1f} ms between the cached script response ending and the controls becoming usable. The original decoder allocated a binary string and called JavaScript for every byte. An isolated alternating test decoded the same payload with both APIs and compared every byte outside the timed section. The old path took {med("decode.legacy"):.1f} ms at median and the native typed-array decoder took {med("decode.native"):.1f} ms.

The sole production change in `6f842c2` selects Uint8Array.fromBase64 when available. Browsers without it keep the prior implementation. The engine, file limits, policy, DOM, worker protocol and CSP are unchanged. Both startup runs used the same cache policy and harness on the same host. The original commit was `486bb57`. They ran in separate blocks, so VM scheduling or cache drift may contribute.

{perf_table}
Times are milliseconds. Empty-cache median readiness improved by **{cold[1]:.1f}%** ({cold[0]:.2f}×) and populated-cache median readiness improved by **{warm[1]:.1f}%** ({warm[0]:.2f}×). The warm median first contentful paint moved from {med("before.warm.fcp"):.1f} to {med("after.warm.fcp"):.1f} ms, a regression in this run. The median cold response grew by {med("after.cold.transfer") - med("before.cold.transfer"):.0f} bytes. The independent privacy checks, offline demo, exact integers, write refusals and differential fixtures were retained.

## Memory retention

![Process memory after closing](benchmarks/charts/memory.svg)

The 20-session test measured Chromium process-tree proportional set size (PSS). From first to last close, sampled PSS changed by **{close_delta:+.1f} MiB**. The driver deliberately kept a synthetic File for repeated selection. After 20 additional replacements, release of that harness reference and forced garbage collection, PSS was {cycles[-1]["pss"] / 2**20:.1f} MiB. The ready state was {cycles[1]["pss"] / 2**20:.1f} MiB. A forced collection is diagnostic only. Changes in PSS can reflect allocator caching, code pages and shared processes.

Stress included 1,000 object switches, 500 inspector cycles, 100 filter and clear cycles and 1,000 fixed joins. Settled workers numbered {stress["memory"][-2]["workers"]}. The detached DOM inventory after forced collection reported a node group count of {stress.get("detached", "unknown")}. The 30-minute idle trial on the **original** build held Bookshop open. It used {idle[-1]["cpu_s"] - idle[0]["cpu_s"]:.2f} browser CPU seconds across {idle[-1]["t"]:.1f} s of wall time. This observation overlapped other tests in separate processes. There is insufficient evidence for a leak-free claim.

## Remaining work

1. The 10,000-value IN case took {med("sql.in10000.blood.total"):.1f} ms in Blood WASM versus {med("sql.in10000.official.total"):.1f} ms upstream. Median preparation was {med("sql.in10000.blood.prepare"):.1f} ms and retrieval was {med("sql.in10000.blood.retrieve"):.1f} ms. Investigate set membership and prepare costs upstream. The product does not expose this SQL path.
2. For a 5 MiB file the worker reads 100 header bytes followed by the full image and copies it into linear memory. Additional internal allocations, OS page cache and total copy count are NOT MEASURED. Evaluate bounded range reads before raising file limits.
3. The wide grid mounts all 100 rows of the current page. Test horizontal virtualization with keyboard focus and screen-reader behavior before recycling cells. The 100- and 500-column samples were refused.
4. Stop latency under a busy worker, retained DOM and memory after repeated replacement require independent investigation. Keep the worker watchdog and conservative limits in place.
""",
)


bundle = next(Path("dist/assets").glob("*.js"))
assert hashlib.sha256(bundle.read_bytes()).hexdigest() == after["build"][str(bundle)], (
    "Build does not match benchmark"
)
script = bundle.read_text()
components = {}
for name, token in [
    ("Database WASM", "binary"),
    ("UI WASM", "chromeBytes"),
    ("Bookshop", "sample"),
]:
    b64 = re.search(r"\b" + token + r'="([a-zA-Z0-9+/=]+)"', script).group(1)
    data = base64.b64decode(b64)
    if token == "binary" and data.startswith(b"\x1f\x8b"):
        data = gzip.decompress(data)
    components[name] = [
        len(data),
        len(gzip.compress(data)),
        len(brotli.compress(data, quality=9)),
    ]
    script = script.replace(b64, "", 1)
js = script.encode()
components["JS host, patcher and worker without payloads"] = [
    len(js),
    len(gzip.compress(js)),
    len(brotli.compress(js, quality=9)),
]
parts = after["files"]
totals = [sum(v[i] for v in parts.values()) for i in range(3)]
size_table = (
    "| File or isolated component | Raw B | Gzip B | Brotli B |\n|---|---:|---:|---:|\n"
)
for key, nums in [*parts.items(), ("Served assets total", totals), *components.items()]:
    size_table += f"| {key} | {nums[0]:,} | {nums[1]:,} | {nums[2]:,} |\n"
(R / "footprint.json").write_text(
    json.dumps(
        dict(
            assets=parts,
            total=totals,
            components=components,
            headers=Path("dist/_headers").stat().st_size,
        ),
        indent=1,
    )
    + "\n"
)


def status(ok):
    return "PASS" if ok else "FAIL"


def target(key, limit, percentile="p95"):
    if key not in S or S[key]["n"] < 30:
        return "NOT MEASURED"
    return status(S[key][percentile] <= limit)


def describe(key):
    if key not in S:
        return "NOT MEASURED"
    return f"{S[key]['n']} observations, p95 {p95(key):.2f} ms"


gates = []


def gate(title, state, note):
    gates.append(dict(target=title, status=state, evidence=note))


gate(
    "Compressed first transfer ≤ 4 MiB",
    target("after.cold.transfer", 4 * 2**20),
    f"Local gzip p95 {p95('after.cold.transfer'):,.0f} B",
)
gate(
    "Warm startup ≤ 800 ms",
    target("after.warm.ready", 800),
    describe("after.warm.ready") + " on loopback",
)
gate(
    "Cold startup ≤ 2.5 s",
    "NOT MEASURED",
    "No deployed URL at 50 Mbps and 40 ms RTT. Local " + describe("after.cold.ready"),
)
gate(
    "5 MiB to visible rows ≤ 250 ms",
    target("fixture.mib5.paint", 250),
    describe("fixture.mib5.paint"),
)
gate("100 MiB to rows ≤ 1.5 s", "UNSUPPORTED", "Input exceeds file limit")
gate(
    "Million-row indexed lookup ≤ 100 ms",
    "NOT MEASURED",
    "See the separate workspace suite for end-to-end SQL lookups",
)
gate(
    "Previously opened table switch ≤ 120 ms",
    target("ui.demo.switch.paint", 120),
    describe("ui.demo.switch.paint") + " on Bookshop",
)
period = st.median(read("scroll")["cadence"])
gate(
    "Grid near display cadence",
    status(med("scroll.fps") >= 0.95 * 1000 / period),
    f"Median {med('scroll.fps'):.2f} FPS. Operational threshold 95% of headless frame cadence",
)
gate(
    "P95 frame ≤ 20 ms at 60 Hz",
    target("scroll.frame", 20),
    describe("scroll.frame") + " on virtual display",
)
gate(
    "Input during work ≤ 100 ms",
    target("input.busy.paint", 100),
    describe("input.busy.paint") + " during injected worker load",
)
cancel = read("cancel")
gate(
    "Cancellation ≤ 250 ms",
    status(
        not cancel["errors"]
        and all(
            "cancel." + k + ".close" in S
            and S["cancel." + k + ".close"]["n"] >= 30
            and S["cancel." + k + ".close"]["maximum"] <= 250
            for k in ["sort", "busy"]
        )
    ),
    describe("cancel.busy.close") + " under worker saturation",
)
gate("100 MiB peak delta ≤ 512 MiB", "UNSUPPORTED", "Header refusal only")
gate(
    "Zero source modification",
    status(unchanged == len(matrix)),
    f"{unchanged}/{len(matrix)} fixture hashes unchanged",
)
gate(
    "Zero database uploads",
    status(all(not r["body"] for x in privacy for r in x["requests"])),
    "Synthetic online and offline sessions",
)
gate(
    "Zero HTTP requests after Ready",
    status(all(r["phase"] == "boot" for x in privacy for r in x["requests"])),
    "Context request events",
)
gate(
    "Zero remote third-party dependencies",
    status(all(not r["third_party"] for x in privacy for r in x["requests"])),
    "Local static build",
)
gate(
    "No sustained memory growth",
    "NOT MEASURED",
    "Short-run PSS grew. Forced GC reduced it. Long-term behavior remains unresolved.",
)
(R / "targets.json").write_text(json.dumps(gates, indent=1) + "\n")
gate_table = "| Target | Result | Scope |\n|---|---|---|\n" + "".join(
    f"| {r['target']} | {r['status']} | {r['evidence']} |\n" for r in gates
)
ftable = "| Case | Actual bytes | Rows across tables | Outcome | Median / p95 ms | Peak Δ MiB¹ |\n|---|---:|---:|---|---:|---:|\n"
for name, item in matrix.items():
    info = item["fixture"]
    out = item["samples"][-1]["outcome"].splitlines()[0]
    ftable += f"| {name} | {info['bytes']:,} | {sum(info['rows'].values()):,} | {out} | {pair('fixture.' + name + '.paint')} | {item['peak_delta'] / 2**20:.2f} |\n"
browser_table = "| Browser | Successful measured opens | 5 MiB median / p95 ms | Failures |\n|---|---:|---:|---:|\n"
for label, item in read("browsers")["targets"].items():
    key = "browser." + label + ".paint"
    browser_table += f"| {label} {item.get('version', '')} | {len(measured(item['samples']))} | {pair(key) if key in S else 'NOT MEASURED'} | {len(item['errors'])} |\n"
resource = read("resources")
memory = "| Stage | Tree peak PSS MiB | Δ vs blank MiB | Mean CPU % | Peak CPU % | CPU ms/op |\n|---|---:|---:|---:|---:|---:|\n"
for r in resource["profiles"]:
    memory += f"| {r['label']} | {r['peak_pss'] / 2**20:.1f} | {r['incremental'] / 2**20:.1f} | {r['percent']:.1f} | {round(r['peak_percent'], 1) if r['peak_percent'] is not None else '—'} | {r['cpu_s_op'] * 1000:.2f} |\n"
ex_table = "| Count | Format | Download median / p95 ms | Worker median ms | Rows/s | MiB/s | Denial median ms |\n|---:|---|---:|---:|---:|---:|---:|\n"
for size in read("export")["cases"]:
    for kind in ["csv", "json"]:
        k = "export." + size + "." + kind + "."
        ex_table += f"| {size} | {kind} | {pair(k + 'total') if k + 'total' in S else '—'} | {number(k + 'export')} | {number(k + 'rows_s')} | {number(k + 'mib_s')} | {number(k + 'denied')} |\n"
browser_metrics = stats_table(
    [
        ("Cold Ready", "after.cold.ready"),
        ("Warm Ready", "after.warm.ready"),
        ("Cold first contentful paint", "after.cold.fcp"),
        ("Warm first contentful paint", "after.warm.fcp"),
        ("Cold transfer (bytes)", "after.cold.transfer"),
        ("Repeat transfer (bytes)", "after.warm.transfer"),
        ("Engine compile¹", "boot.compiles"),
        ("UI instantiate¹", "boot.instances"),
        ("Worker initialization¹", "phases.open.worker"),
        ("Worker engine instantiation¹", "phases.open.instance"),
        ("Header read¹", "phases.open.headRead"),
        ("Header validation¹", "phases.open.header"),
        ("Full file read¹", "phases.open.fullRead"),
        ("Image open¹", "phases.open.open"),
        ("Catalog extraction¹", "phases.open.catalog"),
        ("Explorer populated", "fixture.mib5.catalog"),
        ("First page engine + conversion¹", "phases.open.page"),
        ("Final page worker transfer¹", "phases.open.transfer"),
        ("Build grid before attachment¹", "phases.open.buildDom"),
        ("Reopen to painted rows¹", "phases.reopen.paint"),
        ("Replace to painted rows¹", "phases.replacement.paint"),
    ]
)
ui_metrics = stats_table(
    [
        (name.split(".")[1] + " / " + name.split(".")[2], name)
        for name in S
        if name.startswith("ui.") and name.endswith(".paint")
    ]
    + [
        ("Input during busy worker", "input.busy.paint"),
        ("Cancel dispatched sort", "cancel.sort.close"),
        ("Cancel busy worker", "cancel.busy.close"),
        ("Recovery after busy worker", "cancel.busy.recover"),
        ("Frame interval", "scroll.frame"),
        ("Run FPS", "scroll.fps"),
        ("Estimated missed slots %", "scroll.missed_pct"),
        ("Layout per trial", "scroll.LayoutDuration"),
        ("Style recalculation per trial", "scroll.RecalcStyleDuration"),
        ("Long tasks per trial", "scroll.long"),
        ("Blocking time per trial", "scroll.tbt"),
    ]
)
write(
    "BENCHMARKS",
    f"""# Bloodlite benchmark evidence

The measured application is a **5 MiB preview**. Tests use static production output, local synthetic data and independent controllers. These results do not certify a Cloudflare deployment.

[Comparison](COMPARISON.md) · [Optimization](PERFORMANCE.md) · [Privacy](PRIVACY-REPORT.md) · [Reproduce](benchmarks/README.md) · [Raw runs](benchmarks/results) · [Statistics](benchmarks/results/statistics.csv)

## Target review

{gate_table}
## Measurement boundaries

- {after["cpu"]}, {after["logical"]} visible logical CPUs, quota of two CPU cores, {int(after["ram_limit"]) / 2**30:.0f} GiB cgroup limit. {after["os"]}, kernel {after["kernel"]}, {after["browser"]}. Linux headless tests used a virtual frame clock. No physical reference laptop or phone. OS caches were left intact. Browser processes were fresh, with default Playwright automation flags, extensions disabled and no visible developer tools.
- Production commit `{after["commit"][:12]}`, Blood {after["blood"]}, bsqlite `{after["bsqlite"]}`, Blood Web `{after["web"]}`. {after["flags"]}. Asset SHA-256s, UTC dates, hardware, available memory, runtime versions and network modes are attached to each run or its parent metadata. The VM clock supplies timestamps. No origin or bandwidth shaping is implied.
- Unless identified as diagnostic, each timed comparison used 30 observations per variant after one separate warm-up. Startup alternated cache-empty and cache-populated navigation in each of 30 independent contexts. Warm-up rows carry index −1 or a separate field. Cold here means empty HTTP cache, not a newly booted machine. The idle monitor ran in a separate browser during part of the collection. Shared VM scheduling and background work can affect tails.
- Durations use performance.now or monotonic host clocks. No screenshot time is included. The statistics file gives count, minimum, maximum, mean, median, nearest-rank p90/p95/p99 and sample standard deviation. P99 is exploratory below 100 observations. Frame observations within a trial are correlated. No winsorization or aggregate score. Failed comparisons are recorded separately. A zero below timer resolution does not imply no work.
- The preview uses a 100-row page. Opening starts at file change dispatch, after file selection. It ends after the table is mounted and two animation frames. On 1440 × 1600 the first 40 rows fit. This approximates presentation, not physical display latency. First 200 simultaneously rendered rows are UNSUPPORTED. Blank, metadata-only and refusal rows measure time to feedback. First arbitrary SQL availability is UNSUPPORTED.

## Application size

{size_table}
Rows below the served total are explanatory components already present in the script. They must not be added to the total. Payloads are base64 encoded in one external script. Gzip and Brotli use quality 9. The network trials served gzip and included HTTP overhead. The deployment header file is {Path("dist/_headers").stat().st_size} additional bytes. There are no downloadable fonts. Cold and warm network request medians were {med("after.cold.requests"):.0f} and {med("after.warm.requests"):.0f}. HTTP disk cache footprint is NOT MEASURED. Byte counts are not RAM.

## Startup and database phases

{browser_metrics}
Times are milliseconds unless otherwise labeled. The local server used the reviewed CSP and immutable hashed assets. The application becomes Ready once a worker has initialized and the controls are enabled. First contentful paint is the available visual milestone. A formal browser TTI score is NOT MEASURED.

¹ A separate diagnostic pass wrapped browser APIs and worker boundaries in memory. It did not change the files in dist. First-open instrumentation used a fresh navigation. Worker timing includes messaging. Compilation can benefit from browser code caches. The file-reading stages overlapped no network access. Do not add overlapping medians.

![Opening and replacing](benchmarks/charts/open.svg)

## Synthetic matrix

Seed 140297, upstream SQLite {after["sqlite"]}. Integrity and foreign key checks ran before testing. The 5 MiB fixture has a skewed order stream, foreign keys, timestamps, text, numeric values, UUIDs, JSON, Unicode and binary fields. The first table is analytics. The row-count series isolates a narrow integer table. Size fixtures use padding rows and variable binary payloads. Unsupported files pass through the real picker and header guard. No limit changes were made.

{ftable}
¹ Each peak delta uses an extra instrumented opening relative to the same browser just before dispatch. It is a sampled PSS delta, not allocation accounting. A short peak can be missed. The oversize diagnostic observed only a 100-byte header read in the worker. [Per-table counts, file digests and raw observations](benchmarks/results/matrix.json).

## UI and responsiveness

{ui_metrics}
The standard scrolling task moved both axes on 100 × 50 data cells for 10 seconds per run. There were {med("scroll.cells"):.0f} mounted cells including row numbers and {med("scroll.nodes"):.0f} DOM elements. Frame cadence was {period:.2f} ms. Frame p99 was {S["scroll.frame"]["p99"]:.2f} ms. The single 30-second rapid-scroll trace recorded {med("rapid.fps"):.1f} FPS. Estimated missed slots round each frame interval to multiples of the measured idle cadence. This is requestAnimationFrame timing, not compositor telemetry. Blocking time sums task duration above 50 ms.

In the [pilot](benchmarks/results/cancel-initial.json), three fast sorts completed before a delayed stop. The measured sort test requested cancellation in the same task as dispatch.

Input timing uses a synthetic table-name input event followed by two animation frames while the worker is still busy. The worst-case test injects a five-second CPU loop into an isolated worker with Playwright. Stop timing includes dispatch and receipt of the worker-close event. This stress result can include debugging-protocol delay. Do not extrapolate the quick sort results to an uninterruptible job. [Cancellation trials](benchmarks/results/cancel.json).

## Memory and CPU diagnostics

{memory}
The browser-tree baseline was {resource["baseline"]["pss"] / 2**20:.1f} MiB PSS. A separate instrumented opening shows {next(r["amplification"] for r in resource["profiles"] if r["label"] == "open5"):.2f}× amplification relative to a blank browser. Worker linear memory at first page was {med("phases.open.linear") / 2**20:.2f} MiB. RSS sums can count shared pages twice, so comparisons use Linux proportional set size. USS, unadjusted RSS sums, heap and DOM counters remain in the records. Isolated worker RSS, DOM bytes, internal engine copies and precise allocation peaks are NOT MEASURED.

A [partial profile](benchmarks/results/resources-tab-error.json) ended before the background probe because Playwright required an explicit context. The rerun used an explicit browser context. The CPU monitor samples live Chromium descendants at about 75 ms plus process-read overhead, normalized to two cores. Each line represents one profiling session, typically batching 30 operations. CPU seconds derive from cumulative user and system counters. Short intervals and subprocess exits can distort estimates. Dashes indicate unavailable intervals. Background tab visibility was reported as hidden = {resource.get("hidden")}. No confirmed background-idle claim is made unless hidden. [Lifecycle runs](benchmarks/results/resources.json) · [20 closes and replacements](benchmarks/results/cycles.json).

## Export

{ex_table}
Initial burst tests timed out after ten consecutive downloads per supported size. See [export pilot](benchmarks/results/export-initial.json) and [profiling pilot](benchmarks/results/resources-initial.json). The measured runs used explicit clicks with a 180 ms pause outside each timed download. The raw worker duration field includes time between messages in some trials and is excluded from analysis.

Alternating CSV and typed JSON runs used integer, NULL, multilingual, multiline and formula-like data. The controller validated downloaded values and exact integer tokens. Total time includes browser download completion and controller overhead. Worker time includes requery, encoding and the bounded transfer buffer. Rejections are not throughput measurements. REAL and BLOB exports are unsupported, as are exports above 5,000 rows or 1 MiB.

## Browser coverage

{browser_table}
These Linux headless runs used fresh contexts, disconnected after Ready, checked the sample join, then opened the local 5 MiB file. Their loopback server did not apply compression. Statistics cover successful attempts only. WebKit could not start because of missing system libraries. Raw errors are in [browser results](benchmarks/results/browsers.json). Playwright WebKit is not Safari. Safari, iOS Safari, Chrome Android, physical touch devices and deployed Cloudflare are NOT MEASURED.

## Incomplete coverage

Database-wide search, column-name search, arbitrary editor input, multiple simultaneous filters, range selection, resizing data columns, million-row scrolling and the largest requested exports remain UNSUPPORTED. Physical display latency, paint/compositing breakdown, low-memory fault injection, precise retained buffers, sidebar and window resize timing, copy latency, rapid typing correctness, export cancellation and complete privacy auditing are NOT MEASURED. The 30-minute idle observation is on the pre-change build. Review raw failures and host limitations before any release decision.
""",
)
write(
    "BENCHMARK-SUMMARY",
    f"""# Bloodlite preview · measured highlights

- On a Linux VM in local Chromium, median warm startup improved from {med("before.warm.ready"):.1f} to **{med("after.warm.ready"):.1f} ms** after changing the embedded-byte decoder.
- A 5 MiB synthetic snapshot reached visible rows in **{med("fixture.mib5.paint"):.1f} ms median** and {p95("fixture.mib5.paint"):.1f} ms p95 across 30 trials.
- The complete local gzip first visit transferred **{med("after.cold.transfer") / 2**20:.2f} MiB**, including the engine and sample.
- No post-ready HTTP requests or database uploads were observed in the two tested local workflows.

These are local preview results. The file limit is 5 MiB. Heavy-worker cancellation, memory retention and deployed performance require further work. No overall speed ranking is warranted.

[Methodology](BENCHMARKS.md) · [Engine and application comparisons](COMPARISON.md) · [Privacy scope](PRIVACY-REPORT.md)
""",
)
