# Blood ownership

Goal: all product decisions, SQL policy, data processing and application state live in [Blood](https://blood-lang.org/) compiled to WebAssembly. Only browser transport that a freestanding WASM module cannot perform remains in the audited JavaScript host adapter.

## Current manifest

| Module | Language | Responsibility | Status |
|---|---|---|---|
| `viewer.blood` → `engine.wasm` | Blood | Header validation, identifier quoting, browse SQL construction, bound predicates, exports (INTEGER/REAL/TEXT/BLOB/NULL), plan check, page/link helpers, restricted SELECT grammar/validator | **Product logic in Blood** |
| `chrome.blood` → `chrome.wasm` | Blood + Blood Web | Theme and help header controls with inline Hugeicons via the pinned island ABI; Blood-inspired tokens in `style.css` and original stacked-pages Bloodlite mark recolored Blood red `#dc1f3a` in `icon.svg` and the header | **Product logic in Blood** |
| `viewer.blood` SELECT section | Blood | Closed SELECT tokenizer, parser, reconstructor, function allowlist and bounds (export `bsqlite_select`) | Migrated from `select.js`; no JS fallback |
| `bridge.js` | JavaScript host | Typed ABI marshalling, memory views, ByBigInt decimal-safe cell transport, 1 MiB file slices | Host adapter (candidate for generated bindings) |
| `worker.js` | JavaScript host | Worker message transport, session/message validation, catalog checks, 8-page LRU result cache including SQL pages, async file reads | Host adapter; policy/cache decisions targeted for Blood session module |
| `host.js` | JavaScript host | Browser boot, file picker/drop, worker lifecycle/watchdog, DOM rendering, dialogs, clipboard, downloads, local persistence (`localStorage` theme/workspace, IndexedDB snapshot), screen state | Host adapter; screen state targeted for Blood UI |
| `workspace.js` | JavaScript host | Editor UI events, highlighting mirror, query builder, grid helpers, page formats, selection/copy, diff rendering | Host adapter; state/serializers targeted for Blood |
| `patcher.js` | JavaScript host (generated) | Trimmed Blood Web DOM adapter (dynamic hooks and trusted-HTML insertion disabled) | Generated host adapter |

## Non-negotiable JS host responsibilities

- `File.slice().arrayBuffer()` / drag-and-drop file bytes
- `DecompressionStream('gzip')`, `WebAssembly.compile`, Blob Worker construction and `postMessage`
- Watchdog timers and `worker.terminate()`
- DOM event capture, `<dialog>`, focus and scroll APIs
- `navigator.clipboard.writeText()` on explicit gesture
- `Blob` / `URL.createObjectURL()` downloads and revocation
- Local persistence APIs (`localStorage` and IndexedDB) for theme, workspace and the current snapshot, cleared on Close except the theme preference
- The generated Blood Web DOM patcher

These are documented browser capabilities, not business logic. Bloodlite does not claim to be JavaScript-free.

## Migration queue

1. **SELECT grammar → Blood** (landed on this branch): exported through the engine WASM, verified with differential and adversarial tests, JS parser deleted.
2. **Worker session/policy → Blood**: version/session/request validation, catalog membership, metadata/page-cache eviction policy, search match classification, comparison key checks, relationship/link derivation, error-code mapping. Keep JS only for async file reads and message transport.
3. **Workspace state/logic → Blood**: drafts/history, SQL highlight spans and completion candidates, visual query builder, filter/sort state, selection/range math, virtualization math, export serializers, compare diffs.
4. **UI runtime decision**: spike Blood Web v4 `App`/`View` for the grid and editor; measure event latency, textarea IME/caret, focus, memory and bundle size against pinned v1 island + host renderer. Choose full Blood Web UI only if it meets the interaction budget.
5. **Editor write path** (post-v1 scope): bsqlite writer/savepoint/`export_image` ABI in Blood, generated bound DML, undo/dirty state, explicit save with original-file protection.

## Verification expectations

- Every moved module needs Blood unit tests plus differential tests against the previous behavior and against upstream SQLite where applicable.
- Keep the exact checked-statement invariant for SQL: the same Blood validator emits and authorizes before stepping.
- Update this manifest and `STATUS.md` whenever ownership changes; do not silently reintroduce policy in host JavaScript.
- Re-measure WASM size, startup, memory and latency after each migration; document tradeoffs in benchmarks.
