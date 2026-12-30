# Optimization trials

![Startup comparison](ready.svg)

The same Linux VM ran the builds in separate blocks. Values are milliseconds except transfer in bytes. Positive changes mean a lower median in the final build compared with the original. Each series has 30 observations after one warm-up. Browser timing includes the complete worker readiness check. See [statistics](statistics.csv) and the raw runs below.

[before (b446051)](before) · [after (35b8755)](after) · [packed (ad03e25)](packed)

| Metric | b446051 median | 35b8755 median | ad03e25 median | Change | Original p95 | Final p95 |
|---|---:|---:|---:|---:|---:|---:|
| Local cold ready | 464.90 | 404.55 | 404.35 | +13.0% | 554.90 | 498.40 |
| Local cold fcp | 234.00 | 210.00 | 220.00 | +6.0% | 296.00 | 296.00 |
| Local cold transfer | 2,952,023.00 | 2,765,695.00 | 2,061,292.00 | +30.2% | 2,952,023.00 | 2,061,292.00 |
| Local warm ready | 176.00 | 148.10 | 179.95 | -2.2% | 251.10 | 237.50 |
| Local warm fcp | 112.00 | 108.00 | 100.00 | +10.7% | 184.00 | 152.00 |
| Local warm transfer | 3,617.00 | 3,618.00 | 3,616.00 | +0.0% | 3,617.00 | 3,616.00 |
| Emulated cold ready | 920.45 | 837.75 | 699.50 | +24.0% | 1,023.10 | 767.80 |
| Emulated cold fcp | 256.00 | 244.00 | 254.00 | +0.8% | 308.00 | 284.00 |
| Emulated cold transfer | 2,952,023.00 | 2,765,695.00 | 2,061,292.00 | +30.2% | 2,952,023.00 | 2,061,292.00 |
| Emulated warm ready | 146.35 | 143.25 | 159.55 | -9.0% | 189.80 | 251.70 |
| Emulated warm fcp | 116.00 | 110.00 | 96.00 | +17.2% | 140.00 | 136.00 |
| Emulated warm transfer | 3,617.00 | 3,618.00 | 3,616.00 | +0.0% | 3,617.00 | 3,616.00 |
| open dom | 42.15 | 27.90 | 29.20 | +30.7% | 62.10 | 54.00 |
| open paint | 72.85 | 58.60 | 58.65 | +19.5% | 87.10 | 77.60 |
| replacement dom | 55.55 | 53.05 | 46.10 | +17.0% | 94.00 | 60.80 |
| replacement paint | 88.85 | 81.05 | 77.00 | +13.3% | 123.40 | 94.00 |
| reopen dom | 40.60 | 36.25 | 38.70 | +4.7% | 57.50 | 53.20 |
| reopen paint | 72.95 | 69.00 | 71.10 | +2.5% | 85.80 | 85.60 |
| small dom | 32.55 | 25.45 | 27.55 | +15.4% | 122.30 | 38.30 |
| small paint | 64.55 | 56.60 | 59.95 | +7.1% | 156.00 | 71.80 |
| scan dom | 6.00 | 6.40 | 5.60 | +6.7% | 11.00 | 9.60 |
| scan paint | 27.30 | 30.00 | 24.30 | +11.0% | 36.00 | 37.50 |
| clear dom | 21.15 | 17.35 | 16.80 | +20.6% | 40.70 | 25.00 |
| clear paint | 33.55 | 32.20 | 31.30 | +6.7% | 56.80 | 39.70 |

Local uses gzip loopback. Emulated adds Chromium CDP latency of 40 ms and a throughput limit of 50 Mbps in each direction. Neither includes a Cloudflare deployment. Cold and warm refer to HTTP cache state in paired navigations. OS caches are shared. FCP is first contentful paint. P99 in the CSV is exploratory.

Open, replace and reopen use the 5 MiB snapshot. Small uses 1 MiB after close. These diagnostic trials include controller probes. DOM records detection of mounted results, paint includes two animation frames. Scan applies the same unindexed no-match predicate to 10,000 orders after the warm-up. Clear restores the original 100 rows, checked against the initial page each time. No user file is used. Repeated access deliberately measures cache hits. It does not represent new searches.

Use the [reproduction instructions](../README.md). The changes were tested together. Individual contributions and physical display latency are unknown.
