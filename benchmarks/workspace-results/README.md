# Workspace preview

Production build af66a331 · Chromium 156.0.8078.79 built on Debian GNU/Linux 13 (trixie) · Linux VM. See [reproduction](../README.md), [statistics](statistics.csv) and the individual runs below.

![Opening trials](open.svg)

Milliseconds except transfer in bytes. One separate warm-up per case. Statistics include every measured observation. P99 is exploratory.

| Case | n | Median | P95 |
|---|---:|---:|---:|
| cold ready | 30 | 380.30 | 465.00 |
| cold fcp | 30 | 214.00 | 280.00 |
| cold transfer | 30 | 2,075,056.00 | 2,075,056.00 |
| warm ready | 30 | 168.40 | 238.50 |
| warm fcp | 30 | 112.00 | 168.00 |
| warm transfer | 30 | 3,860.00 | 3,860.00 |
| Open mib5 | 30 | 87.00 | 118.40 |
| Open mib10 | 30 | 100.55 | 185.10 |
| Open mib16 | 30 | 106.25 | 155.70 |
| Reject mib17 | 30 | 60.25 | 74.30 |
| Open wide100 | 30 | 176.10 | 219.30 |
| Open rows1000000 | 30 | 89.15 | 138.20 |
| SQL primary key | 30 | 39.50 | 41.60 |

[Startup](startup.json) uses gzip loopback in paired empty and populated HTTP cache contexts. This is not a Cloudflare result. [Opening trials](matrix.json) run offline after startup, closing the previous worker between opens. File dispatch to mounted rows plus two animation frames approximates paint. The 17 MiB case times rejection only. All source hashes matched after testing.

[SQL trials](lookup.json) use a previously opened one-million-row table. A seeded sample supplies distinct integer primary keys. Timing runs from Run to the rendered result plus two animation frames, excluding typing. Upstream SQLite checked both cells of each result.

[Privacy checks](privacy.json) used synthetic canaries online and offline, including editor input. No post-ready HTTP events or uploaded request bodies were observed. The tests do not certify arbitrary input safety or a live deployment.
