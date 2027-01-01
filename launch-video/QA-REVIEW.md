# Bloodlite Launch Film — Independent QA / Launch Editor Review

**Reviewer:** independent QA reviewer / launch editor (subagent)
**Date:** 1 January 2027
**Repo state reviewed:** `6bc65f4` (film, docs and assets committed to the repo; this `QA-REVIEW.md` is the independent review pass that replaces the earlier sign-off in the same path)
**Scope reviewed:** final film, poster/JPG, contact sheet, SRT captions, `README.md`, `PLAN.md` (incl. §8 truth table and §10 final production record), `SOCIAL.md`, `qa/*`, `film/bloodlite.blood` + `film/README.md`, `audio/AUDIO.md`, `assets/MANIFEST.md`, root `README.md` launch block, and product ground truth (`README.md`, `FEATURES.md`, `STATUS.md`, `benchmarks/launch-2027-01-01.md`, `_headers`, `icon.svg`, test DB).
**Method:** `ffprobe` / `ffmpeg -xerror` / `ebur128`; 34 frames extracted at the requested timestamps and inspected at full 1920×1080; source-string diff; SHA-256 verification; markdown link/asset existence check; social character counts; SQLite read-only queries on the local test DB; audio onset check against section beats.

> **44 s slower re-cut addendum (1 Jan 2027) — final launch cut.** After the independent review below, the owner judged the 26 s cut too fast paced. The film was re-edited to **44.000 s** (22 bars at 120 BPM, 2,640 frames) with longer holds, 2 s workflow cards, 1 s privacy lines, 1.5 s speed claims and a freshly composed 44 s score; the old 26 s cut is archived at `quickcut/bloodlite-launch-26s-quickcut.mp4`. The independent review below remains a valid audit of truth-in-copy, source provenance, product claims and craft; its duration/technical specifics now refer to the archived quick cut. **Final 44 s QA:** `verify` CLEAN (2,640 frames, 0 findings); `qa --check-audio --strict-small-patch --strict-peak --sync` passed with 0 flash violations/warnings and `strict_peak.passed: true`; audio −16.04 LUFS / −2.17 dBTP, 0 clipped/0 clicks, 2,112,000 frames, picture/audio 44.000/44.000 s delta 0.00 ms, sync 10 cuts median −9 ms / p90 24 ms / worst −25 ms; `--strict-health` passed with 26 declared holds (`qa/holds.txt`). Minor notes addressed in the re-cut: SRT updated with full copy for all 22 cues; CSP panel directives now in exact `_headers` order; "one deterministic Blood module per worker" changed to "one import-free Blood module per worker"; alt text corrected to `orders` restored screenshot; CSP now includes `font-src 'none'`; PLAN §15 records the 44 s timeline, pacing/audio changes, restored-capture swap and duplicate heading fix; quickcut archived. **Final verdict on the 44 s cut: READY TO LAUNCH — no blockers, no majors.** Only non-blocking notes: static-hold warnings without `--hold` (passes with declared holds), `Auto.` split card is a deliberate two-theme composite, and a human headphone/laptop listen is still recommended.


## Verdict

**READY TO LAUNCH WITH MINOR NOTES.** No blockers and no major issues found.

Every product claim on screen and in the social drafts is backed by the repository sources, the film is technically clean, the burn-in copy is legible and accurate, and the docs/hashes are internally consistent. The items below are polish and documentation-accuracy notes; none of them makes the film or the social copy misleading, and none requires a re-render before the owner approves gate G5.

**Nothing was posted or published.** `SOCIAL.md` is headed "DRAFTS ONLY — DO NOT POST"; no posting artifacts exist in the repo or docs. (I did not touch any file other than this one, and did not post anything.)

---

## Blockers

None.

---

## Major issues

None.

---

## Minor notes (fix if convenient; none block launch)

### Captions / SRT

1. **SRT cue 3 does not match the final on-screen copy** (`bloodlite-launch-captions.srt` lines 13–16 vs frame 3.8 s / `film/bloodlite.blood` lines 301–302). SRT says `gzip-embedded · unpacked locally · 100-row pages`; the film shows `gzip-embedded · unpacked locally` / `100-row pages · exact Count rows`.
2. **SRT omits several on-screen footnote/diagram lines** (not misleading, but not a complete mirror of burned-in copy):
   - Cue 4 (lines 18–22) drops `median bundled demo open` and wraps the source line in brackets.
   - Cue 6 (lines 30–35) drops `one static bundle · no backend`.
   - Cue 12 (lines 71–76) paraphrases the `THIS DEVICE` diagram as `Web Worker: bsqlite · Blood → WebAssembly` and omits `no backend · no analytics · no third-party scripts` and `0 bytes out`.
   - Cue 14 (lines 85–90) omits the `restored after reload` chip.
   - Cue 21 (lines 130–135) omits `one deterministic Blood module per worker`.
   Since captions are optional (copy is burned in) these are low impact; regenerating the SRT from the final source strings would make it exact.

### On-screen copy / truth-table precision

3. **`one deterministic Blood module per worker` (frame 21.9 s; `film/bloodlite.blood` line 780) is not sourced verbatim.** The "one module / one snapshot per worker" part is supported (`docs/ARCHITECTURE.md` line 45, `BLOOD-OWNERSHIP.md` line 13); "deterministic" is only documented for the bundled demo generator (`FEATURES.md` line 30, `SPEC.md` §8.1), not for a "Blood module". Not false, but it is the one on-screen phrase I could not trace one-to-one to a source sentence. A safer wording next time: `one Blood engine module per worker`.
4. **CSP panel directive order differs from the shipped header.** Every directive and value in the two panels is present and exact, but the film reorders them: `frame-ancestors 'none'; frame-src 'none';` and `object-src` last (`film/bloodlite.blood` lines 535–540) vs `_headers` order (`frame-src` before `frame-ancestors`; `object-src` before `base-uri`/`form-action`). CSP is order-independent so there is no semantic issue, but `PLAN.md` §12.1 (line 361) required exact order, `PLAN.md` §10 (line 457) says "all directives and values match the live header" (true), and the intended comparison artifact `assets/csp-headers.txt` was never produced (see item 11).
5. **`Engine + SQL validation in Blood.` (frames 21.4/21.9 s) is accurate under the repo's own framing** (`README.md` line 3 and lines 75–84: bsqlite compiled to WASM by Blood, viewer.blood/chrome.blood written in Blood), and the node sublabel `bsqlite · compiled by Blood` plus the long-form boundary text in `SOCIAL.md` line 101 keep it honest. Note only that a hostile reader could read the headline as "bsqlite is written in Blood"; `PLAN.md` T21 already flags this and the film's own sublabel is the correct nuance. No change needed.
6. **Light caption in `SOCIAL.md` video alt text says "restored-state records screenshot"** (§4, line 164) but the restored-state card at 15.0–17.0 s shows the **orders** table filtered `id = 1042` (frame 15.5 s, from `assets/orders_filter_dark.png`), not the `records` table. Poster alt text matches the poster exactly. Minor alt-text wording fix if the alt is published.
7. **`SOCIAL.md` line 11 says the poster is "end card, f1500 (25.000 s)"** — correct. Poster PNG is the 16-bit lossless still at 25.0 s; it matches the decoded MP4 frame 1500 at SSIM 0.988 / PSNR 41.6 dB (H.264/4:2:0 loss only). Good.

### Editorial / visual polish

8. **"Auto." split card reads slightly like a glitch at feed size** (frame 18.25 s, contact-sheet tile 18). The dark/light split cuts through the app chrome mid-word (`actions…`, `Colum…`), so at small size it can look like a half-rendered screenshot rather than a deliberate two-theme composite. It is documented in `PLAN.md` §6.5 B37 and the three `DARK / LIGHT / AUTO` chips clarify it, so it is not misleading — just the one composition I would redo if there were time (e.g. two whole cropped app cards side by side, or a clean red divider with both headers intact).
9. **Dark-beat secondary copy fades in from near-invisible.** At 12.8 s (0.3 s after the CSP cut) the three lines under the CSP panel (`strict policy on every static response` / `no backend · no analytics · no third-party scripts` / `SQLite file → memory copy → local Web Worker`) are mid-fade at very low contrast against `#191919`; they are fully legible by 13.4 s. `PLAN.md` §10 (line 458) only claims the *light-ground* copy appears immediately, so this is not a contradiction, just a short contrast dip worth removing with an opacity floor or an earlier start (similarly the `h2chip` at 1.9 s is a faint duplicate of the chip already shown inside the start-screen card).
10. **Heavy logo bloom in the 0.0–0.5 s sting** (frame 0.3 s): the blurred red glow is much softer than the crisp 1 px/red-rule system elsewhere. It looks intentional and QA reports 0 blur-strobe risk; purely a taste note.
11. **Audio offbeat accents are real but musical, not broken.** Measured onsets in the delivered MP4 audio confirm the documented sync: logo snap 0.080 s, 3.0 drop, 7/8/9/10 card ticks, 11.0/14.0 cuts, 15.0/19.0/21.0/22.0 section hits all land within 0–3 ms of the picture beat. The reactive chimes are deliberately offbeat (4.5/5.5/6.5 s on the perf cards; 11.25/11.75/12.25 s behind "No backend / No account / No analytics"), i.e. 250–500 ms after the copy lands. `PLAN.md` §10 line 460 documents this honestly. On a watch it reads as syncopated echo rather than lag, but if the owner wants tighter "visible cause" foley per `PLAN.md` §7, moving those accents onto 4.0/5.0/6.0 and 11.0/11.5/12.0 is the one audio change I would consider. Not a sync defect.

### Documentation / traceability

12. **Duplicate section number in `PLAN.md`:** `## 10. Bloodshot production pipeline` (line 316) and `## 10. Final production record` (line 440). Cross-references to "§10" are ambiguous between the pipeline and the record. Minor heading renumber.
13. **PLAN-only artifacts that were never produced** (not claimed as delivered in `README.md`, but referenced in `PLAN.md` §9/§11/§12, lines 307–308, 318, 323, 326, 338–341, 346–347, 361, 373, 380, 392): `assets/csp-headers.txt`, `assets/capture-manifest.json`, `assets/capture-log.md`, `audio/cue-sheet.json`, `audio/audio-qa.json`, `launch-video/frames/`, `launch-video/film/NOTICE`, and `launch-video/QA-REPORT.md` (this review is `QA-REVIEW.md`). The delivered QA evidence is `qa/bloodshot-verify.json`, `qa/bloodshot-qa.json`, `qa/bloodshot-qa-strict-health.json`, `qa/ffprobe.json`, `qa/holds.txt`. Consider a one-line "superseded by final delivery" note in §9/§12 or renaming this file's reference in PLAN.
14. **`PLAN.md` §10 line 457 "complete directive excerpt … all directives and values match the live header"** — values/directives all match; order differs (item 4). Suggest "all directives and values, regrouped for the panel layout" for precision.
15. **`PLAN.md` §6.5 B31 describes the restored capture as `records` filtered `id = 500000`, sidebar collapsed** (line 193), but the film uses `orders` filtered `id = 1042` (frame 15.5 s, `assets/orders_filter_dark.png`). `PLAN.md` §10 does not list this swap among deviations. The film is truthful (it is a real restored-state-style capture of the orders filter) and the on-screen copy only says "snapshot + workspace stay on this device"; add it to the §10 deviations list so the record is accurate.
16. **`README.md` line 20 calls all 25 assets "25 validated 2× PNG assets"**; `assets/MANIFEST.md` lines 39–40 correctly note `logo_transparent.png` and `logo_red_1024.png` are 1024×1024 @1× SVG-canvas renders, and `local_chip.png`/`read_only_badge.png`/`theme_toggle.png` are 2× element crops. The manifest itself is accurate; tighten the README phrase to "25 validated PNG assets (2× UI captures + logo renders)".
17. **`PLAN.md` §12.2 line 373 asks for a 52-frame 0.5 s contact sheet in `frames/`**; the delivered contact sheet is 26 frames at 1 s (`README.md` line 15, correctly described there). No 0.5 s sheet was archived. Not a film defect; the 1 s sheet misses the `Light.` beat (17.5 s) — see contact sheet row 4, which jumps 17 s `Dark.` → 18 s `Auto.`. A 0.5 s sheet or one extra tile would show all six proof beats.
18. **No on-screen cue sheet / NOTICE needed for fonts** because the film uses Bloodshot's built-in SF Pro / SF Mono faces and no third-party images, and the absence of a `NOTICE` only matters if the optional Octicons glyph had been used (it was not). Fine as delivered; noted only for the PLAN stale references.

---

## Truth-in-copy audit (verified facts with sources)

All on-screen authored strings were read from `film/bloodlite.blood` and matched to extracted frames.

| Claim (on screen / social) | Verified value | Evidence | Status |
|---|---|---|---|
| Bundled `1,000,000 rows.` `records` table | Bookshop demo contains a deterministic 1,000,000-row `records` table, gzip-embedded, unpacked locally; 100-row pages; exact Count rows | `FEATURES.md` line 30; `FEATURES.md` line 34; `FEATURES.md` line 53; frame 3.8 s shows `Exact count · 1,000,000 rows` in the real capture | **Verified** |
| `Opens in ~160 ms.` + `production spot sample · n=5 · 1 Jan 2027` + `median bundled demo open` | Post-fix production spot sample (5 fresh contexts, `e4c571f`): demo open 158.1 ms; one macOS arm64 host; probe reports the median of ordered samples | `benchmarks/launch-2027-01-01.md` lines 182–185; `launch-2027-01-01.json` line 1600; `launch_probe.py` line 59 (median) | **Verified**; footnote present on frame 4.5 s |
| `COUNT(*) in ~26 ms.` + `1,000,000 rows / production spot sample · n=5 / 1 Jan 2027` | 25.7 ms COUNT(*) over 1,000,000 rows, same spot sample | `benchmarks/launch-2027-01-01.md` lines 182–185 | **Verified**; footnote present on frame 5.5 s |
| `The whole app: ~2.5 MB gzipped.` + `engine + UI + 1,000,000-row demo` + `2.48 MB gzipped · 6.09 MB raw served` + `one static bundle · no backend` | Total `dist/` excl. `_headers`: 6,095,897 B raw / 2,476,383 B gzip; boot 4 files 6,093,115 B raw / 2,474,907 B gzip; production JS/CSS served Brotli | `benchmarks/launch-2027-01-01.md` lines 42–45, 176–185; `PLAN.md` line 64, T6 line 262 | **Verified**; footnote present on frame 6.4 s |
| `No backend.` `No account.` `No analytics.` + `no telemetry · no third-party scripts` | No application server/API/account/analytics/telemetry/remote font/CDN; Cloudflare Pages static hosting only, no Workers/Functions/KV/D1/R2 | Root `README.md` lines 44, 134; `FEATURES.md` line 16; `STATUS.md` line 38 | **Verified** |
| `connect-src 'none'` + shipped CSP panel + `strict policy on every static response` | `_headers` `/*` policy contains all 14 directives with exact values incl. `connect-src 'none'`; applies to all static responses | `_headers` lines 1–3; `film/bloodlite.blood` lines 535–540; frame 13.4 s | **Verified** (values exact; order regrouped — minor 4) |
| `Works offline. after load.` + `after Ready · zero post-ready requests` + `Disconnect the network. Keep filtering, SQL and exports.` | Offline after Ready continues full workflow; 0 non-blob post-ready requests in local and prod probes; fresh visit still needs network; no service worker | `FEATURES.md` lines 20, 102; `benchmarks/launch-2027-01-01.md` lines 110–116, 160–163; `README.md` line 30 | **Verified**; qualifier "after load / after Ready" present |
| `Filter.` `id = 1042 → 1 row` | Bookshop `orders`, filter `id equals 1042` → 1 row (1042, 17, 2499, NULL) | Root `README.md` lines 35–36; `assets/MANIFEST.md` line 23; frame 7.8 s | **Verified** |
| `Inspect.` `View related record → Mira Shah` | Customer 17 = Mira Shah via declared FK; Esc returns to exact cell | Root `README.md` line 37; `FEATURES.md` line 48; frame 8.8 s | **Verified** |
| `Join.` `Mira Shah · 2 · 3749` + `SQL workspace · read-only SELECT` | Fixed join returns `Mira Shah · 2 · 3749` and `Alex Chen · 1 · 750`; restricted read-only SELECT grammar | Root `README.md` line 38; `FEATURES.md` line 61; frame 9.8 s shows both rows | **Verified**; no "full SQL" wording |
| `Export.` `Typed JSON. Protected CSV.` `JSON Lines too · up to 5,000 rows / 1 MiB` `typed values preserved` | Lossless typed JSON + formula-protected CSV bounded to 5,000 rows / 1 MiB; JSON Lines exists | Root `README.md` line 48, 64; `FEATURES.md` lines 67–68; frame 10.8 s (export dialog) | **Verified** |
| `Refresh. Still here.` + `snapshot + workspace stay on this device` + `Close database clears both · theme-only remains` | Persistence in `localStorage` (`bloodlite.workspace`, `bloodlite.theme`) + IndexedDB `bloodlite-local`/`kv`/`snapshot`; Close clears workspace + snapshot, only theme remains; unencrypted, on-device | Root `README.md` line 46; `FEATURES.md` line 18; `benchmarks/launch-2027-01-01.md` lines 100–108, 131–138; frame 16.5 s | **Verified**; no "encrypted"/"synced"/"nothing stored" wording |
| `Dark.` `Light.` `Auto.` + `follows your OS preference · dark · light · auto` + `Blood dark default · #191919` | Dark default `#191919`/`#202020`; light `#FFFFFF`/`#FBFAF8`; auto follows OS; persisted `bloodlite.theme` | Root `README.md` line 31; `FEATURES.md` lines 18, 29, 75; frames 17.25/17.75/18.25 s | **Verified** |
| `Desktop. Mobile.` + `one app · responsive layout` + `Chromium-tested` | Responsive layout, mobile drawer/table picker, 375 px emulation tested; browser tests Chromium only | `FEATURES.md` lines 32, 76; `STATUS.md` line 32; frame 18.75 s | **Verified**; no native-app or all-browser claim |
| `Written in Blood.` + `viewer.blood + chrome.blood → WebAssembly` + `built with Blood · bsqlite engine` | `viewer.blood` → `engine.wasm`, `chrome.blood` → `chrome.wasm`; bsqlite.cabi compiled to WASM by Blood 0.0.26, no host imports, 6,144 pages (384 MiB); thin JS host adapter | Root `README.md` lines 71–84; `STATUS.md` lines 9–20; `BLOOD-OWNERSHIP.md`; frames 19.4/19.9 s | **Verified**; no "100% Blood"/"zero JS" claim |
| `Read-only by design.` + `no edits · no writes` + `original opened as a memory copy, never modified` | Read-only; no cell/schema edits, writes, transactions, saving; file read in 1 MiB slices into memory copy with reader-only flags | Root `README.md` lines 9, 47, 140; `FEATURES.md` lines 19, 96; frame 20.9 s | **Verified** |
| `Engine + SQL validation in Blood.` + `viewer.blood → engine.wasm → Web Worker` + node labels `SQL validator`, `bsqlite · compiled by Blood`, `8-page LRU cache` + `no host imports · 384 MiB WASM cap · read-only` + `one deterministic Blood module per worker` | viewer.blood holds closed-SELECT tokenizer/validator; engine pinned bsqlite compiled by Blood; worker.js 8-page LRU cache incl. SQL pages; 384 MiB cap; no host imports; one file per worker | Root `README.md` lines 81–84; `FEATURES.md` lines 84–87; `STATUS.md` line 18; `docs/ARCHITECTURE.md` lines 24, 45, 55; frames 21.4/21.9 s | **Verified**, except "deterministic" is not sourced (minor 3) |
| End card: `Bloodlite`, `READ-ONLY PREVIEW`, `A local SQLite viewer, written in Blood.`, `bloodlite.morrowoodstudio.dev`, `SOURCE · MIT`, `github.com/FALAK097/bloodlite`, `No upload.` `No account.` `No backend.`, `Made by MorrowoodStudio` | Repo `FALAK097/bloodlite`, MIT `LICENSE`, credit in start screen, live URL verified in launch probe | Root `README.md` lines 5, 7, 69; `LICENSE`; `benchmarks/launch-2027-01-01.md` lines 20–22; frames 22.9–25.5 s; poster PNG | **Verified** |
| Limits: 100 MiB snapshot cap, 384 MiB WASM cap, 5,000 rows / 1 MiB exports, Chromium-tested, restricted SELECT, not independently audited | As stated in product docs; 103.6 MB file verified; no different cap claimed anywhere in film/social | `FEATURES.md` lines 31, 61, 67, 99, 104; `STATUS.md` line 29; `SOCIAL.md` lines 103, 145, 228 | **Verified** |
| `SOCIAL.md` §7 test DB: 86,589,440 B = 82.58 MiB, orders 1,000,000, customers 10,000, products 2,000, files 2,000, wide_records 300, order_tags 24,989, 7 tables + 11 schema objects, integrity ok, local-only/not in repo | `ls` 86,589,440 B; `PRAGMA integrity_check` = ok; counts all match (orders 1,000,000; customers 10,000; products 2,000; files 2,000; wide_records 300; order_tags 24,989); 11 schema objects; file lives in `~/Downloads`, not in repo | `ls -l`, `sqlite3 -readonly`; `SOCIAL.md` lines 263–266 | **Verified**; no repo inclusion claim |

**Brand/palette checks:** original stacked-pages `icon.svg` mark (`#dc1f3a`) appears in film header, hook, end card, poster and start-screen capture; no Blood-lang logo, droplet or Transfuse identity on any inspected frame; palette is ink `#191919` / `#202020` / `#242424`, red `#dc1f3a` / `#ff4258`, smoke/white `#FBFAF8` / `#FFFFFF`, light ink `#2C2C2B` (`film/bloodlite.blood` lines 5–17). No mint/teal/green authored element was observed in the extracted frames or poster; UI captures use only the product's dark/red/smoke tokens. Wordmark spelled `Bloodlite` throughout; URLs exact.

**Not claimed / guardrails respected:** no "fastest", no competitor comparison, no "full SQLite"/"all SQL", no "100% Blood"/"zero JS", no "encrypted"/"audited", no "works offline" unqualified (always "after load"/"after Ready"), no "no cloud", no native-app claim, no invented version/pricing/roadmap promise. `SOCIAL.md` §8 do-not-claim list is consistent with the product docs.

---

## Social copy & README audit

- **Character counts (raw, Unicode code points incl. spaces, measured from the fenced blocks):** thread posts **243 / 272 / 276 / 249 / 266 / 259 / 267** — all ≤ 280 and exactly matching `SOCIAL.md` line 7. Single-post variant **272**. Show HN title **76**. Pinned reply 471, LinkedIn 443, HN body 881, Reddit body 465 (long-form, not subject to 280). No edits needed for length.
- **Required footnotes are present** in Post 3 (`production spot sample, 5 fresh contexts, 1 Jan 2027`, `One host, medians`, parenthetical 158.1 / 25.7) and in the single-post/README note (line 132 keeps the spot-sample context). Post 3's note "the footnote is mandatory" is honored.
- **Claim wording in posts:** Post 1 "SQLite viewer that runs entirely in your tab… Bloodlite — built in Blood → WebAssembly" — fine. Post 2 "Nothing leaves this tab", CSP, no backend/analytics/telemetry/remote fonts/CDN, engine in Web Worker, "After Ready, pull the network — it keeps working" — accurate with its own note on line 48. Post 4 workflow matches README Try-it steps, and line 79 correctly flags "restricted SELECT grammar". Post 5 persistence wording matches README line 46 exactly (localStorage + IndexedDB, Close clears both, theme stays; "stored on this device"). Post 6 "Written in Blood… compile from Blood to WebAssembly. A thin JS host handles browser APIs… 100 MiB cap, Chromium-tested, not independently audited" — accurate; only nuance is "compile from Blood" for the C-origin bsqlite engine, which is the repo's own phrasing ("compiled to WASM by Blood", README line 81) and is clarified in the HN/Reddit/pinned drafts. Post 7 MIT + live/source links + ask — accurate; "feature-complete read-only preview" matches STATUS/FEATURES. Pinned reply and long-form drafts state restricted SELECT, 100 MiB, 5,000 rows / 1 MiB, Chromium-only, not audited, trusted synthetic snapshots — all correct; HN body's extra caveats (cancellation ~2 s, no service worker, memory-only switcher, persistence unencrypted) match `STATUS.md` and `README.md` lines 145–147.
- **Alt text:** poster alt (line 160) matches the poster PNG element-for-element (dark charcoal `#191919`, top-centre logo + wordmark + red-bordered `READ-ONLY PREVIEW` tag, tagline, red rule, URL, `SOURCE · MIT` + GitHub line, three chips, credit, thin smoke-white frame). Video alt (line 164) matches the film beat-for-beat except the one wording slip noted in minor 6 (restored card shows `orders`, not `records`; and the 3–7 s SQL beat is an authored terminal-style panel, which the alt describes neutrally as "a SQL query return 1000000"). Recommended one-line edit to the alt text before publishing.
- **Markdown links:** all relative links in `SOCIAL.md`, `launch-video/README.md`, `PLAN.md`, `qa/README.md`, `film/README.md`, `audio/AUDIO.md`, `assets/MANIFEST.md` and root `README.md` (including the launch block's poster → MP4, MP4, poster, captions, benchmark, plan/social links) resolve to existing files. No broken relative links found.
- **Root README launch block:** renders correctly (linked poster image + watch/poster/captions line + 4-sentence description + boundaries/links); numbers and the spot-sample qualifier match the sources; matches the draft in `SOCIAL.md` §5 with the added captions link.
- **Typos/awkward phrasing:** none material. Minor wording nit: `README.md` launch block says "the bundled 1,000,000-row demo opening in ~160 ms"; consistent with the film/SOCIAL footnote, and the same sentence carries the spot-sample source. In `SOCIAL.md` line 132 "Recount after any edit" is fine. No broken markdown fences or tables observed.

---

## Technical / QA summary (measured on the delivered files)

**Film — `bloodlite-launch-1080p60.mp4`**
- `ffprobe`: 1920×1080, 60/1 fps CFR, 1,560 decoded frames, 26.000000 s; H.264 High, yuv420p, limited/tv range, BT.709 primaries/transfer/matrix; AAC-LC 48 kHz stereo 255,198 bps (≈256 kbps), 26.000000 s; container 26.000 s, **12,457,157 bytes**, **3,833,971 bps (3.83 Mbps)**.
- `moov` atom at byte 36 before `mdat` (byte 41,920) → faststart confirmed.
- `ffmpeg -v error -xerror -i … -f null -` decoding full video+audio: **exit 0, no errors**.
- Loudness (decoded film audio): integrated **−16.0 LUFS**, LRA 5.6 LU, true peak **−2.1 dBFS**; matches `qa/bloodshot-qa.json` (−16.04 LUFS, −2.10 dBTP, 0 clipped, 0 clicks) and `audio/AUDIO.md` (−16.00 LUFS script meter, −2.14 dBTP, target −15.5 ±0.5 / ≤ −1.5). Picture/audio duration delta 0.00 ms (`qa/bloodshot-qa.json` `video_audio`).
- Audio stream fidelity: decoded PCM SHA-256 of the MP4 audio equals decoded PCM of `audio/bloodlite-launch-aac.m4a` (`03cd9fc4…05e6`) → the film was muxed with the delivered AAC master, no re-encode/drift.
- Beat sync (measured onsets in film audio): 0.080 logo snap; 3.000 drop; 4/5/6/6.5; 7/8/9/10 card ticks within 2 ms; 11.000/14.000/15.000/19.000/21.000/22.000 cuts within 3 ms; 22.0 finale. `qa/bloodshot-qa.json` `sync`: 10/10 cuts matched, median −1.0 ms, p90 11.0 ms, worst −19.0 ms (frame 1050, 17.5 s).
- QA JSONs (current, hashed in `SHA256SUMS`): `bloodshot-verify.json` `clean: true`, 1,560 frames, 0 findings, 0 word collisions, 0 contrast failures, peak 37 quads / 3 tris / 3 shader rects, min font 8.5 pt; `bloodshot-qa.json` `passed: true`, 0 flash violations, 0 flash warnings, peak general/red flashes 3/s, `strict_peak.passed: true`, audio passed, sync passed, 18 advisory frozen spans (intentional holds); `bloodshot-qa-strict-health.json` `passed: true` with 0 frozen spans / 0 warnings when the 18 holds in `qa/holds.txt` are declared.
- **SHA256SUMS:** all 13 entries verified `OK` against the files on disk (`shasum -a 256 -c`), including the MP4, poster PNG/JPG, SRT, contact sheet, film source, WAV, AAC, MP3 and all four QA JSONs.

**Poster / contact sheet / captions**
- `bloodlite-launch-poster.png`: 1920×1080, 16-bit RGBA PNG, 1,635,217 B; matches final film frame 1500 (25.0 s) at SSIM 0.988 / PSNR 41.6 dB; complete end card, no clipped text. `bloodlite-launch-poster.jpg`: 1920×1080 JPEG, 141,108 B (well under 5 MB).
- `bloodlite-launch-contact-sheet.jpg`: 1940×1922 JPEG, 26 frames decoded from the final MP4 at 1 s intervals (`README.md` line 15 accurate). Shows all seven sections; as noted it skips the 17.5 s `Light.` beat because of 1 s sampling.
- `bloodlite-launch-captions.srt`: 22 cues, contiguous 0.000–26.000 s on the beat grid; text matches the film on cues 1–2, 7–11, 13, 15–20 and 22; mismatches/omissions on cues 3, 4, 6, 12, 14, 21 are listed in minors 1–2.

**Film source vs final binary**
- Every authored string in `film/bloodlite.blood` (lines 220–865) matches the extracted frames, including the §10 deviations (RollUp `1,000,000 rows.` at line 294; static workflow proof cards at lines 919–932; CSP panel lines 534–546; static light copy; fade/lift theme words lines 592, 603; offbeat audio in `audio/make_soundtrack.py`). `Scene.cuts` (line 1013) declares all 21 hard cuts at 1.5/3/4/5/6/7/8/9/10/11/12.5/14/15/17/17.5/18/18.5/19/20/21/22 s, matching the storyboard section cuts. Rebuild recipe in `film/README.md` matches the delivered files (Bloodshot 0.1.2 / Blood 0.0.30, `--preset print --audio-copy`). Static source can only be proven identical to the render by the supplied verify/QA reports and the string/frame match; I could not re-run Bloodshot from this environment.
- `PLAN.md` §10 production record (lines 440–467) accurately records bytes/durations/tool results and lists the six deliberate deviations; the only omissions are: CSP directive order (minor 4), restored capture state swap (minor 15), and "deterministic" module wording (minor 3).

**Audio / assets docs**
- `audio/AUDIO.md` hashes: WAV `d12d472e…86cb` and MP3 `8c34257b…4aa0` match files and `SHA256SUMS`; script hash `7736fabb…3f0` matches `audio/make_soundtrack.py`; WAV is 7,488,044 B, 24-bit PCM s24le, 48 kHz stereo, 26.000 s; AAC copy 835,926 B, 26.000 s, 255 kbps AAC-LC. Stems directory exists with 5 WAVs.
- `assets/`: 25 PNGs present, dimensions match `assets/MANIFEST.md` (2880×1800 desktop 2×, 780×1688 mobile 2×, documented crops, 1024×1024 logo renders, RGBA for `logo_transparent.png`). `capture_ui.py` present. No personal data observed in the UI captures used in the film (Bookshop synthetic data only: orders 1042, customer 17 Mira Shah, records 1,000,000).

---

## Editorial craft critique

**Strengths**
- **Clear thesis and cold-read clarity.** Muted, the film says exactly what it is within the first 1.5 s (mark → "Open SQLite." → "in your browser.") and repeats it on the end card. The 0–3 s hook is fast without being hyperactive.
- **Proof-led rhythm.** Every number lands with its evidence in the same beat: 1,000,000 rows with the real records grid, ~160 ms and ~26 ms with visible footnotes, ~2.5 MB with a single bar (honest, no fake component breakdown). The dark → light → dark → light → dark structure gives the 26 s a real shape, and the workflow montage (Filter/Inspect/Join/Export at 1 s each) is the strongest stretch: real product UI, one verb, one proof, readable in a feed.
- **Visual system holds.** Sharp 1 px frames, red rules, consistent 56 px left margin, mono footnotes, chapter counter top-right, smoke-on-ink and ink-on-white contrast. End card is clean, centered, complete by 24.5 s and holds for the poster frame; it is genuinely poster-worthy.
- **Sound design serves the picture without carrying meaning.** 120 BPM grid, clear section energy shifts (strip-down at 11.0, release at 15.0, build at 19.0, resolved finale at 22.0), documented loudness arc, no harshness, clean start/end, no voiceover needed.
- **Honesty.** Boundaries (read-only, restricted SELECT, 100 MiB / 384 MiB, Chromium-tested, not audited) are carried in the long-form copy and pinned reply, and the film's footnotes ("production spot sample · n=5 · 1 Jan 2027", "2.48 MB gzipped · 6.09 MB raw served") do more truth-telling than most launch films.

**Readability at 1080p and feed size**
- At 1080p everything is crisp and legible; headline statements and numbers read instantly at 50% size. Micro footnotes (10–11 pt = 20–22 px at 1080p, min 8.5 pt in the architecture diagram) are legible at 1:1 on desktop but will be small in a phone feed — acceptable because they are supplementary and the headline claim stands alone.
- The 0.5 s beats (`Desktop. Mobile.` at 18.5–19.0 and the architecture lockup at 21.0–22.0) read cold on entry + 12 frames: `Desktop. Mobile.` is large and clear; the three-node pipeline is simple enough. `Auto.` (18.0–18.5) is the busiest half-second.
- The 1.0 s workflow cards read comfortably; the 0.5 s light cards (Dark/Light/Auto) work because each is one word + one screenshot + one micro line.

**Top 3 concrete improvements if there were time (all nice-to-have)**
1. **Replace the Auto split screenshot with two whole cards** (dark and light) side by side or stacked, with a clean red divider — removes the only composition that looks like a rendering glitch (minor 8).
2. **Fix the SRT and video alt text to mirror the final film exactly** — regenerate the 22 cues from `film/bloodlite.blood` strings (cue 3 especially), and change "restored-state records screenshot" to "restored-state orders screenshot" in `SOCIAL.md` §4 (minors 1–2, 6). Zero re-render needed; this is the highest-value cleanup per minute.
3. **Tighten the reactive foley onto the visible cause, and lift the dark mid-fade copy** — move the perf accents from 4.5/5.5/6.5 s to 4.0/5.0/6.0 s and the privacy accents from 11.25/11.75/12.25 s to 11.0/11.5/12.0 s (or keep as deliberate syncopation and make it a little louder, since it currently reads as echo), and start the CSP support copy fade earlier / from a higher floor so 12.5–13.0 s never sits under 4.5:1 (minors 9–11).

**Must-fix vs nice-to-have**
- **Must-fix before launch:** none.
- **Should do before publishing the social thread (no video change):** fix `SOCIAL.md` video alt text ("records" → "orders" restored card); ensure the pinned reply / long-form copy (which already carry the boundaries) are actually included when posting; recount after any edit.
- **Nice-to-have (next iteration or if re-rendering anyway):** exact SRT; Auto composition; CSP panel order + "deterministic module" wording; audio accent timing; PLAN heading renumber and stale-artifact note.

---

## Suggested social follow-ups (drafts only — not posted)

1. **Quote-post 24–48 h after the thread, only if questions warrant:** a real still of the `records` exact count (`Exact count · 1,000,000 rows`) or the join result (`Mira Shah · 2 · 3749` and `Alex Chen · 1 · 750`), with the spot-sample footnote intact in the post text. No engagement bait, no "fastest" framing.
2. **Pin a short "limits" reply** if HN/Reddit threads get boundary questions: reuse the approved boundary sentence in `SOCIAL.md` line 299 (read-only, restricted SELECT, 100 MiB, Chromium-tested, not independently audited, trusted synthetic snapshots) and link `FEATURES.md` / `STATUS.md` rather than re-litigating numbers.
3. **If anyone quotes the speed numbers:** reply with the full footnote wording ("bundled 1M-row demo open 158.1 ms → ~160 ms; COUNT(*) over 1,000,000 rows 25.7 ms → ~26 ms; 2.48 MB gzipped / 6.09 MB raw; production spot sample, 5 fresh contexts, 1 Jan 2027, one macOS arm64 host") plus `benchmarks/launch-2027-01-01.md`; never drop the context.
4. **Test-DB offer:** keep `~/Downloads/bloodlite-million-records.sqlite` local; attach as a file only if the owner chooses, always with "local test file, not in the repo; the bundled 1,000,000-row demo needs no file" and never an open-time claim for that file.
5. **After the X thread is live (owner-only):** commit the README launch block if not already live, optionally add a GitHub Release with the MP4, poster and SRT attached (never the test DB), and verify the uploaded X video plays muted with burned-in copy and that the poster/thumbnail was set from `bloodlite-launch-poster.png`.
6. **Captions:** if the X uploader accepts SRT, upload after correcting cue 3 (and the cue 4/6/12/14/21 omissions) so platform captions match the burned-in text.

---

*Review completed from local files only (no network access used, no repo files other than this review modified, nothing committed, pushed or posted).*
