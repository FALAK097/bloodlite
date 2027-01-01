# Bloodlite Launch — Film, Poster, Soundtrack & Launch Copy

**Status:** final **44-second slower re-cut**, poster, captions, soundtrack and launch plan built on 1 January 2027 (re-edited from the initial 26 s cut after pacing feedback). **Nothing has been posted or published.** Owner approves gate G5 before posting.

**Product:** https://bloodlite.morrowoodstudio.dev · https://github.com/FALAK097/bloodlite (MIT)
**Read-only preview** · local-only SQLite viewer · built in Blood → WebAssembly.

## Watch / share

| Deliverable | File | Notes |
|---|---|---|
| **Launch film (44 s)** | [`bloodlite-launch-1080p60.mp4`](bloodlite-launch-1080p60.mp4) | **44.000 s · 1920×1080 · 60 fps CFR · H.264 High · AAC-LC 48 kHz stereo 256 kbps · 14.3 MB** · no voiceover · burned-in kinetic copy + freshly composed 44 s score |
| **Poster / thumbnail** | [`bloodlite-launch-poster.png`](bloodlite-launch-poster.png) · [`bloodlite-launch-poster.jpg`](bloodlite-launch-poster.jpg) | Lossless 43.25 s end-card frame and JPEG social variant |
| **Captions** | [`bloodlite-launch-captions.srt`](bloodlite-launch-captions.srt) | 22 timecoded cue cards matching the 44 s cut (full on-screen copy; copy is also burned in) |
| **Contact sheet** | [`bloodlite-launch-contact-sheet.jpg`](bloodlite-launch-contact-sheet.jpg) | 44 frames at 1 s intervals decoded from the final MP4 |
| **Plan / storyboard** | [`PLAN.md`](PLAN.md) | Audience, references, visual system, truth-in-copy table, initial 26 s storyboard, swarm roster, QA gates and final 44 s production record (§15) |
| **Social copy** | [`SOCIAL.md`](SOCIAL.md) | 7-post X thread, single-post variant, pinned reply, alt text, README block, LinkedIn / Show HN / r/sqlite drafts — **drafts only** |
| **Film source** | [`film/bloodlite.blood`](film/bloodlite.blood) + [`film/README.md`](film/README.md) | Complete Bloodshot film (Blood 0.0.30 / Bloodshot 0.1.2) with rebuild steps |
| **Soundtrack** | [`audio/bloodlite-launch.wav`](audio/bloodlite-launch.wav) · [`audio/AUDIO.md`](audio/AUDIO.md) · [`audio/make_soundtrack.py`](audio/make_soundtrack.py) | 44.000 s, 24-bit 48 kHz stereo master; AAC delivery copy [`bloodlite-launch-aac.m4a`](audio/bloodlite-launch-aac.m4a); preview MP3, analysis PNG, local stems (ignored by git) |
| **Real UI captures** | [`assets/`](assets/MANIFEST.md) + [`capture_ui.py`](capture_ui.py) | 25 validated PNG assets from local `dist/` offline-after-Ready (2× UI captures plus 1× logo renders), including `records_count_dark.png` showing `Exact count · 1,000,000 rows` |
| **QA evidence** | [`qa/README.md`](qa/README.md) + JSON reports + [`SHA256SUMS`](SHA256SUMS) | Bloodshot verify `CLEAN`; QA `passed: true` with `--check-audio --strict-small-patch --strict-peak --sync`, and `--strict-health` with declared holds; ffprobe report |
| **QA sign-off** | [`QA-REVIEW.md`](QA-REVIEW.md) | Independent review notes plus the 44 s re-cut addendum |
| **Earlier quick cut** | [`quickcut/bloodlite-launch-26s-quickcut.mp4`](quickcut/bloodlite-launch-26s-quickcut.mp4) | The initial 26 s faster cut archived for reference; superseded as the primary film |

## What the 44-second film says

- **Hook (0–5 s):** original stacked-pages mark, "Open SQLite." + "in your browser." (0–2.5 s), then "Nothing leaves this tab." with the real start screen (2.5–5 s).
- **1,000,000 rows + speed (5–11 s, 1.5 s each):** "1,000,000 rows." with the real records table; "Opens in ~160 ms."; "COUNT(*) in ~26 ms." with a SQL result 1000000; "The whole app: ~2.5 MB gzipped." with footnote `2.48 MB gzipped · 6.09 MB raw served`.
- **Workflow (11–19 s, light, 2 s per card):** real captures for Filter (`id = 1042 → 1 row`), Inspect (`View related record → Mira Shah`), Join (`Mira Shah · 2 · 3749`), Export (typed JSON / protected CSV / JSONL, 5,000 rows / 1 MiB cap).
- **Privacy (19–26 s, dark):** "No backend. No account. No analytics." landing one second apart; at 22 s the shipped strict CSP excerpt with `connect-src 'none'` highlighted (exact `_headers` directive order); at 24 s "Works offline. after load." with the `THIS DEVICE` file → Web Worker → Grid/SQL/Export diagram (`import-free engine module`, `0 bytes out`).
- **Persistence + themes (26–34 s, light):** "Refresh. Still here." with restored-state capture and on-device persistence copy; "Dark." (29 s) / "Light." (30 s) / "Auto." (31 s) with real screenshots; "Desktop. Mobile." (32.5 s) with the mobile grid.
- **Built in Blood (34–40 s, dark):** "Written in Blood."; "Read-only by design."; "Engine + SQL validation in Blood." with `viewer.blood → engine.wasm → Web Worker` nodes building through 37.5–38.5 s.
- **End card (40–44 s):** logo + "Bloodlite" + `READ-ONLY PREVIEW`; "A local SQLite viewer, written in Blood."; `bloodlite.morrowoodstudio.dev`; `SOURCE · MIT` + `github.com/FALAK097/bloodlite`; chips "No upload." "No account." "No backend."; "Made by MorrowoodStudio"; holds to 44 s.

Every claim is traced to a source in `PLAN.md §8`; the 44 s pacing changes and QA record are in `PLAN.md §15`.

## Measurements (production spot sample, n=5, 1 Jan 2027)

| Claim | Value | Source |
|---|---|---|
| Bundled 1,000,000-row demo open | ~160 ms (158.1 ms spot sample) | [benchmarks/launch-2027-01-01.md](../benchmarks/launch-2027-01-01.md) |
| `COUNT(*)` over 1,000,000 rows | ~26 ms (25.7 ms spot sample) | same |
| Whole app transfer | ~2.5 MB gzipped (2.48 MB gzipped · 6.09 MB raw) | same |
| Test database (local, not in repo) | `/Users/falakgala/Downloads/bloodlite-million-records.sqlite` — 82.58 MiB, 1,000,000 orders, integrity ok | local generator output |

## QA summary

- `verify`: **CLEAN** — 2,640 frames, 0 findings (0 contrast, 0 motion, 0 word collisions, 0 blur risks), peak 37 quads / 3 tris / 3 shader rects, min type 8.5 pt.
- `qa --video ... --check-audio --strict-small-patch --strict-peak --sync`: **`passed: true`** — 0 flash violations, 0 flash warnings, `strict_peak.passed: true` (raw cell peak 3 general / 3 saturated-red, at the limit of 3); audio −16.04 LUFS / −2.17 dBTP true peak, 0 clipped samples, 0 clicks; 2,112,000 audio frames = 44.000 s; picture/audio duration 44.000/44.000 s, delta 0.00 ms; 10 detected cuts matched: median −9.0 ms, p90 24.0 ms, worst −25.0 ms.
- 26 advisory frozen-span warnings in the default scan are intentional design holds (static proof beats and the 4.1 s end-card hold); they do not fail QA. Declaring those exact ranges with `--hold` passes `--strict-health` as well: `passed: true`, zero warnings (`qa/bloodshot-qa-strict-health.json`, holds in `qa/holds.txt`).
- `ffprobe`: 1920×1080, yuv420p BT.709 tv-range, 60/1 fps, 2,640 decoded frames, 44.000 s; AAC-LC 48 kHz stereo 256 kbps, 44.000 s; 15,007,682 bytes, 2.73 Mbps container (2.46 Mbps video).
- No external web requests at runtime; UI captures are from the local `dist/` build; no product source files were changed by launch-video work.

## Swarm / production roster

| Agent | Deliverable |
|---|---|
| Creative director / launch planner | `PLAN.md`, `SOCIAL.md`, truth-in-copy table, storyboard, production record |
| UI capture producer | `capture_ui.py`, 25 retina assets + `assets/MANIFEST.md` |
| Sound designer | `audio/make_soundtrack.py`, 44.000 s master WAV, preview, stems, analysis PNG, `audio/AUDIO.md` |
| Film builder (lead) | `film/bloodlite.blood`, 44 s re-cut, final H.264/AAC MP4, poster, SRT, contact sheet, verify/QA iteration, docs |
| Independent QA reviewer | `QA-REVIEW.md` (independent 26 s review, with 44 s re-cut addendum) |

## Build & reproduce

See [`film/README.md`](film/README.md) for Bloodshot build/render, [`audio/AUDIO.md`](audio/AUDIO.md) for soundtrack regeneration, and [`capture_ui.py`](capture_ui.py) for UI capture. The film is authored in Bloodshot (Blood language) and rendered with `--preset print` plus the AAC master via `--audio-copy`; the poster is the lossless Bloodshot still at 43.25 s. The earlier 26 s cut is archived under [`quickcut/`](quickcut/).

## Not done (by design)

- **Not posted** anywhere (X, LinkedIn, HN, Reddit, GitHub Releases). `SOCIAL.md` is draft copy for owner review.
- No product code/behavior changes in this launch-video work.
- Optional vertical (9:16) cut and custom voiceover were not produced; the primary 16:9 1080p60 44 s film and SRT captions are complete.
