# Bloodlite launch film

**44.000 s · 1920×1080 · 60 fps · no voiceover · 14.3 MB** — the final slower re-cut (22 bars / 88 beats at 120 BPM) with a freshly composed 44 s score. Nothing has been posted.

## Deliverables

- **Film:** [`bloodlite-launch-1080p60.mp4`](bloodlite-launch-1080p60.mp4) — H.264 High / AAC-LC 48 kHz stereo, 2,640 frames, 44.000 s, faststart, 15,007,682 bytes.
- **Poster:** [`bloodlite-launch-poster.jpg`](bloodlite-launch-poster.jpg) — 43.25 s end-card frame, 1920×1080.
- **Captions:** [`bloodlite-launch-captions.srt`](bloodlite-launch-captions.srt) — 22 timed cue cards matching the full on-screen copy (also burned in).
- **Contact sheet:** [`bloodlite-launch-contact-sheet.jpg`](bloodlite-launch-contact-sheet.jpg) — 44 frames at 1 s intervals decoded from the final film.
- **Film source:** [`film/bloodlite.blood`](film/bloodlite.blood) — Bloodshot 0.1.2 / Blood 0.0.30; 2D kinetic type, real UI captures, architecture diagram, end card.
- **Soundtrack source:** [`audio/make_soundtrack.py`](audio/make_soundtrack.py) — deterministic synthesis-only 44 s score; regenerates the 24-bit WAV master, AAC delivery encode, MP3 preview and analysis PNG locally.
- **Film assets:** `assets/` — the 10 PNG captures/logo used by the film source.

## What it shows

- **0–5 s:** mark + “Open SQLite.” / “in your browser.”, then “Nothing leaves this tab.” with the real start screen.
- **5–11 s:** “1,000,000 rows.” with the real records table; “Opens in ~160 ms.”; “COUNT(*) in ~26 ms.”; “The whole app: ~2.5 MB gzipped.”
- **11–19 s:** Filter → Inspect → Join → Export, 2 s per real UI capture.
- **19–26 s:** “No backend. No account. No analytics.”; strict CSP panel with `connect-src 'none'`; “Works offline. after load.” with the “THIS DEVICE” diagram.
- **26–34 s:** “Refresh. Still here.”; Dark / Light / Auto; Desktop. Mobile.
- **34–40 s:** “Written in Blood.”; “Read-only by design.”; “Engine + SQL validation in Blood.” pipeline.
- **40–44 s:** end card with live URL, GitHub source, MIT, no upload/account/backend, and Made by MorrowoodStudio.

All product claims trace to repository sources: bundled 1M-row demo; `~160 ms` = 158.1 ms open (production spot sample n=5, 1 Jan 2027); `~26 ms` = 25.7 ms `COUNT(*)`; `~2.5 MB gzipped` = 2.48 MB gzipped / 6.09 MB raw.

## QA summary

- `bloodshot verify`: **CLEAN** — 2,640 frames, 0 findings.
- `bloodshot qa --check-audio --strict-small-patch --strict-peak --sync`: **passed** — 0 flash violations, 0 flash warnings; audio −16.04 LUFS / −2.17 dBTP, 0 clipped, 0 clicks; 44.000 s picture = 44.000 s audio (delta 0 ms); 10 cuts matched, median −9 ms, p90 24 ms, worst −25 ms.
- `--strict-health` with the 26 intentional static holds declared: **passed**, 0 warnings.
- Full decode clean (`ffmpeg -v error -xerror`).

## Rebuild

Requires [Bloodshot](https://github.com/anomalyco/bloodshot) `0.1.2` with its pinned Blood `0.0.30` toolchain (`./scripts/bloodshot setup`) on macOS arm64. Use Apple's clang ahead of Swift's toolchain clang:

```sh
git clone --branch dev https://github.com/anomalyco/bloodshot.git /tmp/bloodshot
cd /tmp/bloodshot && ./scripts/bloodshot setup
ln -s /Users/falakgala/bloodlite/launch-video/assets launch_assets
cp /Users/falakgala/bloodlite/launch-video/film/bloodlite.blood src/examples/flagship/bloodlite.blood

# regenerate the 44 s master, AAC file, preview and analysis PNG (ignored by git)
python3 /Users/falakgala/bloodlite/launch-video/audio/make_soundtrack.py --png

export PATH="/Library/Developer/CommandLineTools/usr/bin:$PATH"
./scripts/bloodshot verify bloodlite --json
./scripts/bloodshot render bloodlite /Users/falakgala/bloodlite/launch-video/bloodlite-launch-1080p60.mp4 \
  --preset print --audio-copy /Users/falakgala/bloodlite/launch-video/audio/bloodlite-launch-aac.m4a
./target/bloodlite --still /Users/falakgala/bloodlite/launch-video/bloodlite-launch-poster.jpg --at 43.25s
```

The source loads UI assets from `launch_assets/` relative to the Bloodshot checkout root. The 44 s film declares every hard cut in `Scene.cuts`; text/graphic entrances use cuts, Bloodshot reveals or layer fades so verification and flash QA stay clean.

## Suggested launch post (draft — not posted)

```text
SQLite viewer that runs entirely in your tab.

No upload. No backend. No account. Open a snapshot, browse 1,000,000 rows, run read-only SQL, export.

Bloodlite — built in Blood → WebAssembly.
Live: bloodlite.morrowoodstudio.dev

44s, sound on.
```

The earlier 26 s fast cut was removed during repository cleanup; it remains in git history.
