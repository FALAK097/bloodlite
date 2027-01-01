# Bloodlite

**A local, privacy-first SQLite viewer built with [Blood](https://blood-lang.org/), `bsqlite` and WebAssembly.**

**Live:** https://bloodlite.morrowoodstudio.dev · **Source:** https://github.com/FALAK097/bloodlite

**License:** [MIT](LICENSE) · **Engine:** [Blood](https://blood-lang.org/) → WebAssembly · **Privacy:** [local only](#privacy) · **Tests:** GitHub Actions `Verify`

> Experimental preview · read-only · use trusted synthetic snapshots only. The pre-alpha engine and browser bridge have not passed the full [release contract](SPEC.md). The original database is opened as a memory copy and is never modified.

| Start · light | Data grid · dark |
|---|---|
| ![Start screen · Blood dark](docs/screenshots/02-start-dark.png) | ![Data grid dark](docs/screenshots/12-data-dark.png) |
| **SQL workspace** | **Inspector · related record** |
| ![SQL workspace](docs/screenshots/08-sql-join.png) | ![Inspector](docs/screenshots/06-inspector.png) |

Screenshot gallery: [docs/screenshots](docs/screenshots/README.md) · [FEATURES.md](FEATURES.md) · [ROADMAP.md](ROADMAP.md) · [WORKSPACE.md](WORKSPACE.md) · [FAQ](docs/FAQ.md)

## Theme

Bloodlite uses a Blood-inspired dark ink + crimson/red theme matching https://blood-lang.org/: a near-black `#090909` ground, Blood red `#dc1f3a` and `#ff4258` accents, monospace typography, sharp borders and the original stacked-pages mark recolored Blood red in `icon.svg`. An optional light theme is available and there are no green/teal accents. Tokens and styles live in `style.css`; the header theme control is the Blood Web chrome island.

## Try it

1. Open https://bloodlite.morrowoodstudio.dev/ and choose **Explore Bookshop sample**.
2. Open **orders**. Choose **Filter**, keep **id** and **equals**, enter **1042**, then **Apply filter**.
3. Double-click customer **17** (or focus it and press Enter) and choose **View related record** to find **Mira Shah**. Escape twice returns focus to the same cell.
4. Open **SQL**, click **Run SELECT**, and confirm the fixed join shows **Mira Shah · 2 · 3749** and **Alex Chen · 1 · 750**. Choose **Export** for typed JSON or protected CSV.

After the buttons become available you can disconnect the network and repeat the entire workflow with the sample or another local file. A fresh visit needs access to the static files. The sample is generated outside the product from [SPEC.md](SPEC.md) §8.1 and opened by `bsqlite` in a local Web Worker.

## Privacy

- **No uploads or backend.** The database runs entirely in a browser Web Worker as an import-free Blood WebAssembly module. There is no application server, API, account, analytics, telemetry, remote font or CDN.
- **Strict CSP.** `_headers` ships `default-src 'none'`, `connect-src 'none'`, `script-src 'self' 'wasm-unsafe-eval'`, `worker-src blob:` and `frame-ancestors 'none'`.
- **No hidden persistence.** No cookies, `localStorage`, `sessionStorage`, IndexedDB, Cache API, OPFS, saved file handles or service worker. Closing the database clears the session and terminates workers; history and drafts stay in memory. The Privacy button/sheet was removed from the UI; the privacy guarantees and tests remain in [SECURITY.md](SECURITY.md), [PRIVACY-REPORT.md](PRIVACY-REPORT.md) and [docs/FAQ.md](docs/FAQ.md).
- **Read-only original.** The file is read in 1 MiB slices into a memory snapshot with reader-only engine flags. The original file is never written.
- **Explicit output.** Typed JSON tags integers (decimal string), REALs (SQLite-formatted string), text, BLOBs (base64) and NULL explicitly. CSV prefixes formula-like text with `'` and renders BLOBs as `base64:`. Spreadsheet interpretation varies.

See [SECURITY.md](SECURITY.md), [PRIVACY-REPORT.md](PRIVACY-REPORT.md), [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) and the [latest privacy checks](benchmarks/grid-results/final/privacy.json).

## Features

- **Open and browse:** start screen, picker, drag-and-drop, local Bookshop demo with a bundled **1,000,000-row** `records` table; standalone SQLite snapshots up to **100 MiB** (verified opening a 103.6 MB file) under a 384 MiB WASM ceiling, 100 tables and 128 columns; invalid, WAL, oversized and unsupported snapshots refused locally.
- **Compact workspace:** collapsible sidebar (header toggle + command-palette action), session database switcher in the header database menu and **Databases** palette group (up to 8 opened files kept in memory only, cleared on Close), and minimal spacing throughout.
- **Command palette first:** a wide `Ctrl/⌘ K` palette searches tables, columns, tools and actions — open files/sample, switch tabs, filter, columns, exports, schema map, database info, search-all, exact row count, query commands, theme and help. No separate sidebar search box or rail clutter.
- **Grid:** sticky headers, row-number gutter, NULL/empty/whitespace/BLOB/number rendering, explicit 100-row pages with Previous/Next/Jump, one bound predicate with type-aware operators, one sort column, literal `/` contains filter, **Count rows** exact filtered count through Blood `bsqlite_count`, cell and rectangular selection, spreadsheet-safe TSV copy.
- **Performance-aware grid:** both-axis virtualization above 32 columns with row/column recycling, focus retention and ~4.5× faster diagonal traversal on the 100-column fixture.
- **Columns:** drag to reorder, focusable separators with keyboard 8 px resize and double-click reset, `Alt+ArrowLeft/Right` reorder, pin, hide and layout reset.
- **Investigation:** full-page schema map with declared foreign-key arrows, full-page Other objects, Search all and Database info views with Back/Escape state preservation; record inspector with typed fields, bounded JSON preview, Unix-time hints, hex/binary preview and byte download; single-column **View related record** with return to the exact cell; **Explore** page profiling; **Compare snapshot** in an isolated worker.
- **SQL workspace:** 12 session drafts, syntax highlighting, line-number gutter, active-line highlight, `Ln X, Col Y` cursor indicator, quote-aware bracket matching, multi-line Tab/Shift+Tab indentation, Enter auto-indent, simple Tab completion, identifier insertion, run selection or draft with `Ctrl/⌘ Enter`, last-20 history, visual query builder, restricted read-only SELECT grammar with joins, one non-recursive CTE, `IN` subqueries, grouping, ordering, selected aggregates, window and JSON functions.
- **Exports:** lossless typed JSON and spreadsheet-protected CSV up to 5,000 rows / 1 MiB (INTEGER, REAL, TEXT, BLOB/base64 and NULL up to 4 KiB per cell); page TSV, JSON Lines and Markdown; **selected-rows export** to CSV, TSV, typed JSON and JSON Lines from the Export dialog or command palette.
- **Components and accessibility:** locally bundled **Hugeicons** sprite (`icons.svg`) and inline symbols throughout, custom accessible dropdowns replacing native-looking selects, custom Hugeicons checkboxes, icon-only dialog close buttons, polished buttons/inputs/tabs/drawers, system/dark/light themes including the Blood-inspired default, labelled dialogs, live status announcements, roving grid tab stop, `aria-sort`/`aria-rowcount`/`aria-colcount`, keyboard alternatives for column controls, mobile drawer/table picker, forced-colors styles and reduced-motion-safe transitions.

Full status and boundaries: [FEATURES.md](FEATURES.md) · [WORKSPACE.md](WORKSPACE.md) · [STATUS.md](STATUS.md).

- **Credits:** start screen includes a subtle “Made by MorrowoodStudio” dofollow backlink to https://morrowoodstudio.dev.

## Built on Blood

The application logic target is **Blood owns the product**; only the browser host adapter that freestanding WASM cannot perform stays in JavaScript (file slices, workers, DOM events, dialogs, clipboard, downloads).

| Layer | Implementation |
|---|---|
| Engine | Pinned `anomalyco/blood` `bsqlite.cabi` compiled to WASM by Blood 0.0.26, Binaryen `-Oz`, memory capped at 6,144 pages (384 MiB), no host imports. |
| `viewer.blood` → `engine.wasm` | Header validation, identifier quoting, browse SQL construction, bound predicates, pagination/link helpers, lossless typed CSV/JSON serialization and the **full closed SELECT tokenizer/validator/reconstructor and read-only plan check**. |
| `chrome.blood` → `chrome.wasm` | Blood Web theme/help island using the pinned generic island ABI and inline Hugeicons SVG symbols. |
| JavaScript host | Thin `bridge.js`, `worker.js` (8-page LRU result cache including SQL pages), `host.js`, `workspace.js` and generated `patcher.js` for transport, rendering and browser APIs. See [docs/FAQ.md](docs/FAQ.md) for why zero JavaScript is not technically possible in a browser. |

See [BLOOD-OWNERSHIP.md](BLOOD-OWNERSHIP.md) for the module manifest and migration queue.

## Build from source

The verified Linux path targets Debian 13 x86-64 with Bash, Git, curl, tar, Node 24 with npm, `dpkg-deb`, `sha256sum`, Python 3.12 with SQLite serialization and the system LLVM 19 libraries. The first build downloads the pinned Blood compiler, LLVM/Binaryen tooling and upstream checkouts into a disposable directory (Linux needs downloaded Debian packages; this repo also builds locally on macOS arm64 with the published Blood compiler). Allow several GB of free space.

```sh
bash bootstrap.sh
python3 serve.py
```

Open http://127.0.0.1:8000/ in Chromium. The publishable directory is **dist/**. There is no application server. The fingerprinted bundle embeds the gzip-compressed engine, UI island, sample, worker source and host adapters; at boot the browser decompresses the engine with `DecompressionStream`.

macOS arm64 path used for this repository's local builds:

```sh
# Download Blood 0.0.26 macos-arm64 and check out pinned blood + blood-web commit SHAs, then:
export PATH=/path/to/blood-0.0.26:$PATH
bash compile.sh /path/to/pinned/blood
bash web.sh /path/to/pinned/blood-web   # portable macOS/GNU-BSD shell script
python3 build.py
```

For HTML/CSS/host-adapter-only edits, run `python3 build.py` while `engine.wasm`, `chrome.wasm` and `patcher.js` are present. For Blood edits, rerun `compile.sh`/`web.sh` first. Both scripts modify only the supplied disposable upstream checkouts.

## Verify

The test environment used Python 3.12, SQLite 3.53.1, Node 24.22.3, Playwright 1.62.0 and Chromium. GitHub Actions runs the `Verify` workflow (`.github/workflows/ci.yml`) for build, engine, SQL grammar and browser tests. Browser tests can use any Chromium via `CHROMIUM=/path/to/chromium`; they start their own loopback server. Use synthetic data only.

```sh
python3 -m pip install playwright==1.62.0
python3 fixture.py
cat bridge.js smoke.cjs | node
python3 differential.py
python3 test.py
python3 test.py --release      # enforces the 250 ms busy-worker disposal target
node cache-test.cjs
cat bridge.js select-test.cjs | node
python3 workspace_test.py
python3 benchmark.py
npm ci --ignore-scripts --prefix baseline
bash baseline/run.sh
```

The normal suite passes. `test.py --release` still fails the known busy-worker cancellation target (~2 s in headless Chromium) — see [STATUS.md](STATUS.md) and [ROADMAP.md](ROADMAP.md). The SQL grammar tests now exercise the compiled Blood `bsqlite_select` path directly; no JavaScript parser remains.

## Deploy

Featured live URL: https://bloodlite.morrowoodstudio.dev. Production is Cloudflare Pages project `bloodlite`, connected to GitHub `FALAK097/bloodlite` branch `main`, with `dist/` committed as the published artifact (`build_command` skips toolchain rebuilds on the Pages image). Every push to `main` triggers a production deployment. The custom domain `bloodlite.morrowoodstudio.dev` is attached directly to the Pages project via a proxied CNAME to `bloodlite.pages.dev` (Active, SSL enabled). The former `bloodlite-edge` Cloudflare Worker has been removed; no Cloudflare Worker, proxy, analytics, Functions, KV, D1, R2 or server-side database exists. Only the browser's local Web Worker is used.

See [DEPLOYMENT.md](DEPLOYMENT.md) for headers, verification, rollback and security notes. After a deployment, verify headers/hashes with `curl` and the [deployed benchmark](benchmarks/README.md#check-a-live-cloudflare-deployment).

## Current boundaries

- Read-only: cell editing, schema editing, writes, transactions and saving changes are unavailable in this build.
- Restricted SELECT grammar (no comments, `PRAGMA`, `EXPLAIN`, `UNION`, writes or arbitrary SQL); some valid SQLite syntax is rejected.
- One standalone UTF-8 snapshot per tab, up to 100 MiB; no WAL/journal recovery, encryption or remote URLs. Full memory image, not a lazy pager; 384 MiB WASM cap.
- 100-row pages, one sort key, one bound predicate in the grid; no continuous cross-page scroll.
- Cells over 4 KiB can cause page refusal; JSON preview can round numbers; typed exports are capped at 5,000 rows / 1 MiB.
- Busy-worker cancellation relies on worker termination and misses the 250 ms target; session recovery is incomplete.
- No service worker/installable offline cache under the v1 privacy contract. Not independently security audited.

## Performance lab

See [benchmarks/workspace-results](benchmarks/workspace-results/), [wide-grid trials](benchmarks/grid-results/), [previous optimization trials](benchmarks/round2/), [BENCHMARK-SUMMARY.md](BENCHMARK-SUMMARY.md), [BENCHMARKS.md](BENCHMARKS.md), [COMPARISON.md](COMPARISON.md), [PERFORMANCE.md](PERFORMANCE.md) and [PRIVACY-REPORT.md](PRIVACY-REPORT.md). After [benchmark setup](benchmarks/README.md), run `bash benchmarks/run.sh quick` for a smoke test. The full suite includes third-party page loads with no user files.

## License

Original work uses the [MIT license](LICENSE). Blood and Blood Web are MIT licensed. UI icons are MIT-licensed Hugeicons (`@hugeicons/core-free-icons` 4.5.2, see [notices/HUGEICONS-NOTICE.md](notices/HUGEICONS-NOTICE.md)). Other notices and Unicode attribution are in [notices](notices/). The benchmark-only SQLite WASM package is pinned in [baseline](baseline/package-lock.json) and distributed separately by its publisher.
