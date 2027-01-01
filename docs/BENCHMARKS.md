# Benchmarks

Measured on the launch build (1 January 2027) on macOS arm64 / Chromium 160 (`bloodshot`-style production probe and local benchmark runs). These are spot measurements, not a cross-device certification.

## Production spot sample

Five fresh Chromium contexts against https://bloodlite.morrowoodstudio.dev — full network + WASM compile each time:

| Workload | Median | Notes |
|---|---:|---|
| Fresh app ready | ~933 ms | launch probe median 892.8 ms / p95 974.6 ms across 10 contexts |
| Bundled 1,000,000-row demo open | ~158 ms | Open to first painted rows |
| `SELECT COUNT(*) FROM records` | ~25.7 ms | 1,000,000 rows |
| Indexed lookup (`WHERE id = 500000`) | ~25.4 ms | 1,000,000-row records table |
| App transfer | ~2.48 MB gzipped | 6.09 MB raw served; engine + UI + bundled demo |

## Local measurements

- Startup ready: **161.55 ms median / 362.50 ms p95**
- Open synthetic 5 MiB snapshot to 100 painted rows: **88.4 ms median / 146.7 ms p95**
- Bound filter lookup: **45.35 ms median / 54.8 ms p95**
- Close database: **30.5 ms median / 32.6 ms p95**
- Large-file spot checks: a 20 MB synthetic snapshot opened to first page in **17 ms**; a 103.56 MB valid SQLite snapshot opened to first page in **18 ms** (100 MiB cap, 384 MiB WASM ceiling).

## Memory proxy

`performance.memory.usedJSHeapSize` (JS heap only, not total process memory):

- Boot / start screen: **~33 MB**
- Bundled 1M-row demo open: **~42 MB**
- `COUNT(*)` over 1,000,000 rows: **~42 MB**

## Notes

- Numbers depend on host, browser, network and cache state; treat them as order-of-magnitude proof of the local-first architecture, not universal guarantees.
- The app transfers one fingerprinted JS bundle plus CSS, HTML, icon and headers; after it reaches Ready, no network requests are made during use (`connect-src 'none'`).
- Older benchmark suites and raw trial archives were removed from the repository during cleanup; this page keeps the launch-relevant summary.
