# Architecture

Bloodlite is a static, local-only SQLite viewer built with [Blood](https://blood-lang.org/), `bsqlite.cabi` and WebAssembly. There is no application server, cloud API or SQLite JavaScript fallback.

## Runtime shape

```text
index.html + style.css + icon.svg (original stacked-pages mark, Blood red #dc1f3a) with inline Hugeicons SVG symbols
        │
        └── one fingerprinted module (dist/assets/*.js)
              ├── Blood Web UI island (chrome.wasm, theme/help chrome with inline Hugeicons)
              ├── compressed Blood engine (engine.wasm embedded as gzip base64)
              ├── Bookshop sample snapshot
              ├── worker source (bridge + worker router)
              ├── host.js  (browser APIs, DOM rendering, dialogs, session lifecycle, local persistence)
              └── workspace.js (editor/workspace interactions, grid helpers, workspace snapshot/restore)

Browser main thread
        │  postMessage({v, id, sid, request|file|module})
        ▼
Dedicated Blob Web Worker (per open database, one pristine boot worker reused once)
        │  bridge.js typed ABI calls into Blood WASM
        ▼
Blood engine WASM (no host imports, memory capped at 6,144 pages / 384 MiB)
        │  bsqlite.cabi: read-only image open, prepare/step, typed cells
        ▼
In-memory copy of the SQLite snapshot (never written back to the File)
```

## Where Blood runs

- **`viewer.blood` → `engine.wasm`** (compiled with pinned Blood `0.0.26` and `bsqlite.cabi` at `3a4ccc4d…`, optimized with Binaryen `-Oz`): header validation up to 100 MiB (a 103.6 MB file has been opened), quoted identifier generation, bound browse/filter/sort SQL, catalog checks, lossless typed CSV/JSON serialization preserving INTEGER, REAL, TEXT, BLOB/base64 and NULL, exact filtered row count via `bsqlite_count`, page/link helpers, the complete SELECT grammar/validator and read-only prepared-statement plan check. Memory is capped at 6,144 pages (384 MiB).
- **`chrome.blood` → `chrome.wasm`** (compiled with pinned Blood Web `49f7dca…`): theme/help chrome island using the generic `bw_open`/`bw_mount`/`bw_event` island ABI and Hugeicons `<use>` symbols from the inline sprite. The island is initialized from the saved `bloodlite.theme` preference so the light/dark/auto choice persists; the static header also includes the GitHub icon link.
- The JavaScript `select.js` parser has been **removed**; the closed SELECT tokenizer, validator and reconstructor now live in `viewer.blood` and are exported as `bsqlite_select`. `BLOOD-OWNERSHIP.md` tracks the module-by-module manifest.

Browser capabilities that cannot run inside a freestanding WASM module stay in the audited host adapter: file picking and `File.slice()` reads, `DecompressionStream`, `WebAssembly.compile`, `Worker` creation/termination and watchdog, `postMessage` transport, DOM insertion/events, `<dialog>`, clipboard writes, Blob downloads, local persistence (`localStorage`/IndexedDB), and the trimmed Blood Web DOM patcher.

## Message protocol (worker)

Every message carries `v` (protocol version), `id` (monotonic request ID), `sid` (random session ID) and one payload. Responses echo the same IDs. The worker rejects wrong versions, non-increasing IDs, stale sessions and payloads outside limits.

| Request | Operation |
|---|---|
| `{module}` | Initialize one engine instance in the worker. |
| `{file, demo}` | Validate the 100-byte header in Blood, read 1 MiB slices into WASM, open a read-only image and return the catalog plus file header facts. Only one file is accepted per worker. |
| `{request:{table, ...}}` | Bounded 100-row browse page with one optional bound predicate and one sort column. Validates table/column names against the cached catalog metadata. |
| `{request:{table, structure:true}}` | Cached `PRAGMA table_info` + `PRAGMA foreign_key_list` metadata and derived single-column links. |
| `{request:{action:12, sql, ...}}` | Compile through the closed Blood SELECT grammar, verify with `bsqlite_stmt_info` readonly check, then step at most 10,000 rows in pages. |
| `{request:{action:13}}` | Full catalog metadata map for schema map/comparison. |
| `{request:{action:14, ...}}` | Bounded literal scan for Search all. |
| `{request:{action:16, ...}}` | Exact filtered table count through Blood `bsqlite_count`. |
| `{request:{action:15, ...}}` | Bounded snapshot-compare extraction (single primary key, ≤100 rows). |
| `{request:{format}}` | Blood serializer for typed JSON or spreadsheet-safe CSV; bypasses page cache. |

The worker keeps a bounded 8-page LRU result cache covering both browse and SQL pages, a per-table metadata cache and immutable snapshot state. Closing terminates the worker and clears the cache; replacement always uses a fresh worker before fully ingesting the new file.

## Local persistence

All persistence is on-device with zero cloud upload (`connect-src 'none'`, no backend or analytics):

- `localStorage` key `bloodlite.theme` stores `auto`/`dark`/`light`; Blood dark is the default appearance and the preference survives refresh/return.
- `localStorage` key `bloodlite.workspace` stores the workspace snapshot from `workspace.js`: current table, tab, per-table filter/sort/page/layout, SQL drafts/history/cursor draft and sidebar collapsed state.
- IndexedDB database `bloodlite-local`, object store `kv`, key `snapshot` stores the current database snapshot as a `File`/`Blob`, or a `{demo:true}` marker for the bundled Bookshop sample (regenerated from embedded bytes). User files remain in this browser's local IndexedDB only.

On boot `host.js` loads the snapshot and workspace and restores them together; `beforeunload`/`pagehide` flush pending UI state. **Close database** removes `bloodlite.workspace` and the `snapshot` record and terminates workers; only `bloodlite.theme` remains. The session database switcher (up to 8 opened files) is in-memory only and cleared on Close; the persisted snapshot covers only the current database. There are no cookies, `sessionStorage`, Cache API, OPFS entries, saved file handles or service worker. Tradeoff: snapshot and workspace stay in the browser profile until Close or clearing site data.

## Appearance

The interface uses its own original stacked-pages Bloodlite mark recolored Blood red `#dc1f3a` in `icon.svg` and the header. Blood-lang.org is only inspiration for the dark ink + crimson/red palette, monospace typography and sharp borders: ground `#191919` / sidebar `#202020`, Blood red `#dc1f3a`/`#ff4258`, no green/teal accents. Blood dark is the default; a light theme is optional. Tokens live in `style.css`; the header theme control renders in `chrome.blood`; `host.js` initializes it from and persists `bloodlite.theme`, Hugeicons load from inline SVG symbols embedded in the page and header island, and the header includes a GitHub icon link to https://github.com/FALAK097/bloodlite (`target="_blank"`, `rel="noopener"`).

## Value handling

Cells are typed across the ABI: NULL (`null`), signed 64-bit integers (`BigInt`, never JavaScript `Number`), IEEE-754 doubles, UTF-8 text, and BLOBs (`{blob, data}`). Text reaches the DOM only through `textContent`/escaped attribute setters. Display truncates grid previews at 256 characters while the inspector can show raw values and copy/download actions.

## Security boundaries

- The database file is opened read-only with the engine reader flag; no writable filesystem, network, extension loader or host import exists in the WASM module.
- SQL read policy is a closed reconstructed SELECT grammar; identifiers are derived only from the validated catalog and quoted, values are bound parameters, and the prepared plan must report read-only before stepping.
- The Content Security Policy disallows all network connections and third-party resources (`connect-src 'none'`); workers are Blob-constructed from the build-generated source. Local persistence lives only in this browser's `localStorage`/IndexedDB as documented above. See [`_headers`](../_headers).
- Browser input bytes are treated as untrusted only within the documented limits; the parser and schema paths have not received an independent security audit.

## Build pipeline

1. `bootstrap.sh` fetches pinned Blood, Blood Web, LLVM/Binaryen tooling and builds in a disposable directory (Linux x86-64 path; macOS can use the published arm64 Blood compiler with the same `compile.sh`/`web.sh` steps).
2. `compile.sh` copies `viewer.blood` into the pinned `bsqlite.cabi` checkout and builds `engine.raw.wasm`; `optimize.sh` runs Binaryen `-Oz --all-features` to produce `engine.wasm`.
3. `web.sh` (macOS-portable, GNU/BSD shell compatible) builds the trimmed theme island into `chrome.wasm` and generates a safe `patcher.js` without dynamic hooks or trusted-HTML insertion.
4. `fixture.demo()` generates the deterministic Bookshop + 1,000,000-row `records` database; `build.py` caps WASM memory to 6,144 pages (384 MiB), gzip-compresses the engine and demo, embeds engine/UI WASM/sample/worker source as build-generated constants, fingerprints CSS/JS and writes `dist/` with `_headers`, `icon.svg`, `404.html`, `robots.txt` and `sitemap.xml`.

## Deployment shape

Cloudflare Pages project `bloodlite` serves the static `dist/` artifact from the GitHub repository at `bloodlite.pages.dev`; the custom domain `bloodlite.morrowoodstudio.dev` is attached directly to the same Pages project with a proxied CNAME (Active, SSL enabled). The former `bloodlite-edge` Cloudflare Worker has been removed; no Cloudflare Worker, proxy or application backend exists. All application content, headers and CSP come from the committed artifact; `_headers` sets `Cache-Control: public, no-transform` so the zone does not inject analytics beacons (the strict CSP would also block them), and the strict CSP is verified on the live domain. No logs, analytics or database data are sent to Cloudflare beyond normal static-asset HTTP requests. This is a feature-complete read-only preview without an independent security audit; remaining post-launch work is listed in [ROADMAP.md](../ROADMAP.md) and [STATUS.md](../STATUS.md).
