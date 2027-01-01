# Features

**Live:** https://bloodlite.morrowoodstudio.dev  
**Source:** https://github.com/FALAK097/bloodlite  
**Status:** experimental read-only build · [SPEC.md](SPEC.md) is the release contract

Bloodlite is a local, offline-capable SQLite viewer built on [Blood](https://blood-lang.org/), `bsqlite` and WebAssembly. A synthetic Bookshop database is bundled so the complete workflow works without an account, backend, installation or network connection after the app has loaded.

Live: https://bloodlite.morrowoodstudio.dev · Screenshot gallery: [docs/screenshots](screenshots/README.md). The interface uses a Blood-inspired dark ink + crimson/red theme matching https://blood-lang.org/ (ground `#090909`, Blood red `#dc1f3a`/`#ff4258`, monospace type, sharp borders, original stacked-pages mark recolored Blood red in `icon.svg`, optional light theme, no green/teal accents). See `style.css`.

## Privacy and locality

| Capability | What it means |
|---|---|
| Local processing | The SQLite engine runs in a browser Web Worker as an import-free Blood WebAssembly module. |
| No uploads | Database bytes, filenames, searches, queries and results stay in the tab. No application backend, API, analytics, fonts, CDNs or third-party scripts exist. |
| Strict content policy | The shipped `_headers` sets `default-src 'none'`, `connect-src 'none'`, `script-src 'self' 'wasm-unsafe-eval'`, `worker-src blob:` and `frame-ancestors 'none'`. |
| No hidden persistence | No cookies, `localStorage`, `sessionStorage`, IndexedDB, Cache API, OPFS or service worker are used. Closing the database clears the session and terminates workers. |
| Read-only original | Files are opened as a memory copy with reader-only engine flags. The original file is never written. |
| Offline after Ready | After the local engine initializes, network access can be disconnected and the full sample, second-file, query, inspect, export and close flows continue to work. |
| Verifiable output | Typed JSON preserves signed 64-bit integers as decimal strings and NULL explicitly. CSV prefixes formula-like text with `'`; spreadsheet behaviour varies. |

See [SECURITY.md](SECURITY.md), [PRIVACY-REPORT.md](PRIVACY-REPORT.md) and the archived [privacy checks](benchmarks/grid-results/final/privacy.json).

## Opening and browsing

- **Start screen** with file picker, drag-and-drop and one-click Bookshop sample.
- **Bundled million-row seed:** Bookshop tables plus a deterministic `records` table with **1,000,000 rows**, gzip-embedded and unpacked locally.
- **Standalone SQLite snapshots** up to **100 MiB** under a 384 MiB WASM ceiling (verified opening a 103.6 MB file), 100 ordinary tables and 128 columns, subject to schema/page budgets. Invalid headers, WAL mode, oversized files and unsupported snapshots are refused with local guidance.
- **Explorer** with object counts, Hugeicons, compact mobile drawer, keyboard navigation and a collapsible sidebar toggle; table/column search and every command live in the Ctrl/⌘ K command palette.
- **Session database switcher:** the header database menu and command palette **Databases** group list up to 8 databases opened during the session for one-click switching; references are kept in memory only and cleared on Close.
- **Data grid** with sticky headers, row-number gutter, NULL/empty/whitespace/BLOB/number distinction, 100-row pages, Previous/Next/Jump, deterministic sorting and literal `contains` filtering.
- **Wide-grid virtualization** on both axes for tables above 32 columns; rows and columns recycle while keeping focus and selection stable. Benchmarked 4.5× faster diagonal traversal with ~198 mounted cells instead of ~2,778 on a 100-column fixture.
- **Column controls** to reorder by drag, resize, hide, pin and reset layout; virtual rows can be disabled for a full 100-row page.
- **Selection and copy** with click, Shift-click rectangles, keyboard arrows/Home/End/Page Up/Down, Ctrl/⌘ A page selection and spreadsheet-safe TSV copy.
- **Structure** view with original DDL, column metadata and declared foreign keys.
- **Other objects** full-page view for inert definitions of indexes, triggers, views and other schema objects.

## Investigation workflow

- **Polished interactions:** clicking outside any dialog/palette backdrop dismisses it; custom dropdowns close independently without closing their parent dialog; compact spacing throughout; subtle “Made by MorrowoodStudio” backlink on the start screen.
- **Full-page tools** for Schema map, Other objects, Search all, Database info and Compare snapshot, with Back/Escape restoring the previous grid/filter/scroll state.
- **Custom components:** accessible custom dropdown listboxes (synced with hidden native selects for form semantics), custom Hugeicons checkboxes, icon buttons and polished dialogs/tables/tabs; Hugeicons are bundled locally in the `icons.svg` sprite and inline symbols.
- **Filter dialog** with type-aware operators: equals, not equals, less/greater, ranges, literal contains, starts with, IS NULL and IS NOT NULL. `/` from a focused cell opens literal contains.
- **Schema map** searches table and column names and visualises declared foreign-key relationships; single-column arrows open the referenced record.
- **Record inspector** shows typed fields, bounded JSON preview, potential Unix timestamp hints, hex/binary preview and a download button for binary cells. **View related record** resolves a declared foreign key inside the inspector; Escape returns to the exact original cell.
- **Search all** scans eligible tables for a literal term with caps, progress, stop control and explicit partial/skipped labels.
- **Explore** profiles distinct values and frequencies on the current page.
- **Compare snapshot** opens an isolated second worker and compares schema definitions plus small keyed tables, listing added, removed and changed records.
- **Database info** shows file size, page size, page count, encoding, engine/browser/locality status and limits.
- **Count rows** returns the exact count for the current table and active predicate via a Blood `bsqlite_count` path, shown in the status bar.
- **Command palette** (`Ctrl/⌘ K`) is the primary navigation: grouped Actions, Tables, Tools and Queries with relevance search over labels, keywords and column names, Hugeicons, shortcut hints and full keyboard navigation.

## SQL workspace

- **Multiple session drafts** (up to 12) with highlighting, line-number gutter, active-line indicator, `Ln X, Col Y` status, quote-aware bracket matching, multi-line Tab/Shift+Tab indentation, Enter auto-indent, simple Tab completion, identifier insertion, run selection and run current draft (`Ctrl/⌘ Enter`).
- **History** of the last 20 successful statements in memory; restore inserts text without re-running. Clear history and close discard it.
- **Visual query builder** combines up to six predicates with AND/OR, sort selection, SQL preview and "Open in SQL".
- **Restricted read-only SELECT dialect** handled by the Blood validator: explicit aliases, INNER/LEFT joins (up to four), one non-recursive CTE, `IN` subqueries, grouping, ordering, selected aggregates, window functions, JSON functions and a closed function allowlist.
- **Clear local errors** for unsupported SQL with the draft preserved; one read-only statement per run.
- **Results grid** with pagination up to 10,000 rows, previous-result distinction and exports.

## Export and copy

- **Lossless typed JSON** and **spreadsheet-protected CSV** for the current query or filtered table result, bounded to 5,000 rows / 1 MiB, preserving INTEGER, REAL, TEXT, BLOB (base64) and NULL up to 4 KiB per cell.
- **Page formats** for the current page: TSV, typed JSON Lines and Markdown, including hidden columns.
- **Selected-rows export** to CSV, TSV, typed JSON and JSON Lines (all result columns in schema order, spreadsheet protection retained) from the Export dialog and command palette when a cell/range selection exists.
- **Exact value copy** in the inspector with formula-text warning; clipboard access is write-only on an explicit gesture.
- **Generic download filenames**; object URLs are revoked after the browser accepts the download.

## Accessibility, responsive design and appearance

- Blood-inspired dark ink + crimson/red theme matching https://blood-lang.org/: ground `#090909`, Blood red `#dc1f3a`/`#ff4258`, monospace typography, sharp borders and the original stacked-pages mark recolored Blood red (`icon.svg`), with an optional light theme and no green/teal accents. Tokens live in `style.css`; the header control uses the Blood Web chrome island.
- Responsive layout: docked sidebar on desktop, collapsible compact navigation and mobile drawer, mobile table picker with keyboard navigation, SQL editor collapse toggle on short screens.
- Roving grid tab stop, `aria-sort`, `aria-rowcount`, labelled dialogs, live status region, visible focus rings, forced-colors support and keyboard alternatives for column controls.
- Touch target sizing on coarse pointers and reduced-motion-safe interactions.

## Architecture and Blood ownership

| Layer | Implementation |
|---|---|
| SQLite engine | Pinned `anomalyco/blood` `bsqlite.cabi` built to `wasm32` with Blood, Binaryen `-Oz`, capped at 384 MiB memory. |
| Viewer engine logic | [viewer.blood](viewer.blood): header validation, identifier quoting, browse SQL construction, bound predicates, pagination/count helpers, typed CSV/JSON serialization, read-only plan check and **the restricted SELECT grammar/validator** (migrated from JavaScript). |
| UI chrome | [chrome.blood](chrome.blood) compiled with Blood Web and a patched, trimmed local DOM adapter. |
| Host adapter | Thin `host.js`, `workspace.js`, `worker.js`, `bridge.js` transport/render code for browser APIs, DOM events, worker messaging, 8-page LRU result caching (including SQL pages) and WASM ABI marshalling. |
| Tests and benchmarks | Python/Node harnesses generate synthetic fixtures and run differential, privacy, layout, grid and performance trials offline. |

See [BLOOD-OWNERSHIP.md](BLOOD-OWNERSHIP.md) for the module-by-module migration manifest.

Build tooling includes a macOS-portable `web.sh` and the GitHub Actions `Verify` workflow (`.github/workflows/ci.yml`) for engine, SQL grammar, worker and browser checks.

## Known limitations

- Read-only by design: cell editing, schema editing, writes, transactions and saving changes are not available in this build.
- Restricted SELECT grammar rather than arbitrary SQLite SQL; some valid SQLite syntax is rejected and comments/PRAGMA/EXPLAIN are not supported.
- One standalone database per tab; no multi-tab database sessions, WAL/journal recovery, encrypted databases or remote URLs.
- 100 MiB snapshot cap (103.6 MB file verified) under a 384 MiB WASM ceiling, 100-row pages, one sort key and one bound predicate at a time in the data grid; no lazy pager.
- Large cells over 4 KiB can cause page refusal; JSON preview can round numbers; typed exports support REAL and BLOB values up to 4 KiB per cell.
- Busy-worker cancellation still relies on a watchdog/worker termination and misses the 250 ms release target; session recovery is incomplete.
- No service worker or installable offline cache under the v1 privacy contract; a fresh visit needs network access.
- Not independently security audited. Use trusted synthetic snapshots.

## Roadmap

See [ROADMAP.md](ROADMAP.md) for the prioritized work plan covering cancellation, continuous scrolling, larger streamed exports, editor mode, full Blood migration and release gates.
