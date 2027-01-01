# Local processing checks

> The [workspace results](benchmarks/workspace-results/) and [privacy checks](benchmarks/workspace-results/privacy.json) predate the current 100 MiB snapshot limit and local persistence. Figures below are historical and were **not rerun**; do not read them as current privacy test results.

> This report covers the earlier preview. See the [earlier optimization trials](benchmarks/round2/), [optimized engine](benchmarks/round2/ENGINE.md), [privacy checks](benchmarks/round2/packed/privacy.json) and [tradeoffs](PERFORMANCE.md).

Two clean Chromium contexts opened a loopback build with the repository CSP. One stayed online. The other disconnected after Ready. This is a functional test of each path, not a frequency estimate.

| Session | Startup requests | Later HTTP | Request body bytes | Third-party | Canary seen outside data | Workers after close |
|---|---:|---:|---:|---:|---|---:|
| Online | 4 | 0 | 0 | 0 | False | 0 |
| Offline after Ready | 4 | 0 | 0 | 0 | False | 0 |

Each session generated a unique synthetic filename, table and cell value. The canary was also used as the search and filter text. Free-form SQL is unavailable, so markers in arbitrary query drafts were NOT MEASURED. The runner listened for context requests, console messages, page errors and navigation. Blob worker creation is local and excluded from HTTP counts.

Both sessions opened a file, browsed, searched table names, filtered and sorted, validated a typed JSON download, closed, ran the built-in Bookshop join, replaced the file and handled a bad header. The startup requests were GETs for the document, stylesheet, script and icon. No application analytics or database uploads were observed. No marker appeared in the captured URLs, headers, request bodies or console. The content was absent from the DOM after close.

At boot, after opening, after close and after the error, the runner checked cookies, local and session storage keys, IndexedDB databases, Cache API names, OPFS root entries and service worker registrations. Each inventory was empty in that historical run. An empty Cache API does not imply an empty HTTP cache. Both source hashes matched after use. Independent input trials preserved **33/33** file hashes.

## Current policy (not a rerun of the figures above)

The app now persists locally for user convenience with zero cloud upload (`connect-src 'none'`, no backend or analytics): `localStorage` `bloodlite.theme` (theme preference `auto`/`dark`/`light`), `bloodlite.workspace` (current table, tab, per-table filter/sort/page/layout, SQL drafts/history/cursor draft, sidebar collapsed), and IndexedDB `bloodlite-local` store `kv` key `snapshot` (current database snapshot as File/Blob, or `{demo:true}` for the bundled demo, regenerated from embedded bytes). Refreshing or reopening restores the database and workspace. **Close database** clears `bloodlite.workspace` and the snapshot record and terminates workers; only `bloodlite.theme` remains. The session database switcher (up to 8) is memory-only and cleared on Close; only the current database is persisted. Current browser tests verify that workspace and snapshot are cleared on Close and that only the theme key remains. No cookies, `sessionStorage`, Cache API, OPFS, saved file handles or service worker are used. Tradeoff: snapshots and workspace remain in this browser profile until Close or clearing site data. This section documents current expectations; the numbers and inventories above are historical and were not rerun.

## Limits

The historical run had no Cloudflare production URL to verify. No conclusion is drawn about injected scripts, hosting logs, extensions, device backups, back-forward cache or crash dumps. This is browser-event evidence, not packet capture or proof of secure erasure. Offline use starts after Ready. A fresh offline visit is NOT MEASURED. Tests used synthetic files only, never third-party viewers with a private database. The current public deployment at https://bloodlite.morrowoodstudio.dev uses strict CSP and `Cache-Control: public, no-transform`; the figures above were not collected there and the privacy suite was not rerun after local persistence was added.

[Raw checks](benchmarks/results/privacy.json) · [Runner](benchmarks/privacy.py)
