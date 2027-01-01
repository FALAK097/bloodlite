# Roadmap

Status: **feature-complete read-only preview** (not independently security audited). The goal is the smallest, fastest, best local-only SQLite viewer and editor in the browser, with product logic owned by [Blood](https://blood-lang.org/), no cloud processing or storage of user data, and only on-device convenience persistence (theme, workspace and current snapshot; cleared on Close except the theme preference). The GitHub Actions `Verify` workflow covers build, engine, SQL grammar and browser tests. Remaining post-launch items are tracked below.

See [SPEC.md](SPEC.md) for the contract and [README.md](../README.md) for current status.

## P0 — Release blockers and viewer credibility

1. **Cancellation that preserves the session**
   - Replace the 5-second watchdog + full worker termination path with a cooperative interrupt/progress path in bsqlite or bounded stepping.
   - Keep `Cancel` under 250 ms under saturated worker load.
   - Separate "stop job" from "close database"; preserve drafts and snapshot state.
2. **Continuous pagination and cache**
   - The 8-page LRU result cache (including SQL pages) is shipped; a 103.6 MB file open is verified under the 100 MiB limit and 384 MiB WASM ceiling.
   - Keyset/bounded-cursor paging for default browse with verified unique keys and deterministic tie-breakers.
   - Adaptive 200-row batches and adjacent prefetch remain.
   - Remove deep `OFFSET` scans from ordinary browsing; keep Jump as an explicit action.
3. **Large-file and memory envelope**
   - Measure 25 / 50 / 100 MiB snapshots against the 384 MiB WASM ceiling and publish copy-amplification and OOM results; a 103.6 MB open is already verified.
   - Count every copy (File, WASM input buffer, bsqlite private image, worker/GPU/DOM) and publish a support matrix.
   - Run 20 open/close/replace cycles and fix retention before raising limits.
   - Investigate a bounded page-provider/lazy pager only if bsqlite adds range access; `open_image` is currently a full copy.
4. **SQL authorization and coverage**
   - Keep the closed SELECT grammar in Blood and add differential/fuzz tests for Unicode, quoting, limits and malformed inputs.
   - Broaden supported read SQL safely (comments handled by the parser, CASE, more built-ins); provide precise "unsupported" explanations.
   - Expose query plans through a bsqlite plan API rather than `EXPLAIN` user SQL.
   - Never rely on regex, comment stripping or semicolon splitting as a security boundary.
5. **Lossless, streamed exports**
   - Lossless typed JSON (REAL, BLOB/base64, special float text, exact integers) and selected-rows CSV/TSV/typed JSON/JSON Lines are shipped within the current 5,000-row / 1 MiB bound.
   - Streaming larger exports with cancellation and a time budget remains; keep the current fast path for small exports.
   - Explicit source labels and partial-result warnings for larger/streamed exports remain.
6. **Accessibility and lifecycle**
   - Labelled dialogs, paged native table mode for screen readers, keyboard column resize/reorder, focus restoration through virtualization, 200% zoom, touch and forced-colors review.
   - Confirm close when drafts, running work or pending exports exist; block drops while a modal is open.
   - Add table-wide Find separate from the single bound filter.

## Post-launch checklist

- Cooperative <250 ms cancellation that preserves drafts and snapshot state.
- Larger-file/lazy-pager envelope, continuous pagination and streamed exports.
- Broader read-only SQL coverage, accessibility review, cross-browser and physical-mobile tests, and an independent security audit before any release claim.

## P1 — Viewer parity

- Multi-sort up to three keys with visible precedence; combined AND filters as removable chips with type-aware binding.
- Clickable views (with the same schema-safety rules as tables) and inert metadata for unsupported objects.
- Docked/resizable inspector on wide screens, declared vs actual types, bounded JSON Raw/Formatted tabs, 256-byte BLOB preview, composite foreign-key resolution, up to eight nested records with breadcrumb and Previous/Next.
- Structure view with indexes/uniqueness, inbound and outbound foreign keys, triggers and copyable highlighted DDL.
- CSV/JSON import into a table with preview and transaction (when editing lands).
- Search-in-table across text columns with debounce, cancellation and explicit scan scope.
- Release/ops: the GitHub Actions `Verify` CI workflow (Linux build and browser tests), macOS-portable `web.sh`, static Cloudflare Pages deployment at https://bloodlite.morrowoodstudio.dev with no backend/Worker, strict CSP and `Cache-Control: public, no-transform` are shipped; add macOS CI, reproducible artifact hashes, live-origin deployment checks, cross-browser matrix (Chromium, Firefox, WebKit/Safari), physical mobile tests and independent security review (rollback steps are in [DEPLOYMENT.md](DEPLOYMENT.md)).

## P2 — Blood ownership migration

Browser I/O, workers, DOM transport, clipboard, downloads and dialogs must remain a small documented host adapter. Everything else should move into Blood.

1. **SQL grammar/policy in Blood** — `select.blood` exported through the engine WASM; delete the JavaScript parser and keep differential parity tests. **(In progress/landed on this branch.)**
2. **Worker session/policy module in Blood** — request validation, stale-session checks, catalog membership, metadata/page-cache policy, search/compare/link derivation and error mapping behind a thin JS message shell.
3. **Workspace state/logic in Blood** — drafts/history, SQL highlighting and completion tokens, builder/filters, selection and virtualization math, export serializers, comparison diffs.
4. **UI runtime decision** — spike Blood Web v4 `App`/`View` against the pinned island ABI; measure grid event latency, textarea IME/caret, focus, memory and bundle size. Choose full Blood Web UI or Blood-owned state/logic with the minimal host renderer.
5. Keep the [BLOOD-OWNERSHIP.md](BLOOD-OWNERSHIP.md) manifest current whenever modules move; never market the build as JavaScript-free while a host adapter exists.

## P3 — Editor MVP (requires SPEC revision)

The v1 spec is intentionally read-only. Editing is a post-v1 scope change with its own security review.

- **Write-engine spike**: expose bsqlite writer/`exec_params`/savepoint/`export_image` under the existing 384 MiB cap; differential round-trip against SQLite CLI; write-admission refusal tests.
- **Edit a private copy**: inline grid edit (F2/double-click), insert/duplicate/delete, NULL set, generated-column and keyless-table refusal, change-set review with generated bound SQL, transactions, undo/redo, dirty indicators.
- **Explicit save**: "Save a copy" download everywhere; optional "Save to original" via File System Access API where supported with changed-on-disk/WAL conflict checks.
- **Schema editing v1**: create/drop table/index, add/rename column using SQLite's rebuild flow with DDL preview and unsupported-schema refusals.
- Rewrite privacy/security copy, SEC-02/03/04/05, DB-03/04, UX-04/06/07/10 and tests for dirty-state, rollback, conflicts and original-file protection.
- Fix cancellation before any editing: losing unsaved edits to a watchdog is unacceptable.

## P4 — Performance and size

- **Engine payload dominates**: ~5.04 MB raw / ~2.06 MB gzip vs ~16 KB gzip app JS/CSS. Evaluate a minimal read-only bsqlite export/feature-gated build, `-Oz` vs `-O2`, and streaming compile.
- Decide whether to serve a fingerprinted `.wasm` same-origin (removes base64-in-JS inflation, enables `compileStreaming`, requires CSP `connect-src 'self'` and boot-time-only fetch) or keep the embedded zero-request model.
- Move decompression/compilation off the main thread where possible; minify/dedupe worker source only after engine work.
- Optimize bsqlite joins/`IN`/`DISTINCT` and prepared-plan reuse; the editor exposes slow paths that currently collide with the watchdog.
- Keep benchmark reports current, scoped and honest: report slower cases, confidence intervals, total memory boundaries and deployed latency.
