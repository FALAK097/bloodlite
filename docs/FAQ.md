# FAQ

## Does Bloodlite need Cloudflare Workers on a custom subdomain, or does it run on Pages?

The application is a static site on **Cloudflare Pages** connected to GitHub `main`. The only "worker" the app needs is the **browser's local Web Worker** created from a Blob inside the tab — it is not a Cloudflare Worker, runs entirely on the device, and needs no server, subdomain or API.

The Cloudflare Worker `bloodlite-edge` on `bloodlite.morrowoodstudio.dev` is only a minimal custom-domain proxy to `https://bloodlite.pages.dev` (used because the available Cloudflare token could not create a DNS record directly for the Pages custom domain). If DNS edit access is available, attach `bloodlite.morrowoodstudio.dev` directly as a Pages custom domain (CNAME `bloodlite` → `bloodlite.pages.dev`) and the edge proxy can be removed. The Pages deployment itself works without it at `https://bloodlite.pages.dev`.

The proxy adds `Cache-Control: public, no-transform` to HTML so the Cloudflare zone does not inject a Web Analytics beacon; the strict CSP already blocks such scripts. No analytics, Functions, Workers KV, D1, R2 or server-side database are used by Bloodlite.

## Does a Cloudflare D1 database have a URL that Bloodlite can open?

No. D1 databases are not publicly addressable files. Access goes through the authenticated Cloudflare API or a Worker binding using an account ID, database ID and API token/credentials. A browser app cannot open a D1 database from a URL without either:

1. exposing credentials in the browser (unsafe), or
2. running a server/Worker proxy that stores credentials and queries D1.

Both would break Bloodlite's local-only, zero-egress design (`connect-src 'none'`, no backend, no cloud storage of database bytes or credentials). To inspect D1 data locally, export it from D1 (for example a `.sqlite` export or SQL dump converted to SQLite) and open that file in Bloodlite. A later opt-in remote mode could be added behind an explicit network/security review, but it is not part of this build.

## Is everything in Blood? Is there any JavaScript?

All engine and data-policy work is in Blood compiled to WebAssembly: SQLite engine (`bsqlite.cabi`), header validation, identifier quoting, browse SQL, predicates, pagination/link helpers, typed CSV/JSON serialization, the closed SELECT tokenizer/validator/reconstructor and read-only plan check. The header theme/help controls are a **Blood Web** island (`chrome.blood` → `chrome.wasm`).

A small audited JavaScript host adapter remains (`host.js`, `workspace.js`, `worker.js`, `bridge.js`, plus the generated trimmed Blood Web DOM patcher `patcher.js`) because browser capabilities — `File.slice()`, Web Workers, `postMessage`, `<dialog>`, clipboard, downloads, focus/scroll and DOM event dispatch — are not directly callable from freestanding WASM. **Zero JavaScript in a browser is not physically possible** without a host runtime; Blood Web itself ships a JS runtime/patcher. The goal is to keep moving product decisions/state into Blood and shrink the host adapter to transport only. Full UI migration to Blood Web v4 is tracked in [BLOOD-OWNERSHIP.md](../BLOOD-OWNERSHIP.md) and [ROADMAP.md](../ROADMAP.md).

## What is the database size limit?

Snapshots up to **100 MiB** are accepted (WASM linear memory capped at 384 MiB). The file is still copied into a memory image rather than lazily paged. Invalid/truncated/encrypted files, WAL snapshots and files over the limit are refused locally with guidance.

## What is the bundled demo database?

The default demo is a deterministic Bookshop database containing the two Bookshop customers, the three sample orders used by the guided workflow, and a `records` table with **1,000,000 rows** (`id`, `value`). It is generated outside the app by `fixture.py`, gzip-compressed and embedded locally; the app opens locally with no network access.

## Why Hugeicons?

UI icons come from the MIT-licensed `@hugeicons/core-free-icons` package and are bundled locally as `icons.svg` (no remote icon CDN). See [notices/HUGEICONS-NOTICE.md](../notices/HUGEICONS-NOTICE.md).
