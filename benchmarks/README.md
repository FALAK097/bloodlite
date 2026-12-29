# Bloodlite performance lab

Run from the repository root. This is a Linux x86-64 test harness. Only synthetic databases belong in this directory. Files in fixtures/ are local and ignored. The static application imports none of these scripts.

## Setup

Use the production build from the [root instructions](../README.md). The measured host used Debian 13, Python 3.12.14 with SQLite 3.53.1, Node 24.22.3 and Chromium 156.0.8078.79. You need Git, a Python build with SQLite serialization, npm, Chromium, curl, dpkg-deb and tar. The large fixture run uses one new disk file at a time. Allow at least 3 GiB of free space **after** the build and browser installation.

```sh
bash bootstrap.sh
python3 -m venv benchmarks/.venv
. benchmarks/.venv/bin/activate
python -m pip install -r benchmarks/requirements.txt
npm ci --ignore-scripts --prefix benchmarks
bash benchmarks/run.sh quick
```

The quick suite generates the default fixtures and runs two startup pairs, selected opening and refusal cases, the privacy tests and the three WASM adapters. It is a smoke test. Use the full suite for measurements. The local HTTP server binds only to loopback. Set CHROMIUM if the browser executable differs from /usr/bin/chromium.

### Optional comparison tools

```sh
python benchmarks/install.py desktop
python benchmarks/install.py edge webkit
python benchmarks/install.py chrome
python -m playwright install firefox webkit
```

The installer checks SHA-256 before extracting downloaded archives under benchmarks/tools. Google rotates its current stable package. If the digest changes, supply a reviewed local executable with GOOGLE_CHROME and record its version. Edge also supports EDGE. Playwright's WebKit is distinct from Safari. Desktop probes require a working Qt/X11 runtime, xkbcomp and an unused private X display :196. The SQLiteStudio prompt and DB Browser menu have different meanings. See [the comparison](../COMPARISON.md).

The native bsqlite adapter uses the same disposable Blood checkout as compile.sh, including viewer.blood copied into pkg/bsqlite/cabi/bloodlite.blood. Reuse the temporary dependency path printed by bootstrap.sh.

```sh
export WORK=/path/to/printed/directory
export PATH="$WORK/compiler:$WORK/llvm/usr/lib/llvm-19/bin:$PATH"
export LD_LIBRARY_PATH="$WORK/llvm/usr/lib/x86_64-linux-gnu"
bash benchmarks/native.sh "$WORK/blood"
```

This produces /tmp/libbsqlite.so and /tmp/bsqlite.h. Alternatively set BSQLITE_LIB and SQLITE_CLI to trusted local paths. Use a dedicated test host because these paths are in a shared temporary directory.

## Commands

| Command after `bash benchmarks/run.sh` | What it runs |
| --- | --- |
| `fixtures` | Default 1/5 MiB, 1,000/5,000-row exports, 50-column and Bookshop fixtures |
| `matrix` | All 33 cases, generated one at a time. KEEP=1 retains new files and requires extra disk space. |
| `engine wasm` | Official SQLite WASM, sql.js and bsqlite WASM |
| `engine` | WASM plus native bsqlite and SQLite CLI |
| `browser` | Startup, diagnostic phases, interactions, exports and browser matrix |
| `scroll` | 30 × 10 s and one 30 s rapid trial |
| `privacy` | Online and offline canaries |
| `memory` | Session cycles, stress, CPU and memory profiles, real 30-minute idle |
| `competitors` | Desktop launch tests and paced public landing-page requests |
| `compare 486bb57 HEAD` | Rebuild static shells from two Git revisions and rerun paired startup trials |
| `full` | All of the above, including public website visits and cancellation. Provision optional tools first. |
| `reports` | Regenerate Markdown, CSV, JSON summaries and SVG charts from a complete result directory |

Use `RESULTS=benchmarks/runs/my-run` to select an output directory. The wrapper defaults to benchmarks/runs/current. Use a separate output directory per experiment. Reports from a custom output directory go into its report/ subdirectory. New runs emit tables and charts only. The reviewed narrative and public summary apply exclusively to the archived runs. To regenerate the published files without running any new measurements, use `RESULTS=benchmarks/results bash benchmarks/run.sh reports` with the exact production build present. The generator checks the bundle digest. Standalone scripts use benchmarks/results by default, so set RESULTS when running them independently.

Set N to change the default 30 rounds for individual timing suites. The full command sets 30. Negative indices are warmups. CPU, functional privacy, stress, rapid scrolling and fault evidence are separate diagnostics. JSON contains the original protocol events and measurements. [Statistics](results/statistics.csv) uses nearest rank for p90, p95 and p99 and sample deviation. [Long-form measurements](results/measurements.csv) include measured numeric series. [WASM ratios](results/ratios.csv) cover matched queries only. Time units are milliseconds except explicit seconds fields. Memory and transfer use bytes, FPS and rows/s are rates.

## Controls and limitations

- Run suites sequentially on an otherwise quiet host. The idle trial in the checked-in data overlapped other isolated controllers. A short desktop discovery probe overlapped part of the native engine suite. Browser scheduling, shared memory and OS caches can change results. Native and JavaScript conversion overheads differ.
- The on-disk fixture manifest is validated before reuse. To create a particular database outside the default selection use `RESULTS=benchmarks/runs/custom python benchmarks/generate.py rows1000000 wide100`. The product still applies its normal limits.
- The workload oracle is upstream Python SQLite in read-only mode. Each full result is checked, in order, before its timing enters the comparison. Duplicate column names in CLI JSON are read positionally. The production preview has no arbitrary SQL endpoint. The benchmark engine process accepts only the suite's fixed SQL.
- Only compare trusted revisions. compare.py refuses changes in native sources or build scripts because a fresh toolchain build is needed in that case. The comparison uses identical generated WASM assets across the two shell revisions.
- The public-site runner performs page loads with no accounts or user files, stops a site's sequence on an error and does not bypass challenges. Its network timings cannot be compared directly with loopback. Record production results only after verifying the origin serves the identical artifact.
