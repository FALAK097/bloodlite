# Bloodlite

**A local, privacy-first SQLite viewer built with [Blood](https://blood-lang.org/), `bsqlite` and WebAssembly.**

[Live](https://bloodlite.morrowoodstudio.dev) · [Source](https://github.com/FALAK097/bloodlite) · [Launch film](launch-video/README.md) · [License](LICENSE)

![Bloodlite dark data grid](docs/screenshot.png)

## What it is

- Read-only SQLite viewer that runs entirely in your browser tab.
- Database bytes are processed on your device in a Web Worker; nothing is uploaded.
- No account, backend, analytics, telemetry, remote fonts or CDN.
- Strict CSP with `connect-src 'none'`.

> Preview: read-only viewer using trusted synthetic snapshots. Not independently security audited.

## Try it

- Open [bloodlite.morrowoodstudio.dev](https://bloodlite.morrowoodstudio.dev).
- Choose **Explore Bookshop sample** — no file needed; includes a **1,000,000-row** `records` table.
- Or drop a local `.db` / `.sqlite` / `.sqlite3` snapshot up to **100 MiB**.
- Filter `orders.id = 1042`, inspect customer `17`, follow **View related record**, and run the fixed join in **SQL**.
- After Ready, disconnect the network and keep browsing, querying and exporting.
- Refresh or reopen the tab to restore your database, workspace and theme locally; **Close database** clears workspace and snapshot (theme remains).

## Features

- **Browse:** sticky-header grid, sorting, type-aware filters, exact **Count rows**, 100-row pages, column reorder/resize/pin/hide, selection and safe TSV copy.
- **Investigate:** record inspector with typed fields, JSON/hex/binary preview and byte download, foreign-key **View related record**, schema map, other objects, search-all and database info.
- **SQL workspace:** read-only `SELECT` grammar with joins, one non-recursive CTE, `IN` subqueries, grouping, aggregates, window and JSON functions; drafts, history, syntax highlighting and line/column status.
- **Export:** typed JSON, spreadsheet-protected CSV, JSON Lines and Markdown up to 5,000 rows / 1 MiB; selected-row exports.
- **Workspace:** command palette (`Ctrl/⌘ K`), collapsible sidebar, session database switcher (up to 8 files), responsive mobile layout.
- **Themes:** dark default (`#191919` / `#202020`), light (`#FFFFFF` / `#FBFAF8`) and auto, persisted locally.
- **Local persistence:** theme in `localStorage`, workspace state in `localStorage`, current snapshot in IndexedDB — all on-device, cleared by **Close database** except theme.

## Performance

- Bundled 1M-row demo opens in **~160 ms**; `COUNT(*)` over 1,000,000 rows in **~26 ms**; indexed lookup **~25 ms** (production spot sample, n=5, 1 Jan 2027).
- Whole app transfer: **~2.5 MB gzipped** (2.48 MB gzipped / 6.09 MB raw including engine, UI and demo).
- JS heap: **~33 MB** boot / **~42 MB** with the 1M-row demo.
- Details and local numbers: [docs/BENCHMARKS.md](docs/BENCHMARKS.md).

## Limits

- **Read-only:** no cell/schema editing or writes; the original file is opened as a memory copy.
- **Restricted SELECT grammar**, not arbitrary SQLite SQL.
- **100 MiB snapshot cap** under a 384 MiB WASM ceiling; 100-row pages.
- **Exports:** 5,000 rows / 1 MiB per export.
- **Cancellation:** busy-worker cancel still relies on worker termination (~2 s under load) rather than cooperative <250 ms interruption.
- **Tested on Chromium only**; not independently security audited.

## Stack

- **Engine + SQL validation:** [viewer.blood](viewer.blood) → `engine.wasm` (Blood → WebAssembly, import-free).
- **Chrome:** [chrome.blood](chrome.blood) / Blood Web header island.
- **Host adapter:** [bridge.js](bridge.js), [worker.js](worker.js), [host.js](host.js), [workspace.js](workspace.js) for browser APIs, workers, DOM, dialogs and local persistence.
- **Static bundle:** `dist/` deployed to Cloudflare Pages with strict security headers in `_headers`.

## Docs

- [Features](docs/FEATURES.md)
- [Architecture](docs/ARCHITECTURE.md)
- [Blood ownership](docs/BLOOD-OWNERSHIP.md)
- [Benchmarks](docs/BENCHMARKS.md)
- [FAQ](docs/FAQ.md)
- [Deployment](docs/DEPLOYMENT.md)
- [Roadmap](docs/ROADMAP.md)
- [Specification](docs/SPEC.md)
- [Security](SECURITY.md)
- [Launch film](launch-video/README.md)

## Development

```sh
bash bootstrap.sh        # build pinned Blood engine, UI island and static dist/
python3 serve.py         # local static server at http://127.0.0.1:8000/
```

Checks run by CI (`.github/workflows/ci.yml`):

```sh
python3 fixture.py
cat bridge.js smoke.cjs | node
python3 differential.py
node cache-test.cjs
cat bridge.js select-test.cjs | node
CHROMIUM=/path/to/chromium python3 test.py
CHROMIUM=/path/to/chromium python3 workspace_test.py
```

## Credits

Original stacked-pages Bloodlite mark in Blood red `#dc1f3a`; inline Hugeicons under MIT; made by [MorrowoodStudio](https://morrowoodstudio.dev). See [notices](notices/THIRD-PARTY-NOTICES.md).
