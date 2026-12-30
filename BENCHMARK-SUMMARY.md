# Bloodlite preview · measured highlights

> The [workspace results](benchmarks/workspace-results/) and [privacy checks](benchmarks/workspace-results/privacy.json) cover the new 16 MiB SQL preview. Figures below are historical.

> This report covers the earlier preview. See the [earlier optimization trials](benchmarks/round2/), [optimized engine](benchmarks/round2/ENGINE.md), [privacy checks](benchmarks/round2/packed/privacy.json) and [tradeoffs](PERFORMANCE.md).

- On a Linux VM in local Chromium, median warm startup improved from 506.4 to **126.6 ms** after changing the embedded-byte decoder.
- A 5 MiB synthetic snapshot reached visible rows in **74.6 ms median** and 149.7 ms p95 across 30 trials.
- The complete local gzip first visit transferred **2.82 MiB**, including the engine and sample.
- No post-ready HTTP requests or database uploads were observed in the two tested local workflows.

These are local preview results. The file limit is 5 MiB. Heavy-worker cancellation, memory retention and deployed performance require further work. No overall speed ranking is warranted.

[Methodology](BENCHMARKS.md) · [Engine and application comparisons](COMPARISON.md) · [Privacy scope](PRIVACY-REPORT.md)
