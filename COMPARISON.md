# Bloodlite comparisons

> The [workspace results](benchmarks/workspace-results/) and [privacy checks](benchmarks/workspace-results/privacy.json) cover the new 16 MiB SQL preview. Figures below are historical.

> This report covers the earlier preview. See the [earlier optimization trials](benchmarks/round2/), [optimized engine](benchmarks/round2/ENGINE.md), [privacy checks](benchmarks/round2/packed/privacy.json) and [tradeoffs](PERFORMANCE.md).

Three different measurement boundaries are reported separately. All runs used the same Linux VM. Only the first three engine adapters share a common timing harness.

## Browser applications

Medians across 30 fresh browser contexts and the repeat navigation in each. Chromium 156.0.8078.79 built on Debian GNU/Linux 13 (trixie). Public sites ran over HTTPS through the host network in alternating order. Observations end two seconds after load. HTTP transfer uses CDP encoded lengths, including headers where reported. The script and WASM columns classify response types. Zero standalone WASM traffic says nothing about embedded bytes or lazy execution.

| Site | Cache | Load event ms | FCP ms | Bytes | Network requests | Script bytes | WASM MIME bytes |
|---|---|---:|---:|---:|---:|---:|---:|
| https://sqliteviewer.app/ | cold | 652.500 | 352.000 | 197807.500 | 10.000 | 163569.500 | 0.000 |
| https://sqliteviewer.app/ | repeat | 153.200 | 70.000 | 378.000 | 1.000 | 0.000 | 0.000 |
| https://www.sqliteview.com/ | cold | 925.350 | 710.000 | 1094095.500 | 22.000 | 1006810.000 | 0.000 |
| https://www.sqliteview.com/ | repeat | 289.900 | 192.000 | 1357.000 | 5.000 | 901.000 | 0.000 |

Bloodlite's local gzip server delivered **2,952,023 bytes** cold and **3,617 bytes** warm. Its script contained the full engine and sample. The other sites transferred fewer bytes before the observation cutoff. Their engine readiness, local file support offline, query latency, cache disk usage and privacy are **NOT MEASURED**. No files were supplied. Public version numbers, release dates and build flags were unavailable. [Capture metadata](benchmarks/results/webapps.json) includes page titles, UTC times and response metadata. Local and public network timings are unsuitable for speedup claims.

## Desktop applications

Linux x86-64 on an isolated Xvfb display, 1440 × 900. The timer starts before process creation. Each fresh run uses a temporary home. The repeat shares that profile and starts a new process. File-system caches were not flushed. Menu timing requires a mapped popup following Alt+F. Window timings show median / p95 milliseconds. PSS samples cover the application process only, after the interaction probe. Profile bytes are logical files in the temporary home.

| Application | Profile | First window ms | Menu median ms | PSS MiB | Profile bytes |
|---|---|---:|---:|---:|---:|
| DB Browser | fresh | 470.94 / 545.45 | 492.677 | 50.6 | 1077164.000 |
| DB Browser | repeat | 190.79 / 237.89 | 210.181 | 50.5 | 1077164.000 |
| SQLiteStudio | fresh | 467.96 / 526.80 | NOT MEASURED | NOT MEASURED | NOT MEASURED |
| SQLiteStudio | repeat | 126.07 / 210.65 | NOT MEASURED | 48.3 | 1167262.000 |

DB Browser for SQLite 3.13.0 (2024-07-23 upstream, Debian 3.13.0-1+b1) used a 2,596,952-byte .deb with 6,838,272 bytes of declared installed size, excluding system dependencies. Additional packages included SQLCipher and QScintilla. Portable download size was NOT MEASURED.

SQLiteStudio 3.4.17 (2025-02-23) used a 25,950,500-byte official portable archive with 90,533,489 logical extracted bytes including bundled libraries. Installer size was NOT MEASURED. Its first window was a language choice. Its repeat window was the application. The menu probe did not establish usable readiness. X11 focus races occurred on the language window. No desktop query or file-open timing is inferred. [Binary hashes, dependencies and windows](benchmarks/results/desktop.json).

## Engine workloads

All engines receive the same deterministic 5 MiB file. The input has 10,000 orders. Each adapter is validated against Python SQLite 3.53.1 with the complete ordered results before accepting timing samples. One untimed warm-up precedes 30 measured rounds. The WASM harness rotates engine order. The separate native harness alternates its two adapters. Browser policy remains unchanged. SQL in this harness is restricted to the checked-in test corpus.

- **Blood WASM** uses the production bsqlite module with a 128 MiB memory maximum. **Official WASM** uses @sqlite.org/sqlite-wasm 3.55.0-build1, published 2026-12-09, SQLite 3.55.0. **sql.js** 1.13.0, published 2025-03-15, uses SQLite 3.49.1. Timings include prepare, stepping, conversion into JS arrays and finalization. JSON serialization is timed separately. Package builds use publisher defaults. Exact flags were unavailable.
- **Native Blood** uses the same pinned source compiled as a release shared library with Python ctypes cell access. **CLI** runs SQLite 3.46.1 from Debian 3.46.1-7+deb13u2 with -readonly -json. Each CLI timing includes process launch, database open and output capture. JSON decoding is outside its timer. The native columns are reference costs only. No speedups between different boundaries are reported.
- The dataset digest is `8e487ae05d6729b02287d21b34dd19d8b8708d73c25fb2b9c909660d3e0ebd1b`. The test harness used Node v24.22.3. Counts below are returned rows. SQLite scan counters and isolated parser time were unavailable. The first-row timer includes preparation. Retrieval includes stepping and value conversion. See the [exact SQL](benchmarks/results/engine-env.json), [all statistics](benchmarks/results/statistics.csv) and [WASM ratios](benchmarks/results/ratios.csv).

### Median milliseconds

| Workload | Rows | Blood WASM | Official WASM | sql.js | Native Blood + ctypes | CLI end to end |
|---|---:|---:|---:|---:|---:|---:|
| limit100 | 100 | 0.407 | 0.678 | 0.159 | 0.316 | 1.823 |
| limit1000 | 1000 | 1.959 | 3.308 | 0.420 | 2.730 | 2.512 |
| limit10000 | 10000 | 17.904 | 31.858 | 2.646 | 27.603 | 7.670 |
| primary | 1 | 0.040 | 0.045 | 0.059 | 0.032 | 1.643 |
| random_index | 1 | 0.050 | 0.052 | 0.077 | 0.038 | 1.636 |
| random_scan | 1 | 0.865 | 0.714 | 0.761 | 0.568 | 2.388 |
| exact | 961 | 1.340 | 1.548 | 0.297 | 1.414 | 2.218 |
| prefix | 83 | 1.040 | 1.020 | 0.971 | 0.842 | 2.977 |
| contains | 97 | 1.381 | 0.977 | 0.915 | 1.043 | 2.947 |
| nocase | 1 | 0.940 | 0.742 | 0.763 | 0.650 | 2.730 |
| and | 105 | 1.653 | 1.561 | 1.630 | 1.268 | 3.540 |
| or | 287 | 2.306 | 1.423 | 0.943 | 1.462 | 2.806 |
| date | 1668 | 3.534 | 3.287 | 0.798 | 3.027 | 2.510 |
| range | 76 | 1.280 | 0.700 | 0.632 | 0.867 | 2.400 |
| null | 1666 | 2.702 | 3.101 | 0.897 | 2.660 | 2.883 |
| in10 | 10 | 0.061 | 0.079 | 0.079 | 0.048 | 1.612 |
| in100 | 100 | 0.426 | 0.443 | 0.230 | 0.246 | 1.920 |
| in1000 | 1000 | 10.856 | 2.625 | 1.312 | 7.156 | 3.693 |
| in10000 | 10000 | 923.143 | 29.586 | 9.258 | 576.319 | 12.138 |
| asc | 100 | 0.221 | 0.310 | 0.081 | 0.231 | 1.796 |
| desc | 100 | 0.192 | 0.309 | 0.102 | 0.228 | 1.740 |
| unindexed | 100 | 1.179 | 1.476 | 1.272 | 0.755 | 2.880 |
| multi | 100 | 1.228 | 1.797 | 1.739 | 0.860 | 3.323 |
| first | 100 | 0.153 | 0.187 | 0.073 | 0.148 | 1.610 |
| deep | 100 | 0.394 | 0.298 | 0.178 | 0.330 | 2.198 |
| random_page | 100 | 0.355 | 0.289 | 0.164 | 0.309 | 1.995 |
| keyset | 100 | 0.158 | 0.182 | 0.076 | 0.162 | 1.719 |
| count | 1 | 0.028 | 0.034 | 0.044 | 0.021 | 1.692 |
| sum | 1 | 0.260 | 0.581 | 0.663 | 0.198 | 2.297 |
| avg | 1 | 0.361 | 0.583 | 0.660 | 0.236 | 2.280 |
| minmax | 1 | 0.438 | 0.933 | 0.999 | 0.279 | 2.642 |
| many | 1 | 0.667 | 1.629 | 1.884 | 0.365 | 3.228 |
| group | 3 | 1.577 | 0.954 | 1.023 | 0.949 | 2.111 |
| having | 347 | 1.561 | 1.875 | 1.092 | 1.272 | 2.509 |
| distinct | 3 | 2.757 | 0.749 | 0.793 | 1.204 | 2.226 |
| join2 | 100 | 1.912 | 0.334 | 0.146 | 1.365 | 1.767 |
| join3 | 100 | 3.309 | 0.442 | 0.179 | 2.208 | 1.935 |
| join5 | 100 | 7.120 | 0.771 | 0.356 | 4.985 | 2.246 |
| left_join | 100 | 3.180 | 6.926 | 6.494 | 2.578 | 7.279 |
| subquery | 100 | 0.527 | 0.796 | 0.749 | 0.443 | 2.675 |
| correlated | 100 | 1.704 | 0.738 | 0.495 | 1.096 | 2.346 |
| cte | 3 | 1.652 | 1.927 | 2.512 | 1.207 | 4.251 |
| window | 100 | 8.941 | 8.007 | 7.896 | 4.725 | 7.754 |
| json | 100 | 0.270 | 0.440 | 0.209 | 0.244 | 1.823 |

The adapters have different boundary costs. A result dominated by cell conversion cannot establish a language-wide advantage. Ratios use competitor median divided by Blood median. Reductions use 100 × (competitor median − Blood median) / competitor median. Negative reductions indicate slower performance.
