# Bloodlite benchmark evidence

> The [workspace results](benchmarks/workspace-results/) and [privacy checks](benchmarks/workspace-results/privacy.json) cover the new 16 MiB SQL preview. Figures below are historical.

> This report covers the earlier preview. See the [earlier optimization trials](benchmarks/round2/), [optimized engine](benchmarks/round2/ENGINE.md), [privacy checks](benchmarks/round2/packed/privacy.json) and [tradeoffs](PERFORMANCE.md).

The measured application is a **5 MiB preview**. Tests use static production output, local synthetic data and independent controllers. These results do not certify a Cloudflare deployment.

[Comparison](COMPARISON.md) · [Optimization](PERFORMANCE.md) · [Privacy](PRIVACY-REPORT.md) · [Reproduce](benchmarks/README.md) · [Raw runs](benchmarks/results) · [Statistics](benchmarks/results/statistics.csv)

## Target review

| Target | Result | Scope |
|---|---|---|
| Compressed first transfer ≤ 4 MiB | PASS | Local gzip p95 2,952,023 B |
| Warm startup ≤ 800 ms | PASS | 30 observations, p95 178.30 ms on loopback |
| Cold startup ≤ 2.5 s | NOT MEASURED | No deployed URL at 50 Mbps and 40 ms RTT. Local 30 observations, p95 420.60 ms |
| 5 MiB to visible rows ≤ 250 ms | PASS | 30 observations, p95 149.70 ms |
| 100 MiB to rows ≤ 1.5 s | UNSUPPORTED | 5 MiB cap enforced |
| Million-row indexed lookup ≤ 100 ms | UNSUPPORTED | Generated million-row file exceeded the cap |
| Previously opened table switch ≤ 120 ms | PASS | 30 observations, p95 48.20 ms on Bookshop |
| Grid near display cadence | PASS | Median 59.25 FPS. Operational threshold 95% of headless frame cadence |
| P95 frame ≤ 20 ms at 60 Hz | PASS | 17782 observations, p95 16.80 ms on virtual display |
| Input during work ≤ 100 ms | PASS | 30 observations, p95 26.40 ms during injected worker load |
| Cancellation ≤ 250 ms | FAIL | 30 observations, p95 2031.90 ms under worker saturation |
| 100 MiB peak delta ≤ 512 MiB | UNSUPPORTED | Header refusal only |
| Zero source modification | PASS | 33/33 fixture hashes unchanged |
| Zero database uploads | PASS | Synthetic online and offline sessions |
| Zero HTTP requests after Ready | PASS | Context request events |
| Zero remote third-party dependencies | PASS | Local static build |
| No sustained memory growth | NOT MEASURED | Short-run PSS grew. Forced GC reduced it. Long-term behavior remains unresolved. |

## Measurement boundaries

- AMD EPYC 9V74 80-Core Processor, 3 visible logical CPUs, quota of two CPU cores, 8 GiB cgroup limit. Debian GNU/Linux 13 (trixie), kernel 6.18.64, Chromium 156.0.8078.79 built on Debian GNU/Linux 13 (trixie). Linux headless tests used a virtual frame clock. No physical reference laptop or phone. OS caches were left intact. Browser processes were fresh, with default Playwright automation flags, extensions disabled and no visible developer tools.
- Production commit `6f842c23f7f4`, Blood 0.0.26 9278c48e, bsqlite `3a4ccc4d53ec1cc0ef19a541a2c35c416b14af9d`, Blood Web `49f7dca595840836a4edbdd2894113de9f5e3cd0`. wasm32 --cdylib --release / web --opt z, LLVM 19.1.7. Asset SHA-256s, UTC dates, hardware, available memory, runtime versions and network modes are attached to each run or its parent metadata. The VM clock supplies timestamps. No origin or bandwidth shaping is implied.
- Unless identified as diagnostic, each timed comparison used 30 observations per variant after one separate warm-up. Startup alternated cache-empty and cache-populated navigation in each of 30 independent contexts. Warm-up rows carry index −1 or a separate field. Cold here means empty HTTP cache, not a newly booted machine. The idle monitor ran in a separate browser during part of the collection. Shared VM scheduling and background work can affect tails.
- Durations use performance.now or monotonic host clocks. No screenshot time is included. The statistics file gives count, minimum, maximum, mean, median, nearest-rank p90/p95/p99 and sample standard deviation. P99 is exploratory below 100 observations. Frame observations within a trial are correlated. No winsorization or aggregate score. Failed comparisons are recorded separately. A zero below timer resolution does not imply no work.
- The preview uses a 100-row page. Opening starts at file change dispatch, after file selection. It ends after the table is mounted and two animation frames. On 1440 × 1600 the first 40 rows fit. This approximates presentation, not physical display latency. First 200 simultaneously rendered rows are UNSUPPORTED. Blank, metadata-only and refusal rows measure time to feedback. First arbitrary SQL availability is UNSUPPORTED.

## Application size

| File or isolated component | Raw B | Gzip B | Brotli B |
|---|---:|---:|---:|
| dist/icon.svg | 203 | 166 | 138 |
| dist/index.html | 4,856 | 1,848 | 1,656 |
| dist/assets/9493090090162af9bf67.css | 7,489 | 2,181 | 2,043 |
| dist/assets/b0643bb4a9536f31360c.js | 7,748,591 | 2,945,781 | 2,322,970 |
| Served assets total | 7,761,139 | 2,949,976 | 2,326,807 |
| Database WASM | 5,641,645 | 2,064,229 | 1,677,941 |
| UI WASM | 112,728 | 42,971 | 39,943 |
| Bookshop | 16,384 | 440 | 389 |
| JS host, patcher and worker without payloads | 54,243 | 16,082 | 15,511 |

Rows below the served total are explanatory components already present in the script. They must not be added to the total. Payloads are base64 encoded in one external script. Gzip and Brotli use quality 9. The network trials served gzip and included HTTP overhead. The deployment header file is 713 additional bytes. There are no downloadable fonts. Cold and warm network request medians were 4 and 2. HTTP disk cache footprint is NOT MEASURED. Byte counts are not RAM.

## Startup and database phases

| Metric | n | Median | P95 |
|---|---:|---:|---:|
| Cold Ready | 30 | 345.80 | 420.60 |
| Warm Ready | 30 | 126.60 | 178.30 |
| Cold first contentful paint | 30 | 180.00 | 240.00 |
| Warm first contentful paint | 30 | 94.00 | 156.00 |
| Cold transfer (bytes) | 30 | 2,952,023.00 | 2,952,023.00 |
| Repeat transfer (bytes) | 30 | 3,617.00 | 3,617.00 |
| Engine compile¹ | 30 | 28.35 | 65.00 |
| UI instantiate¹ | 30 | 2.80 | 27.90 |
| Worker initialization¹ | 30 | 13.80 | 27.80 |
| Worker engine instantiation¹ | 30 | 0.20 | 0.30 |
| Header read¹ | 30 | 0.50 | 0.80 |
| Header validation¹ | 30 | 0.00 | 0.10 |
| Full file read¹ | 30 | 7.35 | 23.10 |
| Image open¹ | 30 | 4.10 | 8.10 |
| Catalog extraction¹ | 30 | 0.90 | 1.70 |
| Explorer populated | 30 | 44.60 | 109.00 |
| First page engine + conversion¹ | 30 | 0.50 | 2.50 |
| Final page worker transfer¹ | 30 | 0.10 | 1.70 |
| Build grid before attachment¹ | 30 | 0.70 | 1.10 |
| Reopen to painted rows¹ | 30 | 70.45 | 95.20 |
| Replace to painted rows¹ | 30 | 77.40 | 157.20 |

Times are milliseconds unless otherwise labeled. The local server used the reviewed CSP and immutable hashed assets. The application becomes Ready once a worker has initialized and the controls are enabled. First contentful paint is the available visual milestone. A formal browser TTI score is NOT MEASURED.

¹ A separate diagnostic pass wrapped browser APIs and worker boundaries in memory. It did not change the files in dist. First-open instrumentation used a fresh navigation. Worker timing includes messaging. Compilation can benefit from browser code caches. The file-reading stages overlapped no network access. Do not add overlapping medians.

![Opening and replacing](benchmarks/charts/open.svg)

## Synthetic matrix

Seed 140297, upstream SQLite 3.53.1. Integrity and foreign key checks ran before testing. The 5 MiB fixture has a skewed order stream, foreign keys, timestamps, text, numeric values, UUIDs, JSON, Unicode and binary fields. The first table is analytics. The row-count series isolates a narrow integer table. Size fixtures use padding rows and variable binary payloads. Unsupported files pass through the real picker and header guard. No limit changes were made.

| Case | Actual bytes | Rows across tables | Outcome | Median / p95 ms | Peak Δ MiB¹ |
|---|---:|---:|---|---:|---:|
| mib1 | 1,048,576 | 1,249 | rows | 57.25 / 74.50 | 4.27 |
| mib5 | 5,242,880 | 24,050 | rows | 74.65 / 149.70 | 16.30 |
| mib10 | 10,485,760 | 25,327 | This file exceeds the 5 MiB local limit. | 46.00 / 58.60 | 0.00 |
| mib25 | 26,214,400 | 29,159 | This file exceeds the 5 MiB local limit. | 45.80 / 51.40 | 0.05 |
| mib50 | 52,428,800 | 35,544 | This file exceeds the 5 MiB local limit. | 45.85 / 55.70 | 0.05 |
| mib100 | 104,857,600 | 48,313 | This file exceeds the 5 MiB local limit. | 46.20 / 62.70 | 0.13 |
| mib128 | 134,217,728 | 55,463 | This file exceeds the 5 MiB local limit. | 45.75 / 47.20 | 0.12 |
| mib250 | 262,144,000 | 86,617 | This file exceeds the 5 MiB local limit. | 45.85 / 46.60 | 0.04 |
| mib500 | 524,288,000 | 150,457 | This file exceeds the 5 MiB local limit. | 46.10 / 49.00 | 0.01 |
| mib1024 | 1,073,741,824 | 284,263 | This file exceeds the 5 MiB local limit. | 45.85 / 55.40 | 0.21 |
| mib2048 | 2,147,483,648 | 545,748 | This file exceeds the 5 MiB local limit. | 45.95 / 62.30 | 0.15 |
| rows1000 | 20,480 | 1,000 | rows | 61.25 / 73.20 | 1.64 |
| rows10000 | 98,304 | 10,000 | rows | 57.70 / 72.20 | 1.96 |
| rows100000 | 995,328 | 100,000 | rows | 58.40 / 60.10 | 4.95 |
| rows500000 | 5,013,504 | 500,000 | rows | 58.70 / 80.30 | 15.53 |
| rows1000000 | 10,031,104 | 1,000,000 | This file exceeds the 5 MiB local limit. | 46.40 / 56.50 | 0.00 |
| rows5000000 | 53,100,544 | 5,000,000 | This file exceeds the 5 MiB local limit. | 46.20 / 52.00 | 0.39 |
| rows10000000 | 108,306,432 | 10,000,000 | This file exceeds the 5 MiB local limit. | 46.60 / 71.20 | 0.14 |
| wide50 | 20,480 | 100 | rows | 163.65 / 216.50 | 8.18 |
| wide100 | 32,768 | 100 | This object needs a feature unavailable here, or exceeds the preview limits. | 61.75 / 63.00 | 0.19 |
| wide500 | 114,688 | 100 | This snapshot is unsupported or damaged. | 62.10 / 91.10 | 0.90 |
| tables10 | 45,056 | 1 | rows | 69.95 / 97.30 | 0.95 |
| tables100 | 421,888 | 1 | rows | 70.15 / 95.50 | 3.31 |
| tables1000 | 4,182,016 | 1 | This snapshot is unsupported or damaged. | 94.55 / 157.50 | 5.33 |
| export1000 | 32,768 | 1,000 | rows | 54.60 / 60.40 | 1.73 |
| export5000 | 118,784 | 5,000 | rows | 56.45 / 72.50 | 1.57 |
| export10000 | 229,376 | 10,000 | rows | 56.90 / 97.20 | 2.14 |
| export100000 | 2,285,568 | 100,000 | rows | 71.60 / 92.70 | 8.05 |
| long | 507,904 | 1 | This object needs a feature unavailable here, or exceeds the preview limits. | 62.50 / 79.10 | 4.15 |
| blob | 507,904 | 1 | rows | 59.70 / 81.30 | 4.35 |
| empty | 4,096 | 0 | No supported tables in this database | 57.25 / 67.70 | 0.95 |
| emptytable | 8,192 | 0 | This table has no rows | 58.60 / 60.00 | 1.04 |
| generated | 8,192 | 0 | Preview supports simple tables only. | 58.80 / 60.10 | 0.67 |

¹ Each peak delta uses an extra instrumented opening relative to the same browser just before dispatch. It is a sampled PSS delta, not allocation accounting. A short peak can be missed. The oversize diagnostic observed only a 100-byte header read in the worker. [Per-table counts, file digests and raw observations](benchmarks/results/matrix.json).

## UI and responsiveness

| Metric | n | Median | P95 |
|---|---:|---:|---:|
| data / clear | 30 | 47.95 | 80.70 |
| data / lookup | 30 | 45.80 | 60.90 |
| data / scan | 30 | 47.80 | 64.50 |
| data / sort | 30 | 47.90 | 82.10 |
| demo / column | 30 | 28.85 | 29.70 |
| demo / data | 30 | 47.75 | 48.20 |
| demo / inspect | 30 | 31.10 | 31.70 |
| demo / join | 30 | 47.90 | 48.60 |
| demo / palette | 30 | 30.95 | 31.40 |
| demo / related | 30 | 47.55 | 48.20 |
| demo / search | 30 | 30.90 | 31.60 |
| demo / selectOrders | 30 | 47.60 | 48.20 |
| demo / sql | 30 | 30.10 | 30.70 |
| demo / switch | 30 | 47.80 | 48.20 |
| demo / theme | 30 | 30.10 | 30.80 |
| Input during busy worker | 30 | 23.15 | 26.40 |
| Cancel dispatched sort | 30 | 8.75 | 14.40 |
| Cancel busy worker | 30 | 2,009.40 | 2,031.90 |
| Recovery after busy worker | 30 | 71.95 | 99.50 |
| Frame interval | 17782 | 16.70 | 16.80 |
| Run FPS | 30 | 59.25 | 59.90 |
| Estimated missed slots % | 30 | 1.25 | 3.83 |
| Layout per trial | 30 | 0.00 | 0.00 |
| Style recalculation per trial | 30 | 0.00 | 0.00 |
| Long tasks per trial | 30 | 1.00 | 4.00 |
| Blocking time per trial | 30 | 5.50 | 38.00 |

The standard scrolling task moved both axes on 100 × 50 data cells for 10 seconds per run. There were 5100 mounted cells including row numbers and 5409 DOM elements. Frame cadence was 16.70 ms. Frame p99 was 16.80 ms. The single 30-second rapid-scroll trace recorded 58.7 FPS. Estimated missed slots round each frame interval to multiples of the measured idle cadence. This is requestAnimationFrame timing, not compositor telemetry. Blocking time sums task duration above 50 ms.

In the [pilot](benchmarks/results/cancel-initial.json), three fast sorts completed before a delayed stop. The measured sort test requested cancellation in the same task as dispatch.

Input timing uses a synthetic table-name input event followed by two animation frames while the worker is still busy. The worst-case test injects a five-second CPU loop into an isolated worker with Playwright. Stop timing includes dispatch and receipt of the worker-close event. This stress result can include debugging-protocol delay. Do not extrapolate the quick sort results to an uninterruptible job. [Cancellation trials](benchmarks/results/cancel.json).

## Memory and CPU diagnostics

| Stage | Tree peak PSS MiB | Δ vs blank MiB | Mean CPU % | Peak CPU % | CPU ms/op |
|---|---:|---:|---:|---:|---:|
| startup | 331.4 | 55.7 | 71.7 | 93.9 | 530.00 |
| idle | 331.6 | 56.0 | 0.6 | 21.7 | 130.00 |
| open1 | 342.3 | 66.7 | 50.1 | 57.5 | 150.00 |
| open5 | 362.0 | 86.4 | 41.1 | 50.0 | 90.00 |
| browse | 430.4 | 154.8 | 39.7 | 66.8 | 43.67 |
| indexed_and_clear | 437.5 | 161.9 | 33.8 | 52.3 | 70.33 |
| scan_and_clear | 438.3 | 162.7 | 34.4 | 54.7 | 73.67 |
| sort | 447.7 | 172.1 | 46.6 | 79.8 | 49.00 |
| scroll | 453.4 | 177.8 | 24.7 | 79.0 | 4960.00 |
| closed | 360.0 | 84.3 | 2.9 | 22.1 | 60.00 |
| join | 360.6 | 85.0 | 12.5 | 20.5 | 13.00 |
| export | 383.0 | 107.4 | 16.0 | 65.3 | 91.33 |
| background_attempt | 393.8 | 118.1 | 0.7 | 21.8 | 140.00 |

The browser-tree baseline was 275.6 MiB PSS. A separate instrumented opening shows 17.28× amplification relative to a blank browser. Worker linear memory at first page was 12.31 MiB. RSS sums can count shared pages twice, so comparisons use Linux proportional set size. USS, unadjusted RSS sums, heap and DOM counters remain in the records. Isolated worker RSS, DOM bytes, internal engine copies and precise allocation peaks are NOT MEASURED.

A [partial profile](benchmarks/results/resources-tab-error.json) ended before the background probe because Playwright required an explicit context. The rerun used an explicit browser context. The CPU monitor samples live Chromium descendants at about 75 ms plus process-read overhead, normalized to two cores. Each line represents one profiling session, typically batching 30 operations. CPU seconds derive from cumulative user and system counters. Short intervals and subprocess exits can distort estimates. Dashes indicate unavailable intervals. Background tab visibility was reported as hidden = False. No confirmed background-idle claim is made unless hidden. [Lifecycle runs](benchmarks/results/resources.json) · [20 closes and replacements](benchmarks/results/cycles.json).

## Export

| Count | Format | Download median / p95 ms | Worker median ms | Rows/s | MiB/s | Denial median ms |
|---:|---|---:|---:|---:|---:|---:|
| 1000 | csv | 44.76 / 66.13 | 1.800 | 22344.167 | 0.789 | NOT MEASURED |
| 1000 | json | 48.96 / 59.86 | 1.800 | 20426.899 | 1.396 | NOT MEASURED |
| 5000 | csv | 41.13 / 51.28 | 7.800 | 121575.476 | 4.395 | NOT MEASURED |
| 5000 | json | 42.31 / 52.75 | 8.100 | 118177.360 | 8.175 | NOT MEASURED |
| 10000 | csv | — | 7.550 | NOT MEASURED | NOT MEASURED | 35.837 |
| 10000 | json | — | 7.450 | NOT MEASURED | NOT MEASURED | 36.456 |
| 100000 | csv | — | 7.450 | NOT MEASURED | NOT MEASURED | 36.346 |
| 100000 | json | — | 7.750 | NOT MEASURED | NOT MEASURED | 35.145 |

Initial burst tests timed out after ten consecutive downloads per supported size. See [export pilot](benchmarks/results/export-initial.json) and [profiling pilot](benchmarks/results/resources-initial.json). The measured runs used explicit clicks with a 180 ms pause outside each timed download. The raw worker duration field includes time between messages in some trials and is excluded from analysis.

Alternating CSV and typed JSON runs used integer, NULL, multilingual, multiline and formula-like data. The controller validated downloaded values and exact integer tokens. Total time includes browser download completion and controller overhead. Worker time includes requery, encoding and the bounded transfer buffer. Rejections are not throughput measurements. REAL and BLOB exports are unsupported, as are exports above 5,000 rows or 1 MiB.

## Browser coverage

| Browser | Successful measured opens | 5 MiB median / p95 ms | Failures |
|---|---:|---:|---:|
| Chrome 159.0.8154.112 | 30 | 73.60 / 98.20 | 0 |
| Edge 159.0.4402.72 | 30 | 76.75 / 153.10 | 0 |
| Firefox 153.0 | 26 | 90.00 / 126.00 | 4 |
| WebKit  | 0 | NOT MEASURED | 1 |

These Linux headless runs used fresh contexts, disconnected after Ready, checked the sample join, then opened the local 5 MiB file. Their loopback server did not apply compression. Statistics cover successful attempts only. WebKit could not start because of missing system libraries. Raw errors are in [browser results](benchmarks/results/browsers.json). Playwright WebKit is not Safari. Safari, iOS Safari, Chrome Android, physical touch devices and deployed Cloudflare are NOT MEASURED.

## Incomplete coverage

Database-wide search, column-name search, arbitrary editor input, multiple simultaneous filters, range selection, resizing data columns, million-row scrolling and the largest requested exports remain UNSUPPORTED. Physical display latency, paint/compositing breakdown, low-memory fault injection, precise retained buffers, sidebar and window resize timing, copy latency, rapid typing correctness, export cancellation and complete privacy auditing are NOT MEASURED. The 30-minute idle observation is on the pre-change build. Review raw failures and host limitations before any release decision.
