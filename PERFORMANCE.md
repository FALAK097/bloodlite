# What changed and what still costs time

> The [workspace results](benchmarks/workspace-results/) and [privacy checks](benchmarks/workspace-results/privacy.json) cover the new 16 MiB SQL preview. Figures below are historical.

## Cloudflare candidate

[Three-build browser measurements](benchmarks/round2/) · [Optimized SQL measurements](benchmarks/round2/ENGINE.md) · [Online and offline checks](benchmarks/round2/packed/privacy.json)

The new baseline is b446051, which contains the native base64 improvement described below. Browser timings changed between sessions on this VM. All reductions here use the new baseline. The simulated connection adds 40 ms latency at 50 Mbps on Chromium loopback.

| Median | Original | Optimized engine and worker | Packed deployment |
|---|---:|---:|---:|
| Local cold Ready | 465 ms | 405 ms | 404 ms |
| Local warm Ready | 176 ms | 148 ms | 180 ms |
| Emulated cold Ready | 920 ms | 838 ms | 700 ms |
| Emulated warm Ready | 146 ms | 143 ms | 160 ms |
| Local gzip first transfer | 2,952,023 B | 2,765,695 B | 2,061,292 B |

**35b8755** applies Binaryen 123 at build time and shrinks the raw Blood engine from 5,641,643 to 5,041,949 bytes. The host starts the independent WASM tasks together and hands the untouched worker to the first database. Opening a second file still discards the worker. The bridge now reuses its DataView until memory growth. The older browser fallback fills a typed array directly. No fallback speedup was measured.

The 5 MiB selection-to-paint median improved from 72.85 to 58.65 ms, with p95 dropping from 87.10 to 77.60 ms. Replacement improved from 88.85 to 77.00 ms. Both use the double animation frame approximation. [Functional smoke checks](benchmarks/round2/packed/browsers.json) passed in Chrome, Edge and Firefox with the network disconnected after startup. These were one warm-up and one trial per browser, insufficient for timing claims. WebKit could not launch due to missing libraries. The packed build's Chromium cancellation test recorded 2,008.6 ms under injected worker load.

The worker retains up to four bounded pages for the current snapshot. The key covers the table, filter, sort and offset. Exports bypass this cache. The first candidate took 30.0 ms to repaint a repeated empty search versus 27.3 ms originally. Clearing improved from 33.55 to 32.2 ms. Repeated search fell to 24.3 ms on the final build. Changes of a few milliseconds in a frame-based test do not establish a consistent cache win. Cache identity, recency, eviction and export bypass have separate tests.

**ad03e25** packages the capped WASM with gzip before embedding. Base64 inflates the script and disrupts repeated byte sequences. Compressing the binary first reduced the JavaScript asset from 7,748,591 to 2,838,684 bytes. The browser unpacks it locally using DecompressionStream. No script origin, network permission or SQL capability changed. Final and intermediate engine bytes match after unpacking. Under simulated network conditions, cold readiness improved by 24.0% against the original. Warm readiness regressed by 9.0%. I chose the packed variant for smaller first visits. The intermediate build had the best warm medians.

The 44-query WASM suite checked all 3,960 measured results across three adapters against SQLite. The optimized engine still took about 1.17 seconds on the 10,000-value IN query, compared with 0.92 seconds in the historical session. The two sessions differed in VM performance. No general SQL speedup is established. Worker saturation still misses the cancellation target. The 5 MiB cap remains. Cloudflare and physical devices remain unmeasured.

## Earlier baseline

![Startup before and after](benchmarks/charts/startup.svg)

## Embedded engine decoding

The pre-change build spent a median 446.7 ms between the cached script response ending and the controls becoming usable. The original decoder allocated a binary string and called JavaScript for every byte. An isolated alternating test decoded the same payload with both APIs and compared every byte outside the timed section. The old path took 377.3 ms at median and the native typed-array decoder took 4.2 ms.

The sole production change in `6f842c2` selects Uint8Array.fromBase64 when available. Browsers without it keep the prior implementation. The engine, file limits, policy, DOM, worker protocol and CSP are unchanged. Both startup runs used the same cache policy and harness on the same host. The original commit was `486bb57`. They ran in separate blocks, so VM scheduling or cache drift may contribute.

| Metric | n | Median | P95 |
|---|---:|---:|---:|
| Original empty cache | 30 | 830.85 | 940.80 |
| Optimized empty cache | 30 | 345.80 | 420.60 |
| Original populated cache | 30 | 506.40 | 654.40 |
| Optimized populated cache | 30 | 126.60 | 178.30 |
| Original warm FCP | 30 | 46.00 | 52.00 |
| Optimized warm FCP | 30 | 94.00 | 156.00 |
| Original full-engine decode | 30 | 377.30 | 470.10 |
| Native full-engine decode | 30 | 4.20 | 18.50 |

Times are milliseconds. Empty-cache median readiness improved by **58.4%** (2.40×) and populated-cache median readiness improved by **75.0%** (4.00×). The warm median first contentful paint moved from 46.0 to 94.0 ms, a regression in this run. The median cold response grew by 71 bytes. The independent privacy checks, offline demo, exact integers, write refusals and differential fixtures were retained.

## Memory retention

![Process memory after closing](benchmarks/charts/memory.svg)

The 20-session test measured Chromium process-tree proportional set size (PSS). From first to last close, sampled PSS changed by **+35.9 MiB**. The driver deliberately kept a synthetic File for repeated selection. After 20 additional replacements, release of that harness reference and forced garbage collection, PSS was 349.9 MiB. The ready state was 327.7 MiB. A forced collection is diagnostic only. Changes in PSS can reflect allocator caching, code pages and shared processes.

Stress included 1,000 object switches, 500 inspector cycles, 100 filter and clear cycles and 1,000 fixed joins. Settled workers numbered 0. The detached DOM inventory after forced collection reported a node group count of 1. The 30-minute idle trial on the **original** build held Bookshop open. It used 1.99 browser CPU seconds across 1800.0 s of wall time. This observation overlapped other tests in separate processes. There is insufficient evidence for a leak-free claim.

## Remaining work

1. The 10,000-value IN case took 923.1 ms in Blood WASM versus 29.6 ms upstream. Median preparation was 1.9 ms and retrieval was 921.1 ms. Investigate set membership and prepare costs upstream. The product does not expose this SQL path.
2. For a 5 MiB file the worker reads 100 header bytes followed by the full image and copies it into linear memory. Additional internal allocations, OS page cache and total copy count are NOT MEASURED. Evaluate bounded range reads before raising file limits.
3. The wide grid mounts all 100 rows of the current page. Test horizontal virtualization with keyboard focus and screen-reader behavior before recycling cells. The 100- and 500-column samples were refused.
4. Stop latency under a busy worker, retained DOM and memory after repeated replacement require independent investigation. Keep the worker watchdog and conservative limits in place.
