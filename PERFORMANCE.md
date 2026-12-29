# What changed and what still costs time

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
