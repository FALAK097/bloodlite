# Bloodlite Launch — Social Copy (DRAFTS ONLY — DO NOT POST)

**Owner:** creative director · **Status:** final film, poster and captions built; post copy remains drafts for owner review at gate G5 · **Nothing here has been posted.**
**Companion:** [PLAN.md](PLAN.md) (§8 truth-in-copy table governs every claim below).
**Verified:** 1 Jan 2027 against README.md, FEATURES.md, STATUS.md, benchmarks/launch-2027-01-01.md, `_headers`, live headers, LICENSE (MIT), and the local test DB.

**Character counts (raw, including spaces):** thread posts 243 / 272 / 276 / 249 / 266 / 259 / 267 (all ≤ 280; X shortens URL counting, so raw counts are conservative). Single post: 272. Show HN title: 76. Recount after any edit.

**Media to attach:**
- `launch-video/bloodlite-launch-1080p60.mp4` — 44.000 s, 1920×1080, 60 fps, no voiceover, burned-in kinetic copy. (The earlier 26 s faster cut is archived in `launch-video/quickcut/` for reference.)
- `launch-video/bloodlite-launch-poster.png` (or `.jpg`) — end card, 43.25 s on the 44 s cut.
- Optional: `/Users/falakgala/Downloads/bloodlite-million-records.sqlite` (82.58 MiB, local only, **not in the repo**) — see §7.
- SRT captions: `launch-video/bloodlite-launch-captions.srt` (22 cue cards; the film also has burned-in on-screen copy).

---

## 1. Primary X launch thread (7 posts)

Post in order, same session. Post 1 carries the native video; don't put a link in post 1 beyond the plain domain (algorithm + autoplay). Attach the poster as a reply or in post 1 only if the uploader lets video + image coexist cleanly; otherwise video in post 1, poster in the pinned reply.

### Post 1 / 7 — hook (243 chars)

```
SQLite viewer that runs entirely in your tab.

No upload. No backend. No account. Open a snapshot, browse 1,000,000 rows, run read-only SQL, export.

Bloodlite — built in Blood → WebAssembly.
Live: bloodlite.morrowoodstudio.dev

44s, sound on.
```

**Attach:** native MP4 (`bloodlite-launch-1080p60.mp4`), poster/thumbnail if the uploader allows, captions/SRT if available. **Do not** add external link card (keep the video native).
**Alt text:** §4 (video / poster).

### Post 2 / 7 — local by architecture (272 chars)

```
Nothing leaves this tab.

connect-src 'none' in the shipped CSP. No backend, no analytics, no telemetry, no remote fonts or CDN.

The SQLite engine (bsqlite) compiles to WebAssembly and runs in a Web Worker on your device. After Ready, pull the network — it keeps working.
```

**Attach:** none, or a still of the CSP card / devtools network panel showing 0 post-ready requests (label "after Ready, network offline"). No invented screenshots.
**Note:** "Nothing leaves this tab" refers to your data and requests; the static app files are still served by Cloudflare Pages on a fresh visit (held in tension by "After Ready").

### Post 3 / 7 — measured numbers (276 chars)

```
Speed, measured (production spot sample, 5 fresh contexts, 1 Jan 2027):

~160 ms — open bundled 1M-row demo (158.1 ms)
~26 ms — COUNT(*) over 1,000,000 rows (25.7 ms)
2.48 MB gzipped — the whole app: engine + UI + demo

One host, medians. Source: github.com/FALAK097/bloodlite
```

**Attach:** none, or a simple still of the `1,000,000 rows` card from the film. If attaching a chart image made by hand, it must use the same numbers and say "spot sample, n=5".
**Note:** the footnote is mandatory — do not trim it out in a quote-post or screenshot crop. These are medians on one macOS arm64 host, production spot sample; not a universal guarantee.

### Post 4 / 7 — workflow (249 chars)

```
From row to answer:

Filter → id = 1042 → 1 row
Inspect → View related record → Mira Shah
Join → SQL workspace, read-only SELECT
Export → typed JSON, spreadsheet-protected CSV, JSONL

Plus schema map, exact Count rows and a Ctrl/⌘ K command palette.
```

**Attach:** optional 2-up still: filter result + related record, or the join result (`Mira Shah · 2 · 3749`). Use real captures only (the same assets as the film).
**Note:** "read-only SELECT" is deliberate — it's a restricted SELECT grammar, not arbitrary SQLite.

### Post 5 / 7 — persistence, theme, devices, read-only (266 chars)

```
Refresh. Still here.

Workspace and current snapshot restore from this browser's localStorage + IndexedDB. Close database clears both; only the theme preference stays.

Dark. Light. Auto. Desktop and mobile layouts.

Read-only by design: your file is never modified.
```

**Attach:** optional still of the light-theme grid (`ui-theme-light`) or the restored-state card.
**Note:** say "stored on this device" not "encrypted"/"synced" if asked.

### Post 6 / 7 — built in Blood + boundaries (259 chars)

```
Written in Blood.

The SQLite engine, SQL validation, typed serialization and UI chrome compile from Blood to WebAssembly. A thin JS host handles browser APIs.

Boundaries: read-only, restricted SELECT, 100 MiB cap, Chromium-tested, not independently audited.
```

**Attach:** optional still of the "Engine + SQL validation in Blood → WebAssembly" card.
**Note:** do not shorten to "all Blood / zero JavaScript". The thin JS host adapter is real and stated here.

### Post 7 / 7 — repo + ask (267 chars)

```
It's a feature-complete read-only preview, MIT-licensed.

Live → bloodlite.morrowoodstudio.dev
Source → github.com/FALAK097/bloodlite

Try it with synthetic or trusted snapshots. What should come next: larger files, broader read-only SQL, or cooperative query cancel?
```

**Attach:** none. **Then:** reply with §3 (pinned reply) and pin it.

---

## 2. Single-post variant (272 chars)

Use when only one post is wanted (no thread). Attach the MP4 + poster. No extra claims beyond §1.

```
Bloodlite: a local-only SQLite viewer that runs in your browser tab. Open a snapshot, filter, inspect, join, export. 1M-row demo opens in ~160 ms. No backend, no account, no upload (CSP connect-src 'none'). Built in Blood → WebAssembly. Live: bloodlite.morrowoodstudio.dev
```

**Note:** 272 chars raw; the URL counts as 23 on X, so it is comfortably under 280. The "~160 ms" is the production spot sample median (158.1 ms, n=5, 1 Jan 2027, bundled 1M-row demo) — if someone quotes it, give that context; don't present it as "any database".

---

## 3. Pinned reply (post after the thread, then pin)

```
Links & fine print:

Live → https://bloodlite.morrowoodstudio.dev
Source (MIT) → https://github.com/FALAK097/bloodlite
Written in Blood → https://blood-lang.org/

Read-only preview, Chromium-tested, not independently security audited. Use trusted synthetic snapshots. Read-only: no edits/writes. Restricted SELECT grammar (not arbitrary SQLite). Snapshots up to 100 MiB. Exports capped at 5,000 rows / 1 MiB.

The 1,000,000-row demo is bundled — no file needed to try it.
```

**Attach (optional):** poster (`bloodlite-launch-poster.png`) and/or a still of the end card. Do **not** attach the 82.58 MiB test DB unless the owner chooses (§7).

---

## 4. Alt text

Alt text is written against the locked shot list; re-check against the final poster/film frames at G4 and adjust wording if any element moves.

### Poster alt text (1920×1080 end card)

> Dark charcoal (#191919) end card for Bloodlite. At top centre, a red stacked-pages logo sits beside the white wordmark "Bloodlite" and a small red-bordered tag reading "READ-ONLY PREVIEW". Under it, the line "A local SQLite viewer, written in Blood." Above a red rule, the URL "bloodlite.morrowoodstudio.dev" and the source line "github.com/FALAK097/bloodlite" with a "SOURCE · MIT" chip. A row of three outlined chips reads "No upload." "No account." "No backend." At the bottom, a small credit line: "Made by MorrowoodStudio". A thin smoke-white border frames the card.

### Video alt text (44 s, 1920×1080, 60 fps, no voiceover)

> 44-second no-voiceover launch film on a black-charcoal and white editorial palette with Blood red accents. 0–5 s: the red stacked-pages mark lands, "Open SQLite." and "in your browser." appear, then "Nothing leaves this tab." beside the real dark start screen of the Bloodlite app. 5–11 s: the real records table appears beside large kinetic type "1,000,000 rows.", then "Opens in ~160 ms.", "COUNT(*) in ~26 ms." beside a SQL query return 1000000, and "The whole app: ~2.5 MB gzipped." with small source footnotes. 11–19 s: hard cut to a white section; four two-second cards: "Filter." with an id = 1042 filter returning 1 row; "Inspect." with the record inspector and "View related record → Mira Shah"; "Join." with a SQL join result "Mira Shah · 2 · 3749"; "Export." with typed JSON, protected CSV and JSONL. 19–26 s: cut to dark; "No backend." "No account." "No analytics." stack one second apart; a strict-CSP panel reproduces the shipped header directives with "connect-src 'none'" highlighted beside a "THIS DEVICE" diagram; "Works offline. after load." with the same diagram. 26–34 s: cut to white; "Refresh." then "Still here." with a restored-state orders-table screenshot; "Dark." "Light." "Auto." with real dark/light app screenshots; "Desktop. Mobile." with a phone-sized grid. 34–40 s: dark; "Written in Blood.", "Read-only by design.", then "Engine + SQL validation in Blood." with viewer.blood → engine.wasm → Web Worker nodes. 40–44 s: end card with logo, wordmark, "READ-ONLY PREVIEW", "A local SQLite viewer, written in Blood.", the live URL, the GitHub line, chips "No upload." "No account." "No backend.", and "Made by MorrowoodStudio"; holds to the end.

### Optional test-DB attachment alt text (if attached)

> Screenshot/readout of a local SQLite file named bloodlite-million-records.sqlite, 82.58 MiB, with an "orders" table of 1,000,000 rows. The file is a local test snapshot, not part of the repository.

---

## 5. GitHub / README launch block (already added to README.md; review before posting)

Add near the top of `README.md`, under the intro/links block. Paths are relative to repo root; only publish once the MP4 and poster exist in `launch-video/`.

```markdown
## Launch film

[![Bloodlite launch poster — end card](launch-video/bloodlite-launch-poster.png)](launch-video/bloodlite-launch-1080p60.mp4)

**44 s · 1080p60 · no voiceover · [watch the film (MP4)](launch-video/bloodlite-launch-1080p60.mp4)**

What it shows: the bundled **1,000,000-row** demo opening in **~160 ms**, `COUNT(*)` over 1,000,000 rows in **~26 ms**, and the whole app at **~2.5 MB gzipped** (production spot sample, 5 fresh contexts, 1 Jan 2027 — see [benchmarks/launch-2027-01-01.md](benchmarks/launch-2027-01-01.md)); filter → inspect → join → export; strict CSP (`connect-src 'none'`); local restore and dark/light/auto themes; and the Blood → WebAssembly engine running in a Web Worker.

Read-only preview · Chromium-tested · not independently security audited. Planning and post copy: [launch-video/PLAN.md](launch-video/PLAN.md) · [launch-video/SOCIAL.md](launch-video/SOCIAL.md).
```

**Release note (optional, short):** "Adds the 44 s Bloodlite launch film (1080p60, no voiceover), poster, production plan and launch copy. No product behavior changes." Attach `bloodlite-launch-1080p60.mp4`, poster and SRT to the release if creating one. Never commit the 82.58 MiB test DB.

---

## 6. Optional long-form drafts (clearly labeled; post at most after the X thread, staged 24–72 h apart)

### 6a. LinkedIn (draft, ~1,050 chars)

```
I built Bloodlite: a local-only SQLite viewer that runs in the browser tab.

Open a standalone SQLite snapshot (up to 100 MiB), browse a bundled 1,000,000-row demo, filter, inspect foreign keys, run read-only SQL joins, and export typed JSON, spreadsheet-protected CSV or JSONL. No backend, no account, no analytics, no upload — the shipped CSP sets connect-src 'none', and the SQLite engine runs as WebAssembly in a Web Worker on your device.

The engine and SQL validation are compiled from Blood to WebAssembly; a thin JavaScript host handles browser APIs. On a production spot sample (5 fresh contexts, 1 Jan 2027), the 1M-row demo opened in ~160 ms, COUNT(*) ran in ~26 ms, and the whole app transferred at ~2.5 MB gzipped.

It's a read-only preview: no edits or writes, a restricted SELECT grammar, Chromium-tested, not independently security audited. Use trusted synthetic snapshots.

Live: https://bloodlite.morrowoodstudio.dev
Source (MIT): https://github.com/FALAK097/bloodlite
44 s launch film: in the repo under launch-video/
```

**Attach:** video or poster.

### 6b. Show HN (draft)

**Title (76 chars):** `Show HN: Bloodlite – local-only SQLite viewer in the browser, built in Blood`

**Body / first comment:**

```
Hi HN — Bloodlite is a read-only SQLite viewer that runs entirely in the browser tab.

How it works: the SQLite engine (bsqlite) is compiled to WebAssembly via Blood and runs in a Web Worker on your machine. The viewer logic and SQL validation also compile from Blood to WebAssembly; a thin JS host adapter handles browser APIs (File.slice, workers, dialogs, clipboard, downloads). There is no application backend, account, analytics, telemetry, remote font or CDN, and the shipped CSP sets connect-src 'none'. After the app reaches Ready you can disconnect the network and keep working; a fresh visit still needs the static files.

Try it: https://bloodlite.morrowoodstudio.dev (choose "Explore Bookshop sample" — no file needed; bundled 1,000,000-row records table).
Source (MIT): https://github.com/FALAK097/bloodlite

Numbers from the 1 Jan 2027 production spot sample (5 fresh contexts, macOS arm64, Chromium, one network): bundled 1M-row demo open ~160 ms (158.1 ms), COUNT(*) over 1,000,000 rows ~26 ms (25.7 ms), whole app 2.48 MB gzipped / 6.09 MB raw including engine + UI + demo. Local benchmark runs differ; treat these as one-host medians.

Boundaries, since they matter for a database tool: read-only (no cell/schema edits or writes); restricted read-only SELECT grammar, not arbitrary SQLite (joins, one non-recursive CTE, IN subqueries, grouping, ordering, aggregates, window/JSON functions); snapshots up to 100 MiB; 100-row pages; exports capped at 5,000 rows / 1 MiB; session DB switcher entries beyond the current snapshot are memory-only; local persistence (localStorage + IndexedDB) is on-device and unencrypted until "Close database" or clearing site data; busy-worker cancellation relies on worker termination and misses the 250 ms target (~2 s); no service worker; tested on Chromium only; not independently security audited. It is a feature-complete preview — please use trusted synthetic snapshots.

A 26-second launch film (1080p60, no voiceover) and the production plan are in launch-video/. Happy to answer questions about the Blood → WASM setup, the CSP/offline checks, or what's next (larger files, broader read-only SQL, cooperative cancel).
```

**Rules:** post only from the owner's account; no "please upvote"; reply to substantive questions with §8-safe wording. HN strips some formatting; keep plain text.

### 6c. Reddit — r/sqlite (draft; read the subreddit rules and self-promotion policy first; disclose maker; do not cross-post to multiple subreddits in one day)

**Title:** `I built a local-only, read-only SQLite viewer that runs in the browser (no upload/backend) — looking for feedback`

**Body:**

```
Maker here. I made Bloodlite: a read-only SQLite viewer that runs in a browser tab.

What it does: open a standalone SQLite snapshot up to 100 MiB (a 103.6 MB file has been opened), browse a grid with filters/sorts/pages, get an exact filtered row count, inspect records and follow declared foreign keys with "View related record", run read-only SELECT queries with joins in a SQL workspace, view a schema map, and export typed JSON / spreadsheet-protected CSV / JSONL. There's a bundled Bookshop sample with a 1,000,000-row records table so you can try it without a file.

Privacy model: the SQLite engine is compiled to WebAssembly (via Blood) and runs in a Web Worker; no backend, account, analytics, or upload; the shipped CSP sets connect-src 'none'; after it's ready you can go offline and keep working. Workspace and the current snapshot persist locally in the browser (localStorage + IndexedDB) until you press Close database.

Limits I'd rather state up front: it's read-only (no writes/edits), it's a restricted read-only SELECT grammar rather than arbitrary SQLite, files are capped at 100 MiB, pages are 100 rows, exports cap at 5,000 rows / 1 MiB, and it's Chromium-tested (not independently security audited; please use trusted synthetic snapshots). Single-file snapshots only; no WAL/encrypted DBs.

Live demo: https://bloodlite.morrowoodstudio.dev
Source (MIT): https://github.com/FALAK097/bloodlite
44 s film: in the repo under launch-video/

The 1,000,000-row demo opens in ~160 ms and COUNT(*) over it in ~26 ms on a production spot sample (5 fresh contexts, one host, 1 Jan 2027) — footnoteing that because benchmark numbers are easy to overread. Curious what SQLite users here would need first: larger files, broader read-only SQL, or export beyond the 5,000-row cap.
```

**Rules:** no link-only post (body leads with context); no alt accounts; answer criticism about limits directly; remove the post if a moderator asks.

---

## 7. Optional test DB — local only

- **Path:** `/Users/falakgala/Downloads/bloodlite-million-records.sqlite`
- **Size:** 86,589,440 bytes = **82.58 MiB** (82.578 MiB; 86.59 MB decimal).
- **Contents verified read-only on 1 Jan 2027:** tables `customers` (10,000), `products` (2,000), `orders` (**1,000,000**), `files` (2,000), `wide_records` (300), `order_tags` (24,989), `sqlite_stat1`; 11 schema objects total.
- **Status:** local test artifact. **Not in the repository, not bundled with the app.** Under the 100 MiB snapshot cap.
- **Use:** optionally attach to the X thread or release as "test DB for the live app" — attach **as a file**, never commit to git. Suggested attachment post (only if the owner uploads it):

```
Test DB, if you want to poke at a bigger snapshot: bloodlite-million-records.sqlite (82.58 MiB, 1,000,000 rows in orders). Local test file, not in the repo — the bundled 1,000,000-row demo needs no file.
```

- **Do not** claim it opens in a specific time unless you measure that file in the app and record the run. The ~160 ms card is for the **bundled demo**, not this file.
- If not attached: omit entirely; the bundled demo already proves the 1,000,000-row claim.

---

## 8. Do-not-claim list (post and reply guardrails)

Never say, imply, or leave uncorrected:
- **"Fastest"**, "faster than X", "beats SQLite WASM / other viewers", or any competitor comparison — no verified head-to-head numbers exist. Do not mention Transfuse or other launch films.
- **"Opens any SQLite file in 160 ms"** or "instant". The sourced numbers are: bundled 1M-row demo open ~160 ms (158.1 ms), COUNT(*) over 1,000,000 rows ~26 ms (25.7 ms), on a production spot sample (5 fresh contexts, 1 Jan 2027, one host). Always keep "spot sample / median / bundled demo" context.
- **"~164 ms"** or **"26.7 ms"** as sourced figures — not in the sources (164.20 was a local startup P95; the spot sample is 158.1 / 25.7).
- **"All SQL"**, "full SQLite", "arbitrary SQL", "any query" — it's a restricted read-only SELECT grammar (some valid SQLite syntax is rejected; no comments, PRAGMA, EXPLAIN, UNION, writes).
- **"100% Blood"**, "zero JavaScript", "written entirely in Blood" — a thin JS host adapter remains (`host.js`, `worker.js`, `bridge.js`, `workspace.js`, `patcher.js`). Say: "engine + SQL validation + UI chrome in Blood → WebAssembly; thin JS host for browser APIs."
- **"Encrypted"**, "secure", "safe for sensitive/production databases", "audited", "hardened" — read-only and local-only are the claims; the preview has not been independently security audited and the README says to use trusted synthetic snapshots only.
- **"Nothing is stored"** — workspace + current snapshot persist locally in this browser profile (localStorage + IndexedDB) until Close database or clearing site data; not encrypted; no cross-device/tab sync. The theme preference stays after Close.
- **"Works offline"** unqualified / "offline-first" / "PWA" / "installable" — only **after Ready**; a fresh visit needs the network; no service worker or installable offline cache.
- **"No servers / never touches the network / no cloud"** — static files are served by Cloudflare Pages (no application backend, Workers, Functions, KV, D1, R2). Use "No backend. No account. No upload." "No cloud." is retired (see PLAN §3).
- **"Unlimited file size"**, "any size", "lazy-loads big DBs" — 100 MiB snapshot cap (103.6 MB file verified), full memory image under a 384 MiB WASM ceiling; no WAL, encrypted DBs or remote URLs.
- **"Export anything"** — typed JSON / CSV / JSONL exports are capped at 5,000 rows / 1 MiB (plus page TSV/JSONL/Markdown and selected-row exports). CSV is spreadsheet-protected but spreadsheet behaviour varies.
- **"Mac, Windows, Linux app"**, "native app", "iOS/Android app" — it's a browser app, Chromium-tested; no physical-mobile or cross-browser certification. Say "Desktop. Mobile." / "browser tab" only.
- **"Edits / writes / undo"** — read-only by design; no cell/schema editing, writes, transactions, or saving.
- **Blood-lang logo, droplet, or Transfuse visual identity** — none of these appear in film or posts; "Written in Blood" references Blood as lineage (blood-lang.org link only). No claim of official Blood-project endorsement.
- **"Automatic query cancel" / "cancels instantly"** — busy-worker cancellation relies on worker termination and misses the 250 ms target (~2 s); listed as post-launch work.
- **Test DB claims** — the 82.58 MiB file is local-only, not in the repo, not bundled; don't quote an open time for it without measuring. The 1,000,000-row demo is embedded in the app bundle, not a downloadable `.sqlite` file in the repo.
- **Invented versions, dates, pricing, or roadmap promises** — no "v1.0", "free forever", "coming next week"; roadmap items are "post-launch / exploring".

**Approved boundary sentence (reuse freely):** *"Read-only preview: no edits or writes, restricted SELECT grammar, snapshots up to 100 MiB, Chromium-tested, not independently security audited. Use trusted synthetic snapshots."*

---

## 9. Quick reply snippets (owner, sourced)

- **"Can it edit rows?"** → "No — read-only by design. No cell/schema edits, writes, transactions, or saving. The original file is opened as a memory copy and never modified."
- **"Is my data uploaded?"** → "No. The engine runs as WebAssembly in a Web Worker in your tab; no backend, account, analytics, or upload, and the shipped CSP sets connect-src 'none'. Your snapshot and workspace persist only in this browser profile until Close database or clearing site data."
- **"Does it work with my 5 GB database?"** → "Not yet — snapshots are capped at 100 MiB (a 103.6 MB file has been opened) and loaded as a full memory image. Lazy paging/larger files is post-launch work."
- **"Why is my complex query rejected?"** → "It's a restricted read-only SELECT grammar, not arbitrary SQLite: joins (INNER/LEFT), one non-recursive CTE, IN subqueries, grouping, ordering, selected aggregates, window and JSON functions. Comments, PRAGMA, EXPLAIN and UNION aren't supported."
- **"Is it audited / safe for my production DB?"** → "No independent security audit yet — it's a feature-complete preview, so please use trusted synthetic snapshots. Read-only means your original file isn't modified."
- **"What happens if a query hangs?"** → "Cancellation currently relies on terminating the worker and takes around 2 s (target is 250 ms); cooperative cancellation that preserves the session is tracked for post-launch."
- **"How is it built in Blood?"** → "SQLite engine (bsqlite) compiled to WebAssembly via Blood, plus viewer.blood (browse SQL, typed serialization, the full read-only SELECT validator) and chrome.blood (theme/help island), all running in the browser. A thin JS host adapter handles browser APIs; zero JavaScript isn't possible for a browser app."
- **"What are the numbers?"** → "Production spot sample, 5 fresh contexts, 1 Jan 2027, one macOS arm64 host: bundled 1M-row demo open 158.1 ms (shown as ~160 ms), COUNT(*) over 1,000,000 rows 25.7 ms (~26 ms), whole app 2.48 MB gzipped / 6.09 MB raw. Fresh Ready ~0.9 s median; local benchmark runs differ. Source: benchmarks/launch-2027-01-01.md."
