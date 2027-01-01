# Engineering status

This repository is a reduced read-only build. A passing subset does not certify any complete release gate.

## Ownership and pins

| Component | Implementation |
| --- | --- |
| Blood compiler | 0.0.26, build 9278c48e, Linux x86-64 archive verified in bootstrap.sh and macOS arm64 archive used for local builds |
| Engine source | anomalyco/blood at 3a4ccc4d53ec1cc0ef19a541a2c35c416b14af9d, bsqlite.cabi, wasm32 release |
| Blood Web | anomalyco/blood-web at 49f7dca595840836a4edbdd2894113de9f5e3cd0, optimized for size |
| WASM optimization | Binaryen 123.0.0 from optimizer/package-lock.json, -Oz --all-features before the memory cap |
| LLVM | Debian 19.1.7-3+b1 clang, libclang-cpp, libllvm, libz3-4 and lld with SHA-256 checks |
| viewer.blood | Header validation, identifier quoting, query construction, bound predicates, pagination helpers, lossless typed CSV/JSON serialization (INTEGER, REAL, TEXT, BLOB/base64, NULL), read-only plan check and the complete closed SELECT tokenizer/validator/reconstructor |
| chrome.blood | Blood Web header controls and appearance state, reusing the generic upstream island ABI; Blood-inspired dark ink + crimson theme tokens in style.css and Blood drop mark in icon.svg |
| patcher.js | Generated from the pinned DOM adapter without automatic boot, remote hooks, template HTML or trusted HTML insertion |
| host.js | Browser APIs, event handling, dialogs, grid rendering, session UI and request dispatch. Some screen state and behavior still live here. DB-02 remains incomplete. |
| worker.js | Versioned message routing, metadata cache, eight bounded LRU result pages including SQL pages, catalog checks and relationship transport. Further state and policy migration to Blood is required. |
| bridge.js | ABI calls, typed memory access, decimal-safe BigInt transport, bounded batches, no dynamic SQL construction |
| build.py | Checks the WASM memory section, caps it at 6,144 pages (384 MiB), embeds bytes and static worker source, and fingerprints assets |

The engine can prepare statements and report statement information. That interface alone does not authorize nested functions, schema expressions or every implicit operation. The restricted SELECT parser in viewer.blood tokenizes, authorizes and reconstructs statements for a read-only plan check in the same engine module. workspace.js currently owns editor state, selection and comparison UI. These adapters still require review and migration toward the Blood ownership goal. The conservative DDL guard can refuse ordinary tables. It is not a full schema validator. The worker must be reviewed before handling adversarial snapshots.

## Release checklist

| Requirements | Evidence and open work |
| --- | --- |
| DB-01, SEC-03, T03–04 | External SQLite fixture, read-only image, denied direct mutations, bound lookup, fixed join and signed extrema tested. Closed SELECT grammar tested. Full semantic authorization and independent review pending. |
| UX-01–06, DB-04, T01–02, T06–07 | Chromium offline demo with 1,000,000-row seed table and second file, command palette, custom components, full-page tools, inspector return, paging, NULL and literal filters, unusual names, binary lengths, REALs, WITHOUT ROWID and schema tested; a 103.6 MB file opens under the 100 MiB limit and 384 MiB WASM ceiling. Deep offsets, ties, composite links, view support, continuous cross-page scrolling, long fields and malformed structures need work. |
| DB-03, SEC-01–02, T05, T08 | Session IDs, stale response checks, cancellation, storage and HTTP request checks. Busy-loop test misses target. Back/forward cache, worker traffic and full privacy audit pending. |
| UX-07–08, SEC-04–05, T09–10, T15 | Fixed sample join, lossless typed JSON (REAL/BLOB) and protected CSV. Differential suite checks cross-page export and formula prefixes. Restricted SQL editor with gutter/active line/bracket matching/Tab-Shift+Tab/Enter auto-indent, selected-rows exports, session history, rectangular selection, combined predicates and capped database search implemented. Full SQL coverage and larger streaming exports pending. |
| UX-09–10, T11 | Keyboard drill-down, Escape, theme, 375 px emulation, bad-file recovery tested. Labelled dialogs, live status, keyboard column resize/reorder, focus retention, close confirmation, modal drop guard and mobile search/commands added. Screen readers, physical touch devices, zoom and comprehensive layout review pending. |
| PERF-01–02, T12 | [Local measurements](BENCHMARKS.md) cover startup, scrolling, process memory, network and SQL comparisons. Busy-worker cancellation misses the target. Long-term retention, production hosting and physical devices remain unresolved. |
| OPS-01–03, DB-02, T13–14 | Static build, strict CSP verified live, pinned tools, adapter inventory, GitHub Actions `Verify` workflow (`.github/workflows/ci.yml`), macOS-portable `web.sh` and a live Cloudflare Pages deployment backed by GitHub main at https://bloodlite.morrowoodstudio.dev (custom domain direct CNAME, SSL enabled; former `bloodlite-edge` Worker removed). SELECT grammar moved to Blood; further worker/UI ownership migration, dependency audit and independent review pending. |

## Deployment and rollback

**Current origin:** https://bloodlite.morrowoodstudio.dev (Cloudflare Pages project `bloodlite` connected to GitHub `FALAK097/bloodlite` branch `main`; custom domain attached directly to Pages via proxied CNAME to `bloodlite.pages.dev`, Active with SSL enabled). The former `bloodlite-edge` Cloudflare Worker has been removed; no Cloudflare Worker, proxy or backend exists. The published `dist/` is committed so the Pages image does not run the pre-alpha Blood toolchain; every push to `main` triggers a production deployment.

This is still an unreviewed origin, not a certified release. Before any release claim, archive dist with its hashes, disable injected analytics/script rewriting/HTML rewriting/preview builds from untrusted branches, keep credentials outside the build, verify response headers from `_headers`, MIME types, no redirects, no added scripts, offline sample and local-file workflow on a synthetic fixture, and promote the identical artifact. On a privacy or correctness regression, roll back to the last verified Pages deployment or publish a maintenance page. Tell users to close affected tabs. Existing tabs cannot be forcibly updated.
