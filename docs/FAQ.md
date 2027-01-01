# FAQ

## Does Bloodlite need Cloudflare Workers on a custom subdomain, or does it run on Pages?

No Cloudflare Workers are needed. It runs **only on Cloudflare Pages**. The custom domain `bloodlite.morrowoodstudio.dev` is attached directly to the Pages project with a proxied CNAME to `bloodlite.pages.dev` (Active, SSL enabled); no Cloudflare Worker, proxy, Functions, KV, D1, R2 or backend exists. The former `bloodlite-edge` Worker has been removed. The only "worker" is the browser's **local Web Worker** created from a Blob inside the tab — it runs on the user's device and needs no server or subdomain.

Pages serves the static artifact from `https://bloodlite.pages.dev` and `https://bloodlite.morrowoodstudio.dev`. `_headers` sets `Cache-Control: public, no-transform` on the document so Cloudflare does not inject a Web Analytics beacon; no analytics or injected scripts are present. The strict CSP (`connect-src 'none'`) has been verified on the live domain, and there is no backend or cloud storage.

## Does a Cloudflare D1 database have a URL that Bloodlite can open?

No. D1 databases are not publicly addressable files. Access goes through the authenticated Cloudflare API or a Worker binding using an account ID, database ID and API token/credentials. A browser app cannot open a D1 database from a URL without either:

1. exposing credentials in the browser (unsafe), or
2. running a server/Worker proxy that stores credentials and queries D1.

Both would break Bloodlite's local-only, zero-egress design (`connect-src 'none'`, no backend, no cloud storage of database bytes or credentials). To inspect D1 data locally, export it from D1 (for example a `.sqlite` export or SQL dump converted to SQLite) and open that file in Bloodlite. A later opt-in remote mode could be added behind an explicit network/security review, but it is not part of this build.

## Is everything in Blood? Is there any JavaScript?

All engine and data-policy work is in Blood compiled to WebAssembly: SQLite engine (`bsqlite.cabi`), header validation, identifier quoting, browse SQL, predicates, pagination/link helpers, typed CSV/JSON serialization, the closed SELECT tokenizer/validator/reconstructor and read-only plan check. The header theme/help controls are a **Blood Web** island (`chrome.blood` → `chrome.wasm`).

A small audited JavaScript host adapter remains (`host.js`, `workspace.js`, `worker.js`, `bridge.js`, plus the generated trimmed Blood Web DOM patcher `patcher.js`) because browser capabilities — `File.slice()`, Web Workers, `postMessage`, `<dialog>`, clipboard, downloads, focus/scroll and DOM event dispatch — are not directly callable from freestanding WASM. **Zero JavaScript in a browser is not physically possible** without a host runtime; Blood Web itself ships a JS runtime/patcher. The goal is to keep moving product decisions/state into Blood and shrink the host adapter to transport only. Full UI migration to Blood Web v4 is tracked in [BLOOD-OWNERSHIP.md](../BLOOD-OWNERSHIP.md) and [ROADMAP.md](../ROADMAP.md).

The worker keeps an 8-page LRU result cache that includes browse and SQL pages; metadata, exports and sample joins bypass or sit outside the page cache. In the browser, Hugeicons ship locally as inline SVG symbols (no remote icon CDN), and the original stacked-pages Bloodlite mark recolored Blood red `#dc1f3a` is `icon.svg` and the header mark. The header also includes a GitHub icon link to https://github.com/FALAK097/bloodlite (`target="_blank"`, `rel="noopener"`) alongside theme and help; the start screen keeps the “Made by MorrowoodStudio” credit link.

## What is the database size limit?

Snapshots up to **100 MiB** are accepted (WASM linear memory capped at 384 MiB; opening a 103.6 MB file has been verified). The file is still copied into a memory image rather than lazily paged. Invalid/truncated/encrypted files, WAL snapshots and files over the limit are refused locally with guidance.

## What theme, logo and favicon does Bloodlite use?

Bloodlite uses its own original stacked-pages mark (the pre-existing Bloodlite logo) recolored Blood red `#dc1f3a` in `icon.svg` and the header — not Blood's logo or favicon. Blood-lang.org is only inspiration for the dark ink + crimson/red palette, monospace typography and sharp borders: ground `#191919` / sidebar `#202020`, Blood red `#dc1f3a` and `#ff4258`, with no green/teal accents. The dark theme is the default; a light/dark/auto toggle in the header (auto follows `prefers-color-scheme`) is initialized from `localStorage` key `bloodlite.theme` (`auto`/`dark`/`light`) and persists across refresh and return. Theme tokens live in `style.css`; the header control uses the Blood Web chrome island.

## What does Bloodlite store locally?

Local persistence is for user convenience with **zero cloud upload** (`connect-src 'none'`, no backend, analytics or telemetry):

- `localStorage` `bloodlite.theme` — theme preference (`auto`/`dark`/`light`), persists until changed or site data is cleared.
- `localStorage` `bloodlite.workspace` — workspace UI state: current table, tab, per-table filter/sort/page/layout, SQL drafts/history/cursor draft, and sidebar collapsed state.
- IndexedDB database `bloodlite-local`, store `kv`, key `snapshot` — the current database snapshot as a File/Blob, or a `{demo:true}` marker for the bundled demo (regenerated from embedded bytes). User files are stored only in this browser's local IndexedDB.

Refreshing or reopening restores the database and state locally. **Close database** clears `bloodlite.workspace` and the snapshot record and terminates workers; only the theme preference remains. The session database switcher's up-to-8 entries are memory-only and cleared on Close (the persisted snapshot covers the current database only). No cookies, `sessionStorage`, Cache API, OPFS, saved file handles or service worker are used. Tradeoff: until Close or clearing site data, the current snapshot and workspace remain in this browser profile; they are not encrypted or synced. Browser tests verify workspace/snapshot clearing on Close and that only the theme key remains. The historical report in [PRIVACY-REPORT.md](../PRIVACY-REPORT.md) predates local persistence and was not rerun.

## Is it a feature-complete release?

It is a feature-complete read-only preview, not independently security audited. The `Verify` GitHub Actions workflow runs build, engine, SQL grammar and browser tests. Remaining post-launch items include <250 ms session-preserving cancellation, a lazy pager and larger-file envelope, streamed exports beyond 5,000 rows / 1 MiB, broader read-only SQL, accessibility and cross-browser/physical-mobile testing, an independent security audit, and post-v1 editing.

## What is the bundled demo database?

The default demo is a deterministic Bookshop database containing the two Bookshop customers, the three sample orders used by the guided workflow, and a `records` table with **1,000,000 rows** (`id`, `value`). It is generated outside the app by `fixture.py`, gzip-compressed and embedded locally; the app opens locally with no network access.

## Why Hugeicons?

UI icons come from the MIT-licensed `@hugeicons/core-free-icons` package and are bundled locally as inline SVG symbols in `index.html` and the header island (no remote icon CDN). See [notices/HUGEICONS-NOTICE.md](../notices/HUGEICONS-NOTICE.md).
