# Bloodlite Launch Film — QA Review & Launch Sign-off

**Date:** 1 January 2027  
**Verdict:** **Ready to launch as-is** for the read-only Bloodlite preview. **No blockers, no major issues.** Nothing has been posted to social channels; the deliverables and source are committed to the repo.

## What was checked

- **Final file:** `bloodlite-launch-1080p60.mp4` — 26.000 s, 1920×1080, 60 fps CFR, H.264 High / yuv420p BT.709, AAC-LC 48 kHz stereo 256 kbps, 12,457,157 bytes, 3.83 Mbps. Full `ffmpeg -v error -xerror` decode clean; `ffprobe` reports 1,560 frames, 26.000 s video, 26.000 s audio.
- **Bloodshot verifier:** `verify_v10` / `qa/bloodshot-verify.json` — **CLEAN**, 1,560 frames, 0 findings (contrast, motion, padding, text overflow, collision, blur risks all 0). Peak drawing load 37 quads / 3 tris / 3 shader rects; smallest type 8.5 pt.
- **Bloodshot QA:** `qa/bloodshot-qa.json` — **passed: true** with `--check-audio --strict-small-patch --strict-peak --sync`: 0 flash violations, 0 flash warnings, raw cell peak 3 general / 3 red (at the limit of 3, `strict_peak.passed: true`), audio −16.04 LUFS / −2.10 dBTP / 0 clipped / 0 clicks, picture/audio delta 0.00 ms, 10 detected cuts matched with median −1.0 ms, p90 11.0 ms, worst −19.0 ms.
- **Intentional holds:** `qa/bloodshot-qa-strict-health.json` — with the 18 static-hold ranges in `qa/holds.txt` declared via `--hold`, `--strict-health` also returns **passed: true** with 0 warnings and 0 frozen spans.
- **Visual frame inspection:** decoded frames reviewed across every section and cut (0.3–25.2 s) plus the final poster and 26-frame contact sheet. Typography is crisp at 1080p, cards are real 2× captures, no clipping/overlap/cut-off copy, brand palette and original red stacked-pages mark are consistent, dark↔light shifts are clean, end card is complete and legible.
- **Truth-in-copy audit:** every on-screen claim checked against `README.md`, `FEATURES.md`, `benchmarks/launch-2027-01-01.md`, `_headers` and `icon.svg`:
  - 1,000,000-row bundled `records` demo; `~160 ms` = production spot sample 158.1 ms (n=5, 1 Jan 2027); `~26 ms` = COUNT(*) 25.7 ms (same sample); `~2.5 MB gzipped` with `2.48 MB gzipped · 6.09 MB raw served` — all match.
  - `id = 1042 → 1 row`, `View related record → Mira Shah`, `Mira Shah · 2 · 3749` match real captures and tests.
  - CSP panel directives match the shipped `_headers` policy exactly (including `connect-src 'none'`, `font-src 'none'`); `0 bytes out` and `THIS DEVICE` diagram match architecture (Web Worker, import-free engine module, no host imports, 384 MiB WASM cap, 8-page LRU cache).
  - Persistence copy is accurate (localStorage + IndexedDB, Close clears workspace/snapshot, theme remains); "Read-only by design" and preview limits are stated; no claim of editing, arbitrary SQLite, or independent audit.
  - `Written in Blood` / `Engine + SQL validation in Blood.` match `viewer.blood`, `chrome.blood`, `bsqlite` WASM ownership; no "zero JS" overclaim.
- **Copy/alt/social:** 7-post thread raw lengths 243/272/276/249/266/259/267 and single-post 272 all ≤280; mandatory measurement footnotes retained; alt text describes the final cut; test DB is 86,589,440 bytes (82.58 MiB, 1,000,000 orders) locally and not claimed to be in the repo. No posting occurred.
- **Hashes:** `SHA256SUMS` verifies for the video, poster, captions, contact sheet, film source, audio master/AAC/preview and QA JSONs.

## Blockers

None.

## Major issues

None.

## Minor notes / follow-ups (non-blocking)

1. **Frozen-span default warnings:** the default scan reports 18 static holds (proof beats and the 4-second end card). These are intentional and pass with the declared `holds.txt` ranges + `--strict-health`. Keep that note with the QA artifacts.
2. **Audio offbeat accents:** the score's generator cue sheet has offbeat chimes at 4.5/5.5/6.5 s and 11.25/11.75/12.25 s; picture cuts land on the strong beats/chord changes. This reads as short echoes, passes `--sync` cleanly and is documented in `PLAN.md §10` and `audio/AUDIO.md §7`. No change needed.
3. **Stills vs video:** `records_dark.png` / `records_count_dark.png` footer latency values are live capture measurements and vary slightly from run to run; not a problem for launch copy which quotes only the production spot sample medians.
4. **Optional extras not produced:** vertical 9:16 cut, spoken voiceover, and a GitHub Release asset bundle. The primary 16:9 1080p60 film, poster, SRT captions and launch copy are complete.
5. **Human listening pass:** the soundtrack was tuned by measurement (BS.1770 loudness, true peak, band balance, mono fold-down, stem balance, spectrogram/waveform review) and decoded QA passed; a quick owner headphone/laptop listen before posting is still recommended.

## Launch sign-off

Ship as the read-only Bloodlite preview launch asset. Post from the owner account only after a final human view/listen and social-account review; `SOCIAL.md` remains drafts until then.
