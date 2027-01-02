# Bloodlite — agent notes

Bloodlite is a static, client-only WASM SQLite viewer. There is no runtime backend, Cloudflare Worker, proxy, Pages Function, D1, KV, R2, or analytics. The only "worker" is the browser Web Worker inside the bundled JS.

## Deployment (Cloudflare Pages)

- Production `https://bloodlite.morrowoodstudio.dev` is attached directly to the Cloudflare Pages project `bloodlite` (GitHub `main`, build command `echo "Using prebuilt dist"`, destination `dist/`). The former `bloodlite-edge` Worker was removed — do not add a proxy Worker back.
- `dist/` is committed and published as-is. Build locally with `python3 build.py` (or `web.sh`) from source files (`index.html`, `host.js`, `workspace.js`, `patcher.js`, `style.css`, `404.html`, `404.css`, `robots.txt`, `sitemap.xml`, WASM/Blood sources). `build.py` emits fingerprinted JS/CSS, `dist/index.html`, `dist/404.html` with a hashed 404 CSS link, and copies `_headers`, `robots.txt`, `sitemap.xml`, `icon.svg`. Commit the rebuilt `dist/` with source changes.

## Static surface and invariants

- `dist/404.html` gives Cloudflare Pages a real `404` status for unknown paths. `robots.txt` and `sitemap.xml` are real files at the dist root (before Jan 2027 they soft-404ed to the SPA shell). CI (`.github/workflows/ci.yml`) checks these files exist, that `robots.txt` references the sitemap, and that `404.html` has a hashed CSS link.
- `_headers` sets the strict CSP on `/*` (`default-src 'none'; script-src 'self' 'wasm-unsafe-eval'; worker-src blob:; connect-src 'none'; ...`), `Cache-Control: public, no-transform` on `/` (stops Cloudflare injecting any Web Analytics beacon; the CSP would block it anyway), and `Cache-Control: public, max-age=31536000, immutable` on `/assets/*`. Never add external fonts, analytics, images, or network requests.
- `index.html` carries `meta name="description"`, canonical URL, Open Graph/Twitter tags, and `SoftwareApplication` JSON-LD (CSP-compatible data script). There is deliberately no `og:image`: the only image is an SVG icon, and social scrapers need a real raster image before one should be referenced.
- `DEPLOYMENT.md`, `PRIVACY-REPORT.md` and `docs/FAQ.md` describe the verified headers, privacy claims, and deployment; keep them in sync when changing caching, HTML, or hosting.
- Verify with `python3 build.py`, `python3 test.py`, and a local Pages check (`wrangler pages dev dist`) before committing. A push to `main` auto-deploys via Cloudflare Pages.
