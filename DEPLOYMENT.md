# Deployment

**Production origin:** https://bloodlite.morrowoodstudio.dev  
**Cloudflare Pages origin:** https://bloodlite.pages.dev  
**GitHub repository:** https://github.com/FALAK097/bloodlite (branch `main`)

## Static artifact

The publishable site is `dist/`:

```text
dist/
  index.html        fingerprinted JS/CSS references, strict CSP
  _headers          CSP, referrer, framing, permissions and cache policy
  icon.svg
  assets/
    <hash>.css
    <hash>.js       Blood engine (gzip WASM), UI island, sample, worker source, host adapters
```

There is no runtime API, Functions, D1, KV, R2, server-side database or analytics. `dist/` is built locally or in CI with `bash bootstrap.sh` (Linux) or `bootstrap.sh`-equivalent steps, then committed so Cloudflare Pages can publish it without rebuilding the pre-alpha Blood toolchain on the Pages image (the Pages build image's older glibc cannot execute the pinned Debian 13 LLVM binaries).

## GitHub → Cloudflare Pages

The Cloudflare Pages project `bloodlite` is connected to `FALAK097/bloodlite` branch `main` with:

- Root directory: repository root
- Build command: `echo "Using prebuilt dist"` (no toolchain required; deploy committed `dist/`)
- Destination directory: `dist`
- Production branch: `main`
- Preview deployments: all branches

Every push to `main` triggers a GitHub-connected Pages build and production deploy. A Pages production deploy is available at `https://bloodlite.pages.dev`.

## Custom domain

`bloodlite.morrowoodstudio.dev` is a Cloudflare custom domain attached to the small Worker `bloodlite-edge` in [`deploy/edge`](deploy/edge). The Worker forwards requests to `https://bloodlite.pages.dev` preserving method, headers and body while removing the original `Host` header. For HTML it sets `Cache-Control: public, no-transform`, which prevents the Cloudflare zone proxy from injecting any Web Analytics beacon into the document (the strict CSP blocks such scripts anyway, and the live browser test confirms only the four app requests occur). This keeps the custom domain on the same GitHub-driven Pages artifact without storing any user data; all responses, headers and CSP come from the Pages deployment. Normal Cloudflare HTTP request metadata (such as IP address) is seen by Cloudflare as with any static host.

A Cloudflare API token with DNS edit permission can alternatively attach the custom domain directly to the Pages project and create the CNAME `bloodlite` → `bloodlite.pages.dev` in zone `morrowoodstudio.dev`.

## Headers verified on production

```
content-security-policy: default-src 'none'; script-src 'self' 'wasm-unsafe-eval'; worker-src blob:; style-src 'self'; img-src 'self'; font-src 'none'; connect-src 'none'; object-src 'none'; base-uri 'none'; form-action 'none'; frame-src 'none'; frame-ancestors 'none'; manifest-src 'none'; media-src 'none'
referrer-policy: no-referrer
x-content-type-options: nosniff
x-frame-options: DENY
permissions-policy: camera=(), microphone=(), geolocation=(), payment=(), usb=(), clipboard-read=()
cross-origin-opener-policy: same-origin
cross-origin-resource-policy: same-origin
x-dns-prefetch-control: off
cache-control: public, no-transform (document via edge proxy; prevents zone script injection), immutable for /assets/*
```

## Verify a deployment

```sh
# Headers and body (local resolver can bypass with a known Cloudflare edge IP)
curl -sS -I https://bloodlite.morrowoodstudio.dev/
curl -sS https://bloodlite.morrowoodstudio.dev/ | head

# Build digests must match dist/ files
sha256sum dist/index.html dist/_headers dist/assets/*

# Existing benchmark harness checks the deployed artifact hashes and headers
DEPLOYED_ORIGIN=https://bloodlite.morrowoodstudio.dev \
  RESULTS=benchmarks/runs/live bash benchmarks/run.sh deployed

# Local smoke
python3 serve.py   # http://127.0.0.1:8000
```

`benchmarks/README.md` documents the full deployed-hash/CSP/timing check. The app works after Ready with the network disconnected; a fresh visit needs the static files.

## Rollback

1. In Cloudflare Pages → project `bloodlite` → Deployments, roll back production to the previous verified deployment (or revert the offending commit and push to `main`; the GitHub integration rebuilds and publishes `dist/`).
2. Verify headers and asset hashes on `bloodlite.pages.dev` and `bloodlite.morrowoodstudio.dev`.
3. If a release may have mishandled data or exposed private bytes, replace `dist/index.html` with a static maintenance page, redeploy, and advise users to close already-open tabs. A deployment cannot forcibly update an open session.

## Privacy and security notes

- No database bytes, filenames, queries, searches or results are sent to Cloudflare or any other party; only the static HTML/CSS/JS/icon requests reach the origin.
- Do not enable Cloudflare Web Analytics, Browser Insights, script injection, HTML rewriting, preview builds from untrusted branches or automatic challenge injection on this origin.
- A Cloudflare account token used for deployment must stay outside `dist/` and the browser build.
- The current build processes only trusted synthetic snapshots pending independent security review. See [SECURITY.md](SECURITY.md) and [SPEC.md](SPEC.md) section 7.
