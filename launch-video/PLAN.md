# Bloodlite Launch Film — Production Plan

**Film:** `launch-video/bloodlite-launch-1080p60.mp4` (built; see §10 and [README.md](README.md))
**Studio:** Bloodshot 0.1.2 (Blood language), 2D graphics / kinetic type / UI cards / code-synthesized score
**Format:** 44.000 s final slower re-cut (initial plan was 26.000 s) · 1920×1080 · 60 fps CFR · H.264 + AAC · no voiceover
**Grid:** 120 BPM · 0.5 s/beat (30 frames) · 2.0 s/bar (120 frames) · 22 bars · 88 beats · 2,640 frames (f0–f2639) in the final 44 s cut (initial 26 s plan: 13 bars · 52 beats · 1,560 frames)
**Product:** https://bloodlite.morrowoodstudio.dev · https://github.com/FALAK097/bloodlite (MIT)
**Status:** Plan + copy lock + final 44 s slower re-cut built and committed to the repo. Nothing posted to social channels or published as a release. Owner must approve at gate G5. Final production record: §15.
**Companion doc:** [SOCIAL.md](SOCIAL.md) (post copy, alt text, pinned reply, do-not-claim list)

---

## 1. Goals, audience, success criteria

**Audience:** developers who keep `.sqlite` files around and want to look inside one without a desktop install, a server, or an upload. Secondary: WebAssembly / Blood-language watchers and privacy-minded tool people.

**Single takeaway (must land by 0:03, repeated by 0:26):** *Bloodlite is a local-only SQLite viewer that runs in the browser tab — open a snapshot, browse 1M rows fast, nothing is uploaded, zero cloud backend, built in Blood.*

**Success criteria**
1. A muted viewer understands the product from on-screen type alone: "SQLite viewer in the browser", "Nothing leaves this tab", "1,000,000 rows", "~160 ms", "~26 ms", "~2.5 MB gzipped".
2. Every claim on screen is backed by a row in the truth-in-copy table (§8) and a real UI capture or shipped-header proof.
3. Stops the scroll in the first 1.5 s: mark + "Open SQLite." + "Nothing leaves this tab." — no slow logo build, no pain narrative.
4. Feels like Bloodlite, not Transfuse: ink `#191919` + Blood red `#dc1f3a` + smoke-white, sharp 1px borders, compact monospace/editorial type, real product UI as the hero. No mint, no teal/green, no droplet, no 3D render, no stock footage.
5. Ships clean through Bloodshot `verify` + `qa` and the §9 gates; final 44.000 s slower re-cut at 1920×1080, 60 fps, around −16 LUFS, ≤ −1.5 dBTP.

**Non-goals:** voiceover, actor/B-roll, competitor comparisons or "we're faster than X" bars (no verified competitor numbers), native-app claims, feature-list completeness, pricing/roadmap promises, or posting anything during production.

---

## 2. Reference takeaways (Transfuse films by _skris)

| Reference | Borrow | Do **not** borrow |
|---|---|---|
| **Ref 1** — 21 s, 30 fps, mint/black/red. Rapid benefit statements, real UI cards with red bottom glow, big kinetic numbers, direct comparison bars, app-platform line, end card with wordmark / "Written in Blood." / GitHub. | 1–2 s beat cadence; UI card as hero; numbers big enough to read in one beat; full end card (name, tagline, URL, GitHub, credit); confident short declaratives; dev-credible footnotes. | Mint/green palette; copying the exact card/glow composition; comparison bars; 30 fps; competitor framing. Bloodlite gets its own **red bottom edge + 1px sharp border** treatment on ink. |
| **Ref 2** — 54.9 s, 24 fps, dark cinematic black/red. Pain → "Enough." → privacy → offline → UI proof → speed/features → end card with droplet logo + platform line. | The dark gravity for privacy and "Built in Blood" sections; short sentences with full stops; sustained, confident end card; red as the only chromatic event on ink. | 55 s length; negative pain opening (we open with the product and a benefit); 24 fps; droplet identity; "Mac, Windows and Linux" platform line (Bloodlite is a browser app, Chromium-tested — say "in your browser"); emotional voiceover cadence. |

**Net position:** Ref 1's velocity and proof density, Ref 2's dark-red backbone, in Bloodlite's own ink/red/white editorial system. No copycat imagery, no Transfuse name or assets anywhere in film or posts.

---

## 3. Creative thesis & concept

**Thesis:** *The tab is the boundary.* A thin smoke-white tab frame opens the film, becomes the border of every UI card, and closes the end card around the lockup. Everything inside the frame stays local; everything outside it is never touched. Red is the "live local" pulse: it marks the beat, the caret, the underline, the mark — never a strobe.

**Form:** a proof-led, beat-cut product film. Every claim lands with its evidence in the same 0.5–1.0 s beat: a number, a real UI state, or the shipped CSP header. Two "daylight" light-ground sections (7.0–11.0 workflow, 15.0–19.0 restore + themes) break the dark film into a rhythm — dark → light → dark → light → dark — so the end card lands as a return to ink.

**Tone:** precise, dry, confident. Short sentences. Full stops. No hype adjectives, no exclamation marks, no "fastest", no fear. Numbers carry the swagger; footnotes carry the honesty.

**Recurring motifs**
- **Tab frame:** 1 px smoke-white rectangle (12% opacity) that frames cards; at 0:24 it draws the end-card border.
- **Red rule:** 2 px `#dc1f3a` line under display statements, sweeps in 6–8 frames on the beat, carries the accent.
- **Caret:** a 2 px red caret appears in the hook (before the mark) and blinks once on the end-card credit line.
- **Product as hero:** real 2× UI captures, cropped to the app viewport, inside sharp-bordered ink cards. No invented UI, no redrawn chrome, no fake charts.
- **No 3D, no grain, no glass.** Flat deep-composited 2D with clean edges; the only glow is a controlled red bottom bloom under UI cards (≤10% opacity).

**Copy decisions / brief reconciliations (locked):**
| Brief / initial plan | Locked decision | Why |
|---|---|---|
| "1M demo open ~164 ms" | **`~160 ms`**, footnote `production spot sample · n=5 · 1 Jan 2027` | Source = 158.1 ms (post-fix spot sample). 164.20 ms is a local P95 startup figure, not demo open. 160 is the honest rounding of the source. |
| "~26.7 ms COUNT, ~26.2 ms lookup" | **`~26 ms`** for COUNT(*) with footnote; indexed lookup stays in notes only | Source spot sample = 25.7 ms COUNT(*), 25.4 ms indexed lookup. |
| End card "no cloud/account/upload" | **`No upload. No account. No backend.`** | Static files are served by a CDN; "No cloud" invites a pointless pedantic fight. "No backend / account / upload" is exactly true. |
| Comparison bars (Ref 1) | None | No verified competitor measurements. We compete on proof, not bars. |
| "Mac/Linux" platform line | **`Desktop. Mobile.`** and "in your browser" | Browser app, Chromium-tested; no native apps claimed. |
| "2.5 MB gzipped" | On screen **`~2.5 MB gzipped`**; footnote `2.48 MB gzipped · 6.09 MB raw` | Source = 2,476,383 B gzip / 6,095,897 B raw for all of `dist/`. |

---

## 4. Visual system

### 4.1 Palette (only these tokens; no green/teal/mint)

| Token | Hex | Use |
|---|---|---|
| Ink (dark ground) | `#191919` | Default ground, 0–7, 11–15, 19–26 s |
| Sidebar ink | `#202020` | UI card side regions / secondary panels |
| Panel ink | `#242424` | Code strips, chips, panel fills on dark |
| Blood red | `#dc1f3a` | Mark, rules, fills, large display accents on dark, borders; **red text on light** (4.88:1 on `#FFFFFF`) |
| Accent red | `#ff4258` | **Red text on dark** (5.17:1 on `#191919`, 4.56:1 on `#242424`); large decorative accents on light only (3.40:1 on white) |
| Smoke white | `#FBFAF8` | Primary display text on dark; light sidebar surface |
| White | `#FFFFFF` | Light ground, 7–11 and 15–19 s |
| Light ink | `#2C2C2B` | All body/display text on light (13.98:1 on `#FFFFFF`) |

**Contrast rules (measured):** `#dc1f3a` on `#191919` = 3.60:1 → large text / graphics only, never small red text on dark. `#ff4258` on `#191919` = 5.17:1 → use for *all* small red text on dark. On light, `#dc1f3a` = 4.88:1 (fine for text) and `#ff4258` = 3.40:1 (large/decorative only). Smoke white on ink = 16.85:1. Micro/footnote text on dark uses `#FBFAF8` at 72–80% opacity (≥ 10:1 effective); never grey-on-grey below 4.5:1.

### 4.2 Type treatment

- **Faces:** Display = locally installed tight grotesk (e.g. Inter Tight / SF Pro Display Bold / Helvetica Neue Bold — film-builder locks one, registers it locally in Bloodshot, records it in `launch-video/film/README.md`; never fetched remotely). Mono = **IBM Plex Mono** (the product's `--font`/`--mono` stack in `style.css`), registered locally if present, else the product's own fallback chain (SF Mono / Menlo). Font files are not redistributed unless their license permits; notices go in `launch-video/film/fonts/NOTICE`.
- **Sizes in Bloodshot layout points** (HD = 960×540 pt → 1920×1080 at 2×):
  - Display statement: 64–96 pt (= 128–192 px); 2-word punches ("Filter.", "Join.") 96–112 pt.
  - Hero number: 110–150 pt mono tabular (`~160 ms`, `~26 ms`, `1,000,000`, `~2.5 MB`).
  - Kicker: 10.5 pt mono uppercase, letter-spacing 0.08em, accent red (prefix chips like `01 / FILTER` may sit in a 1 px red-bordered chip).
  - Micro / footnote: 10–11 pt mono (20–22 px at 1080p), never smaller; ≥ 4.5:1 effective contrast.
  - URL on end card: 34 pt mono; GitHub line: 17 pt mono; wordmark: 46 pt display; tagline: 30 pt display over two lines.
- **Setting:** left-aligned on a single 48 pt left margin (96 px) for all statement cards; centered only for the mark sting (0.0–0.5) and end card (22.0–26.0). Numbers are tabular (mono); units (`ms`, `MB`, `gzipped`) sit on the same baseline, slightly smaller (70–80%) and in smoke white, with the numeral in accent red. No italics, no outlines, no drop shadows on type. Maximum **one display size + one mono detail + one micro** per beat.
- **Copy lock:** authored on-screen strings are exactly those in §6 (D = display, K = kicker, M = micro). UI text inside real captures is exempt. Any change propagates to §6 and the QA truth audit.

### 4.3 Motion language

- **Beat discipline:** copy lands on the beat (0.5 s grid), settles in 6–10 frames, then **holds still for at least 12 frames**. Statements use `TextReveal` (`RollUp` / `KerningSnap`); numbers use `Odometer`; rule sweeps 6–8 frames; UI cards enter on the beat with a 10–14 frame slide of 24–36 layout pt + 1 px border + red bottom edge, no bounce.
- **Card rhythm:** light workflow cards (1.0 s each): enter 0–0.15 s → hold → sub-swap on the mid-beat (dialog → result at 7.5/8.5/9.5/10.5 s) → exit on the next beat. Use vertical push/whip between cards (declare `Scene.whips` and `Scene.cuts`).
- **Numbers:** odometer accelerates into the lock (3.0–3.45 s → lock at 3.5 s); perf numbers (`~160 ms`, `~26 ms`, `~2.5 MB`) land as one piece on the beat with a 3-frame 4% scale settle; never count-up for time claims (counting implies measurement theatre).
- **Camera:** locked, 2D. Maximum 1.00→1.03 push across a 1.0 s hold. No parallax, no 3D, no shake.
- **Transitions:** hard cuts at section boundaries (7.0, 11.0, 15.0, 19.0, 22.0 s). **No white flash frames** at dark↔light cuts — straight cut, or a 4-frame red 2 px bar wipe. Inside dark sections, cuts on beat; inside light workflow, vertical card push. At 22.0 use a 4-frame red rule wipe on ink.
- **Render/color:** `CanvasSpec { deep: true }` and `--preset print` (H.264 CRF 14) to prevent banding on dark/red fields; no grain; controlled bloom under cards ≤ 10% opacity. Declare every hard cut in `Scene.cuts` and every push in `Scene.whips` so `--lint` stays CLEAN.

### 4.4 Layout, safe areas, legibility

- Frame: 1920×1080 px = 960×540 layout pt at 2×. Title-safe: 5% margins → 96 px (48 pt) left/right, 54 px (27 pt) top/bottom. All authored copy stays inside **1728×972 px** (864×486 pt). UI cards may bleed past the margin on the right/bottom edge, but no card text that matters sits outside safe area; keep the card's active region (status bar, result row, inspector name) inside safe area.
- Grid: 12 columns, 16 pt gutter, 48 pt side margins; cards anchored bottom-right of the text column for a consistent editorial asymmetry (copy left, proof right).
- Responsive/social crop: film is 16:9; X feed and GitHub show full 16:9. Keep all critical copy inside the central 16:9 safe area (no reliance on edges); minimum type 20 px as above.
- **Sound-off legibility:** every beat's meaning is in on-screen type; audio never carries required information.
- **Legibility gate for 0.5 s lockups** (14.5 architecture, 18.5 desktop/mobile): must be readable from a single still at entry + 12 frames; if not, use the documented fallback in §10 (shorten copy, enlarge type; the content is repeated in 21.0–22.0 and the workflow card).

---

> **Pacing update (1 Jan 2027, after first cut):** the initial 26 s cut tested as too fast paced for a first-time viewer. The final film was re-cut to **44.000 s** (22 bars at 120 BPM, 2,640 frames) with longer holds, two-second workflow cards, one-second privacy lines and 1.5–2 s speed claims, and a freshly composed 44 s score. Sections 5–14 below preserve the initial 26 s plan and truth/copy system; the final timings and production record are in **§15**.

## 5. Beat grid math

- 120 BPM → 1 beat = 0.5 s = **30 frames**; 1 bar = 4 beats = 2.0 s = **120 frames**; 13 bars = 52 beats = **26.000 s = 1,560 frames** (f0–f1559).
- Audio: 48 kHz stereo, 26.000 s = **1,248,000 samples/channel**.
- Section boundaries (frames): Hook f0 · Rows/speed f180 · Workflow f420 · Privacy f660 · Persistence f900 · Built in Blood f1140 · End card f1320 · End f1560.
- Grounds: dark 0–7.0 · **light** 7.0–11.0 · dark 11.0–15.0 · **light** 15.0–19.0 · dark 19.0–26.0. Only four dark↔light cuts (7.0, 11.0, 15.0, 19.0), 4.0 s apart.

---

## 6. Beat-by-beat storyboard (initial 26 s plan — superseded timings; final 44 s record in §15)

Legend: **D** display · **K** kicker · **M** micro/footnote · **UI** real product text inside captures (not authored copy). Copy in `backticks` is exact including case and punctuation. One row = one beat (0.5 s, 30 frames). Hold rows add no new copy unless stated.

### 6.1 Hook — 0.0–3.0 s · beats 1–6 · f0–f179 · dark `#191919`

**Arc:** mark → promise → promise → proof. No voiceover; sub impact at 0.0; the film starts on the beat.

| # | Time | Frames | Bar.Beat | Picture / shot / assets | On-screen copy (exact) | Audio cue |
|---|---|---|---|---|---|---|
| B1 | 0.00–0.50 | f0–f29 | 1.1 | Ink frame. 2 px red caret blinks at centre (f0–f8), then `brand-icon.svg` stacked-pages mark snaps in centre (f10, 6-frame settle, red `#dc1f3a`). | K (f12): `LOCAL SQLITE VIEWER` | Sub drop D1 + short noise transient + red ignite tick at 0.000. Sparse 16th hats start 0.25. |
| B2 | 0.50–1.00 | f30–f59 | 1.2 | Mark locks to top-left corner with wordmark `Bloodlite`; caret sweeps to left margin. | D: `Open SQLite.` ("Open" smoke, "SQLite." `#ff4258`) | Key-snap glass tick 2 kHz on 0.500. |
| B3 | 1.00–1.50 | f60–f89 | 1.3 | Red rule sweeps under `Open SQLite.` (f60–f68); tab-frame outline (1 px, 12% smoke) draws around the frame. | D holds `Open SQLite.` · M (f64): `in your browser.` | Airy whoosh + pluck D3 on 1.000. |
| B4 | 1.50–2.00 | f90–f119 | 1.4 | `Open SQLite.` rolls up/out; two-line statement lands on the downbeat, left margin; UI card not yet present. | D: `Nothing leaves` / `this tab.` ("this tab." `#ff4258`); K above: `BLOODLITE` | Soft kick + low D2 bass note on 1.500; half-time pulse establishes. |
| B5 | 2.00–2.50 | f120–f149 | 2.1 | Hold statement; red rule underlines `this tab.`; tab-frame outline pulses once (border 12%→22%→12%). | Hold. | Sub pulse; 16th hats thin out. |
| B6 | 2.50–3.00 | f150–f179 | 2.2 | Statement shrinks to a top-left tag; real start-screen card enters from right/bottom with 1 px border + red bottom edge. | D small tag: `Nothing leaves this tab.` · (card UI-01) | Swish + UI click on 2.500; short reverse-riser into 3.000. |

### 6.2 1,000,000 rows + speed proof — 3.0–7.0 s · beats 7–14 · f180–f419 · dark

**Arc:** four consecutive 1.0 s claims, each with its own footnote. No comparison bars.

| # | Time | Frames | Bar.Beat | Picture / shot / assets | On-screen copy (exact) | Audio cue |
|---|---|---|---|---|---|---|
| B7 | 3.00–3.50 | f180–f209 | 2.3 | Cut to `ui-records-dark@2x.png` as hero card (records table, 1,000,000 rows in status); big odometer rolls 0 → 1,000,000 and locks at 3.45 (f207). | K: `BUNDLED RECORDS TABLE` · D: `1,000,000` `rows.` · M: `gzip-embedded · unpacked locally · 100-row pages` | Kick pattern starts on 3.000; odometer ratchet 3.00–3.45; lock hit at 3.45. |
| B8 | 3.50–4.00 | f210–f239 | 2.4 | Hold `1,000,000 rows.` + records card; status bar region highlighted (red 2 px underline inside card). | Hold. | Hat fill; bass pulse. |
| B9 | 4.00–4.50 | f240–f269 | 3.1 | Card pushes left; `~160 ms` lands huge mono-tabular (`~160` `#ff4258`, `ms` smoke) with `Opens in` above on baseline. | K: `1,000,000-ROW DEMO` · D: `Opens in ~160 ms.` · M: `production spot sample · n=5 · 1 Jan 2027` | Lock hit + glass ping A4 on 4.000. |
| B10 | 4.50–5.00 | f270–f299 | 3.2 | Hold; thin red progress tick animates 0→full under the footnote as a decorative beat meter (not a timing bar). | Hold. | 16th hats; sub accent. |
| B11 | 5.00–5.50 | f300–f329 | 3.3 | Terminal strip (panel `#242424`, 1 px border) types/lands `SELECT COUNT(*) FROM records;` and mono result `1000000`; big `~26 ms` lands right. | K: `SQL WORKSPACE` · D: `COUNT(*) in ~26 ms.` · M: `1,000,000 rows · production spot sample · n=5 · 1 Jan 2027` | Double tick + sub accent on 5.000; key clicks 5.00–5.20. |
| B12 | 5.50–6.00 | f330–f359 | 3.4 | Hold; result `1000000` gets red underline; caret blinks once. | Hold. | Hats + bass; pre-chord breath. |
| B13 | 6.00–6.50 | f360–f389 | 4.1 | Card drops away; `~2.5 MB` huge, one small stacked bar beside it (single bar = whole app, no component breakdown). | K: `THE WHOLE APP` · D: `The whole app: ~2.5 MB gzipped.` · M: `engine + UI + 1M-row demo · 2.48 MB gzipped · 6.09 MB raw` | Chord stab Dm on 6.000; fuller kick. |
| B14 | 6.50–7.00 | f390–f419 | 4.2 | Hold on `~2.5 MB`; red rule sweep; tab-frame border tightens to 28% and hands off to the light cut. | Hold. | Snare roll / noise riser 6.50→7.00, cut dead on 7.000. |

### 6.3 Workflow — 7.0–11.0 s · beats 15–22 · f420–f659 · **light** `#FFFFFF` / `#FBFAF8`, text `#2C2C2B`, mid-beat sub-swap

**Arc:** four 1.0 s cards, one verb each, real UI states. Every card: verb + UI card (left/right split: copy left column, card right bleeding to edge) + one detail line + one micro line. Card enters on the beat; the UI sub-state swaps on the half-beat (dialog → result, inspector → relation). Red text on light = `#dc1f3a`.

| # | Time | Frames | Bar.Beat | Picture / shot / assets | On-screen copy (exact) | Audio cue |
|---|---|---|---|---|---|---|
| B15 | 7.00–7.50 | f420–f449 | 4.3 | Card enters: `ui-filter-dialog@2x.png` (orders · `id` · `equals` · `1042`). Kicker chip + verb left. | K: `01 / FILTER` · D: `Filter.` · (card UI-04) | Light-section drop: bright pluck D4 + UI click + swish on 7.000; hats 8ths; kick soft. |
| B16 | 7.50–8.00 | f450–f479 | 4.4 | Card content swaps on the half-beat to `ui-orders-filtered@2x.png` (1 row result); detail line lands. | D holds `Filter.` · Detail: `id = 1042 → 1 row` · M: `bound filter · exact Count rows` | Swish + tick on 7.500; pluck F4. |
| B17 | 8.00–8.50 | f480–f509 | 5.1 | Vertical push: `ui-inspector@2x.png` (customer 17 / Mira Shah, `View related record` visible). | K: `02 / INSPECT` · D: `Inspect.` · (card UI-06) | Pluck A4 + click/swish on 8.000. |
| B18 | 8.50–9.00 | f510–f539 | 5.2 | Card swaps to `ui-relation@2x.png` (related record resolved: Mira Shah); detail lands. | D holds `Inspect.` · Detail: `View related record → Mira Shah` · M: `foreign keys · typed fields · Escape returns to the cell` | Swish + tick on 8.500; pluck C5. |
| B19 | 9.00–9.50 | f540–f569 | 5.3 | Vertical push: `ui-sql-join@2x.png` (SQL workspace, join executed; results show `Mira Shah · 2 · 3749` and `Alex Chen · 1 · 750`). | K: `03 / JOIN` · D: `Join.` · (card UI-08) | Pluck D5 + click/swish on 9.000. |
| B20 | 9.50–10.00 | f570–f599 | 5.4 | Hold card; result row underline sweep; detail lands. | D holds `Join.` · Detail: `Mira Shah · 2 · 3749` · M: `SQL workspace · read-only SELECT · Ctrl/⌘ Enter` | Tick on 9.500; pluck F5 staccato. |
| B21 | 10.00–10.50 | f600–f629 | 6.1 | Vertical push: `ui-export@2x.png` (Export dialog, typed JSON / CSV / JSON Lines options). | K: `04 / EXPORT` · D: `Export.` · (card UI-09) | Pluck A5 + click/swish on 10.000. |
| B22 | 10.50–11.00 | f630–f659 | 6.2 | Detail lands; card + copy compress out as a 4-frame red 2 px bar wipe crosses the frame; hard cut to ink at 11.000. | D holds `Export.` · Detail: `Typed JSON. Protected CSV. JSONL.` · M: `up to 5,000 rows / 1 MiB per export · typed values` | Tick on 10.500; reverse-swell/riser 10.70→11.00; audio hard-drops to dry at 11.000. |

### 6.4 Privacy & local architecture — 11.0–15.0 s · beats 23–30 · f660–f899 · dark

**Arc:** three "No" lines in 1.0 s → hold → CSP proof → offline → Blood/WASM/Worker lockup. Music goes dry and minimal; space between hits.

| # | Time | Frames | Bar.Beat | Picture / shot / assets | On-screen copy (exact) | Audio cue |
|---|---|---|---|---|---|---|
| B23 | 11.00–11.50 | f660–f689 | 6.3 | Cut to ink. Line 1 slams from left, red strike-rule draws through the noun. | D: `No backend.` | Music cuts dry; dead-stop kick + short tape-stop on 11.000. |
| B24 | 11.50–12.00 | f690–f719 | 6.4 | Line 2 slams beneath; line 1 stays. | D: `No account.` | Dry rim hit on 11.500. |
| B25 | 12.00–12.50 | f720–f749 | 7.1 | Line 3 slams; all three stacked with a 2 px red vertical rule at left; micro under stack. | D: `No analytics.` · M: `no telemetry · no third-party scripts` | Dry muted kick on 12.000; sub drops out; quiet sustained low D. |
| B26 | 12.50–13.00 | f750–f779 | 7.2 | Stack clears; terminal panel (`#242424`) shows the real live header line (from `csp-headers.txt`), with `connect-src 'none'` isolated and scaled up huge in mono. | K: `SHIPPED HEADER · STRICT CSP` · D (mono): `connect-src 'none'` · strip: exact live `content-security-policy:` line with `connect-src 'none'` highlighted | Two-note terminal blip + data tick on 12.500; low pulse. |
| B27 | 13.00–13.50 | f780–f809 | 7.3 | Hold; highlight box locks around `connect-src 'none'`; red underline sweep; caret blink. | Hold. | Quiet tension; soft sub pulse on 13.000. |
| B28 | 13.50–14.00 | f810–f839 | 7.4 | Panel gives way to line with offline glyph (signal bars with slash, drawn 2D, red). | D: `Works offline after load.` | Clean power-down sweep + warm low fifth on 13.500. |
| B29 | 14.00–14.50 | f840–f869 | 8.1 | Hold; micro lands; small arrow loops between "after load" and a network-off chip. | Hold · M: `after Ready · zero post-ready requests` | Soft pulse; hats return quietly at 14.25. |
| B30 | 14.50–15.00 | f870–f899 | 8.2 | 0.5 s architecture lockup: three nodes in a row with arrows — `Blood` → `WebAssembly` → `Web Worker` — 2 px red connectors, mono node labels; tab frame outline completes around them. | D: `Blood → WebAssembly.` · Sub: `Runs in a Web Worker.` · M: `import-free engine module · no host imports` | 16th arpeggio riser 14.50→15.00, snaps off at 15.000. |

### 6.5 Local persistence, themes, devices — 15.0–19.0 s · beats 31–38 · f900–f1139 · **light**

**Arc:** restore proof (1.5 s) → three theme states on 0.5 s beats → desktop→mobile lockup.

| # | Time | Frames | Bar.Beat | Picture / shot / assets | On-screen copy (exact) | Audio cue |
|---|---|---|---|---|---|---|
| B31 | 15.00–15.50 | f900–f929 | 8.3 | Cut to light ground. UI card enters as empty 1 px frame, then fills with `ui-restored@2x.png` (records filtered `id = 500000`, sidebar collapsed, dark UI card on white ground) in 8 frames. | D: `Refresh.` | Warm pad + pluck motif returns on 15.000; UI click; soft kick. |
| B32 | 15.50–16.00 | f930–f959 | 8.4 | Second line lands in `#dc1f3a`; card settles (1.00→1.02 push); micro lands. | D: `Still here.` · M: `snapshot + workspace stored on this device · Close clears them` | Resolving chime (perfect fifth) + settle on 15.500. |
| B33 | 16.00–16.50 | f960–f989 | 9.1 | Hold both lines + restored card; slow push continues; tab frame breathes once. | Hold. | Pad sustains; hats 8ths. |
| B34 | 16.50–17.00 | f990–f1019 | 9.2 | Hold; small check mark draws in status-bar area of the card; micro remains. | Hold. | Soft pulse; short fill into 17.000. |
| B35 | 17.00–17.50 | f1020–f1049 | 9.3 | Card swaps to `ui-records-dark@2x.png`; theme control chip in card header is not redrawn — full real capture. | D: `Dark.` | Pluck D4 + UI click on 17.000. |
| B36 | 17.50–18.00 | f1050–f1079 | 9.4 | Card swaps to `ui-theme-light@2x.png` (light theme `#FFFFFF`/`#FBFAF8`, ink text). | D: `Light.` | Pluck F4 + UI click on 17.500. |
| B37 | 18.00–18.50 | f1080–f1109 | 10.1 | Split card: dark half + light half (both real captures) with three chip labels below — `DARK` / `LIGHT` / `AUTO` — `AUTO` filled red. | D: `Auto.` · M: `auto follows your OS` · chips: `DARK` `LIGHT` `AUTO` | Both plucks (D+F) + UI click on 18.000. |
| B38 | 18.50–19.00 | f1110–f1139 | 10.2 | 0.5 s device lockup: desktop card (UI-10 crop) contracts into a phone frame holding `ui-mobile-grid@2x.png`; red rule under line. | D: `Desktop. Mobile.` · M: `one app · responsive layout` | Whoosh + riser 18.50→19.00; cut to ink. |

### 6.6 Built in Blood — 19.0–22.0 s · beats 39–44 · f1140–f1319 · dark

**Arc:** lineage → boundary (read-only) → architecture. Anthemic but still flat 2D; no Blood-lang logo, no droplet.

| # | Time | Frames | Bar.Beat | Picture / shot / assets | On-screen copy (exact) | Audio cue |
|---|---|---|---|---|---|---|
| B39 | 19.00–19.50 | f1140–f1169 | 10.3 | Cut to ink. Big statement lands left; stack of three thin page-lines (echo of the icon geometry) draws behind in 8% smoke. | K: `BUILT IN BLOOD` · D: `Written in Blood.` | Big impact + Dm anthem pad + bass on 19.000; half-time kick. |
| B40 | 19.50–20.00 | f1170–f1199 | 10.4 | Hold; micro lands under red rule. | Hold · M: `viewer.blood + chrome.blood → WebAssembly` | Pad sustains; sub pulse. |
| B41 | 20.00–20.50 | f1200–f1229 | 11.1 | Statement rolls to second line; small read-only lock glyph (2D, 1 px stroke) sits right. | D: `Read-only by design.` | Muted thud + lock click on 20.000. |
| B42 | 20.50–21.00 | f1230–f1259 | 11.2 | Micro lands; tab frame outline closes to a solid 1 px border. | Hold · M: `no edits · no writes · original opened as a memory copy, never modified` | Pad sustains; short breath before build. |
| B43 | 21.00–21.50 | f1260–f1289 | 11.3 | Pipeline diagram builds node by node on 16th subdivisions within the beat: `bsqlite → engine.wasm` / `viewer.blood → SQL validator` / `Web Worker`. | K: `UNDER THE HOOD` · D: `Engine + SQL validation in Blood.` | Build arpeggio 16ths + rising filter from 21.000. |
| B44 | 21.50–22.00 | f1290–f1319 | 11.4 | Second display line lands red; node strip locks; micro lands. | D: `→ WebAssembly.` · Node strip: `bsqlite → engine.wasm` · `viewer.blood → SQL validator` · `Web Worker · 8-page LRU cache` · M: `no host imports · 384 MiB WASM cap` | Second riser + snare roll 21.50→22.00; cut dead on 22.000. |

### 6.7 End card — 22.0–26.0 s · beats 45–52 · f1320–f1559 · dark

**Arc:** lockup on the downbeat, tagline, URL, GitHub, proof chips, credit, hold. Complete by 24.5 s (f1470); final 1.5 s is a still hold with one breathing rule and a decaying audio tail.

| # | Time | Frames | Bar.Beat | Picture / shot / assets | On-screen copy (exact) | Audio cue |
|---|---|---|---|---|---|---|
| B45 | 22.00–22.50 | f1320–f1349 | 12.1 | Cut to ink; 4-frame red rule wipe clears. Mark `brand-icon.svg` + wordmark `Bloodlite` land centred (y ≈ 150 pt) with 1 px red-bordered chip at right of wordmark. | Wordmark: `Bloodlite` · Chip: `READ-ONLY PREVIEW` | Final impact + resolved Dm(add9) chord, full kick, air cymbal on 22.000. |
| B46 | 22.50–23.00 | f1350–f1379 | 12.2 | Tagline lands centred in two lines under lockup; red rule sweeps under it. | D: `A local SQLite viewer,` / `written in Blood.` | Warm swell; soft kick. |
| B47 | 23.00–23.50 | f1380–f1409 | 12.3 | URL lands big mono, centred; 2 px red underline sweeps left→right in 8 frames. | `bloodlite.morrowoodstudio.dev` | Two-note confirm (D–A) + soft tick on 23.000. |
| B48 | 23.50–24.00 | f1410–f1439 | 12.4 | Source line lands under URL, smaller mono, preceded by a small `SOURCE · MIT` chip (use `brand-gh.svg` only if its MIT notice is recorded in `launch-video/film/NOTICE`; otherwise no glyph). | `github.com/FALAK097/bloodlite` (chip `SOURCE · MIT`) | Single soft tick on 23.500. |
| B49 | 24.00–24.50 | f1440–f1469 | 13.1 | Three sharp chips land on one row: each 1 px border, panel fill, mono; tick marks draw. | `No upload.` `No account.` `No backend.` | Three-tick flam on the chips (24.000, 24.083, 24.167 — one gesture, ~6 frames). |
| B50 | 24.50–25.00 | f1470–f1499 | 13.2 | Credit line lands under chips; tab-frame border closes the whole card; caret blinks once after credit. | M: `Made by MorrowoodStudio` | Warm chord note + soft tick on 24.500. |
| B51 | 25.00–25.50 | f1500–f1529 | 13.3 | Final hold (poster frame f1500 here). Red rule under tagline breathes 60%→100%→60% once. No new copy. | Hold (all end-card copy). | Tail decay begins 25.000; no new events. |
| B52 | 25.50–26.00 | f1530–f1559 | 13.4 | Final hold to f1559. Picture ends on the complete card; no fade-to-black needed (or ≤4-frame dim of red bloom only). | Hold. | Tail reaches silence by 25.80; digitally silent 25.85–26.000 (no hiss). |

**End-card copy stack (final):**
- `Bloodlite` + `READ-ONLY PREVIEW`
- `A local SQLite viewer, written in Blood.`
- `bloodlite.morrowoodstudio.dev`
- `github.com/FALAK097/bloodlite` (`SOURCE · MIT`)
- `No upload. No account. No backend.`
- `Made by MorrowoodStudio`

---

## 7. Sound design brief (for sound-designer agent)

- **Grid & length:** 120 BPM, 13 bars, 26.000 s = 1,248,000 samples/channel @ 48 kHz stereo. Build from the same `bloodshot.BeatGrid.new(120.0)` / `audio.BeatGrid` idea; cues are cut times in §6, not estimates.
- **Key & palette:** D minor. Synthesized only (no samples requiring licenses): sub bass, tight dry kick, rim/hats, FM/glass plucks, odometer ratchet, UI clicks/swishes, terminal blips, power-down sweep, risers/impacts, warm pad, chime. **No room tone, no hiss bed** (silence stays silent); no orchestral trailer cliché; keep 300–3000 Hz clear for UI foley and snappy transients; stereo width moderate (mono-compatible; check stereo correlation).
- **Section energy:** 0–3 hook (sub impact, sparse groove) → 3–7 proof (kick + plucks + odometer + lock hits) → 7–11 light workflow (brightest, rising plucks D4–F4–A4–C5–D5–F5–A5 on the card and half-beat swaps) → 11–15 dry/minimal (dead-stop hits on the three "No"s, terminal blip, power-down, low sustain) → 15–19 warm return (pad + three theme plucks + device riser) → 19–22 anthem (impact, Dm pad, build arpeggio, two risers) → 22–26 resolved end card (final impact + Dm(add9), confirm notes, ticks, tail to silence).
- **Visible-cause rule:** every foley cue lands on its visible cause (card swap, chip land, caret, odometer lock). No sound for invisible events.
- **Master:** fixed-gain master (no single-pass dynamic loudnorm), target **−15.5 LUFS integrated ±0.5**, true peak **≤ −1.5 dBTP** (leave ≥ 0.4 dB AAC headroom under the −1 dBTP gate), zero clipped samples, DC < −60 dBFS, clean start (soft 2–5 ms attack or intentionally zero-start on the 0.000 impact — verify no `sof_chop`), tail to silence by 25.85 s (verify no `eof_chop`).
- **Deliverables (in `launch-video/audio/`):** `bloodlite-launch-master.wav` (48 kHz, 24-bit stereo, 26.000 s), `stems/music.wav`, `stems/foley.wav`, `stems/sub.wav`, `cue-sheet.json` (every cue: name, time_s, sample index, stem), `audio-qa.json` (raw `bloodshot qa --audio` output), `README.md` (BPM, key, target LUFS, build/rebuild command). The film muxes the master with `--audio-copy`; the audio is bounced once, from the continuous timeline.

---

## 8. Truth-in-copy: claims table (QA must audit every on-screen string and post against this)

**Sources:** `README.md` (R), `FEATURES.md` (F), `STATUS.md` (S), `benchmarks/launch-2027-01-01.md` (L, 1 Jan 2027), `benchmarks/launch-2027-01-01.json` (LJ), `benchmark.json` (B, commit 09b60b2), `_headers`, live headers at `bloodlite.morrowoodstudio.dev` (fetched 1 Jan 2027), `PRIVACY-REPORT.md`.

| # | Copy / claim (exact or paraphrase) | Where it appears | Source & value | Allowed wording | Guardrail / never say |
|---|---|---|---|---|---|
| T1 | Local-only SQLite viewer, read-only, in the browser | Hook, end card, all social | R L3, L9, L25, L33; F L7 | "local-only SQLite viewer", "in your browser", "read-only viewer" | Not a native app; not an editor; not "all SQLite features". |
| T2 | `Nothing leaves this tab.` | B4–B6, social #2 | R L34–36; F L16–19: no uploads/backend/API; local Worker; `connect-src 'none'`; local persistence is on-device only | "Nothing leaves this tab." / "No upload." | Don't say "nothing is stored" — snapshot + workspace persist in this browser profile until Close/clearing site data. Don't claim encrypted or synced. |
| T3 | `1,000,000 rows.` — bundled records table | B7–B8, social #1/#3 | R L44; F L30: bundled deterministic `records` table with 1,000,000 rows, gzip-embedded, unpacked locally | "1,000,000-row demo", "bundled `records` table" | Don't imply user databases have 1M rows or that a 1M-row file is bundled as a separate `.sqlite` (it is embedded in the app bundle). |
| T4 | `Opens in ~160 ms.` + M `production spot sample · n=5 · 1 Jan 2027` | B9–B10, social #3 | L L182–185: post-fix production spot sample (5 fresh contexts): demo open **158.1 ms**, Ready median 933.2 ms, transfer ~2.48 MB gzip. L L160–161: earlier probe demo open 113.8 ms; L L83–88: local launch probe demo open 113.20 ms. B: local open 88.4 ms (5 MiB snapshot, different build) | "~160 ms" **only** for opening the bundled 1,000,000-row demo on the production spot sample; always with the footnote or "median/spot sample" qualifier | Not "opens any database in 160 ms", not "~164 ms" (that was local startup P95), not "loads in 160 ms" for a fresh page visit (fresh Ready = ~0.9 s median). Never drop the footnote in social. |
| T5 | `COUNT(*) in ~26 ms.` + M `1,000,000 rows · production spot sample · n=5 · 1 Jan 2027` | B11–B12, social #3 | L L183–185: spot sample COUNT(*) **25.7 ms**, indexed lookup 25.4 ms over 1,000,000 rows. L L89/161: local 60.60 ms / prod probe 58.0 ms (different runs). B: lookup 45.35 ms | "~26 ms" with footnote; "COUNT(*) over 1,000,000 rows, production spot sample" | Not "all queries in 26 ms"; not "26.7 ms" as a sourced value. Notes only: indexed lookup ~26 ms (25.4 ms). |
| T6 | `The whole app: ~2.5 MB gzipped.` M `engine + UI + 1M-row demo · 2.48 MB gzipped · 6.09 MB raw` | B13–B14, social #3 | L L42–45: total `dist/` (excl. `_headers`) **6,095,897 B raw / 2,476,383 B gzip**; 4 boot files 6,093,115 raw / 2,474,907 gzip; JS alone 5,967,600 raw / 2,448,160 gzip; production JS/CSS return Brotli (L L176–185). B: raw 6,094,949 / gzip 2,476,268 | "~2.5 MB gzipped", "2.48 MB gzipped / 6.09 MB raw", "the whole static app, engine + UI + 1M-row demo included" | Not "2.5 MB download" as a hard guarantee on every host; not "2.5 MB uncompressed"; not "instant load". Fresh Ready spot = 933.2 ms median (L J: 892.8 ms median, n=10) — if used anywhere say "about a second to Ready, median". |
| T7 | Standalone snapshots up to 100 MiB | Not on screen (boundary/notes + social) | R L44; F L31: 100 MiB cap, verified opening a 103.6 MB file, 384 MiB WASM ceiling, 100 tables / 128 columns | "standalone SQLite snapshots up to 100 MiB" | Not "any size", not "any SQLite file" (WAL, encrypted, oversized refused), not "streams/lazy-loads". |
| T8 | `No backend.` `No account.` `No analytics.` M `no telemetry · no third-party scripts` | B23–B25, end card, social #2 | R L34: no application server, API, account, analytics, telemetry, remote font or CDN; R L124: Cloudflare Pages static hosting only, no Workers/Functions/KV/D1/R2; live headers show no injected analytics beacon | "No backend. No account. No analytics." | Don't say "no servers / no host / never touches the network" — static files are served by Cloudflare Pages; fresh visit needs network. Use "No backend." not "No cloud." |
| T9 | `connect-src 'none'` inside real CSP header | B26–B27, social #2 | `_headers`; live response header (1 Jan 2027): `content-security-policy: default-src 'none'; script-src 'self' 'wasm-unsafe-eval'; worker-src blob:; style-src 'self'; img-src 'self'; font-src 'none'; connect-src 'none'; …` | Exact header text; `connect-src 'none'` | Don't invent directives; the film's strip must match `csp-headers.txt` captured from live (QA diffs them). |
| T10 | `Works offline after load.` M `after Ready · zero post-ready requests` | B28–B29, social #2 | R L30; F L20: offline after Ready, full workflow continues; L L112–113 & L L160–161: 0 non-blob post-ready HTTP requests, prod offline-after-Ready count zero post-ready requests; F L102: no service worker / installable cache; fresh visit needs network | "Works offline after load." / "after Ready" | Not "works offline" on first visit, not "PWA", not "installable", not "offline-first". |
| T11 | `Blood → WebAssembly.` `Runs in a Web Worker.` M `import-free engine module · no host imports` | B30, social #6 | R L34: database runs in a browser Web Worker as an import-free Blood WASM module; R L71–74: `bsqlite.cabi` compiled to WASM by Blood 0.0.26, no host imports, 6,144 pages (384 MiB); `viewer.blood → engine.wasm`; `chrome.blood → chrome.wasm`; thin JS host | "Blood → WebAssembly", "runs in a Web Worker", "engine is import-free" | **Never "100% Blood / zero JavaScript"** — a thin JS host adapter remains (`host.js`, `worker.js`, `bridge.js`, `workspace.js`, `patcher.js`). No Blood-lang logo; "Written in Blood" is lineage only. |
| T12 | `Filter.` `id = 1042 → 1 row` | B15–B16, social #4 | R L25–28 (Try it): orders → Filter → `id` equals `1042` → 1 row; `ui-orders-filtered@2x.png` proof | "id = 1042 → 1 row" | Only with the Bookshop sample; not a general performance claim. |
| T13 | `Inspect.` `View related record → Mira Shah` | B17–B18, social #4 | R L27, L52; F L48: inspector resolves declared FK → customer 17 Mira Shah | "View related record → Mira Shah" | Not "edit related record" (read-only). |
| T14 | `Join.` `Mira Shah · 2 · 3749` | B19–B20, social #4 | R L28: fixed join shows `Mira Shah · 2 · 3749` and `Alex Chen · 1 · 750`; F L61: restricted read-only SELECT dialect with joins (INNER/LEFT up to 4), one non-recursive CTE, `IN` subqueries, grouping, ordering, selected aggregates, window/JSON functions | "Join.", "SQL workspace", "read-only SELECT" | **Never "full SQLite SQL", "all SQL", "arbitrary SQL"**; restricted grammar is a shown boundary in social #6. |
| T15 | `Export.` `Typed JSON. Protected CSV. JSONL.` M `up to 5,000 rows / 1 MiB per export · typed values` | B21–B22, social #4 | R L38, L54; F L67–69: lossless typed JSON, spreadsheet-protected CSV (formula-like text prefixed with `'`), JSON Lines, bounded to 5,000 rows / 1 MiB; selected-rows export to CSV/TSV/JSON/JSONL | "Typed JSON. Protected CSV. JSONL.", "up to 5,000 rows / 1 MiB per export" | Not "export any size", not "CSV is safe for every spreadsheet" (F: spreadsheet behaviour varies). |
| T16 | `Refresh.` `Still here.` M `snapshot + workspace stored on this device · Close clears them` | B31–B34, social #5 | R L36, L45; F L18, L28: localStorage `bloodlite.workspace` + IndexedDB `bloodlite-local` snapshot restore on refresh/reopen; Close clears workspace + snapshot (theme remains). L L100–108: restore verified both themes, 139.02/110.80 ms wall; L L133–137: after Close only theme remains | "Refresh. Still here.", "stored on this device", "Close clears them" | Not "encrypted", not "backed up", not "syncs across devices/tabs", not "never stored". Session DB switcher entries beyond current snapshot are memory-only. |
| T17 | `Dark.` `Light.` `Auto.` M `auto follows your OS` | B35–B37, social #5 | R L21, L47; F L29, L75: dark default `#191919`/`#202020`; light `#FFFFFF`/`#FBFAF8`; header auto follows OS preference; persisted in `bloodlite.theme` | "Dark. Light. Auto." | Only these three; no green/teal. |
| T18 | `Desktop. Mobile.` M `one app · responsive layout` | B38, social #5 | R L55; F L76: responsive layout, mobile drawer, mobile table picker, 375 px emulation tested; physical-mobile + cross-browser testing pending; Chromium-tested only | "Desktop. Mobile.", "responsive layout", "Chromium-tested" | Not native iOS/Android/desktop apps; not "Mac, Windows and Linux"; not "works in every browser". |
| T19 | `Written in Blood.` / end-card tagline `A local SQLite viewer, written in Blood.` | B39–B40, B46, end card, social #6 | R L3, L65–76; STATUS L9–17: Rust-free Blood ownership (viewer.blood, chrome.blood) + pinned `bsqlite` compiled by Blood 0.0.26 + JS host adapter | "Written in Blood." as lineage; "built in Blood → WebAssembly" | No Blood-lang logo, no implication of official Blood project endorsement; not "Rust" (irrelevant) and not "zero JS". |
| T20 | `Read-only by design.` M `no edits · no writes · original opened as a memory copy, never modified` | B41–B42, end card chip, social #5 | R L9, L37, L130; F L19, L96: read-only; no cell/schema editing, writes, transactions; file read in 1 MiB slices into a memory snapshot with reader-only flags; original never written | "Read-only by design.", "your file is never modified" | Not "safe for untrusted/sensitive databases" (R L9: experimental preview, use trusted synthetic snapshots only); not "encrypted"; not "security audited" (not independently audited). |
| T21 | `Engine + SQL validation in Blood.` `→ WebAssembly.` node strip `bsqlite → engine.wasm`, `viewer.blood → SQL validator`, `Web Worker · 8-page LRU cache` M `no host imports · 384 MiB WASM cap` | B43–B44, social #6 | R L71–74; F L84–87; S L9–20: viewer.blood → engine.wasm holds header validation, SQL builder, typed serialization, closed SELECT tokenizer/validator/reconstructor/plan check; engine is pinned `anomalyco/blood` `bsqlite.cabi` built by Blood 0.0.26, Binaryen `-Oz`, 6,144 pages (384 MiB), no host imports; worker.js 8-page LRU incl. SQL pages | As written; "SQL validator in Blood → WebAssembly" | Don't say bsqlite's C source is written from scratch in Blood (it's the pinned bsqlite engine compiled via Blood to WASM) — say "engine compiled to WebAssembly via Blood" in long-form copy. |
| T22 | End card URL / repo / credit / license | B45–B52, social #7 | Repo name `FALAK097/bloodlite`, LICENSE MIT, live URL verified HTTP 200 on 1 Jan 2027, `Made by MorrowoodStudio` credit in start screen (R L47, L59) | Exact URLs; "MIT-licensed"; "Made by MorrowoodStudio" | Don't invent a version number or pricing; "read-only preview" is accurate (R L9, L63). |
| T23 | "Public preview / feature-complete preview / not independently audited" | End-card chip `READ-ONLY PREVIEW`; social #6/#7 & pinned reply | R L9, L63; S L3, L40; F L5 | "read-only preview", "Chromium-tested", "not independently security audited" | Must appear in long-form posts (thread #6 or pinned reply); not in the 26 s film except the chip. |

**Numbers explicitly not used on screen:** 164 ms (local startup P95), 161.55 / 88.4 / 45.35 ms (prior `benchmark.json` commit, different run), 113–114 ms (other demo-open runs — superseded by the later spot sample), FCP figures, memory figures. Notes only.

---

## 9. Asset manifest (`launch-video/assets/`) — initial plan; final delivered list is in [README.md](README.md) and §15

All UI captures: **real product only**, Chromium (Playwright Chromium 160), fresh profile, synthetic Bookshop/records data only, `deviceScaleFactor: 2`, PNG (lossless, sRGB), no OS/browser chrome, no extensions, no devtools. Desktop viewport 1440×900 CSS → **2880×1800 px**; mobile 390×844 CSS → **780×1688 px**. Prefer the live production origin (current `dist/`); if using loopback `dist/`, record the commit/hash. If fonts differ from production, re-capture; don't restyle. No cropped/edited pixels except cropping in-film.

| ID | File | State / capture brief | Spec | Consumer beats |
|---|---|---|---|---|
| BRAND-01 | `brand-icon.svg` | Copy of repo `icon.svg` (stacked-pages mark, `#dc1f3a`). Do not redraw. | SVG 24×24 viewBox | B1, B45–B52, favicon of stills |
| BRAND-02 | `brand-gh.svg` | Optional GitHub mark from Octicons (MIT); record in `launch-video/film/NOTICE`. Fallback: no glyph, `SOURCE · MIT` chip only. | SVG, single path | B48 |
| UI-01 | `ui-start-dark@2x.png` | Fresh context, dark default, start screen, "Explore Bookshop sample" button visible, "Made by MorrowoodStudio" credit visible. | 2880×1800 | B6 |
| UI-02 | `ui-records-dark@2x.png` | Open bundled Bookshop demo → select `records` table → first page, 100 rows, status bar showing 1,000,000 rows/table size. | 2880×1800 | B7–B8, B35 |
| UI-03 | `ui-records-count@2x.png` | Same state after **Count rows** (exact count 1,000,000 visible in status bar). If UI-02 already shows it, reuse UI-02 and note it. | 2880×1800 | optional (B7) |
| UI-04 | `ui-filter-dialog@2x.png` | `orders` table → Filter dialog → `id` `equals` `1042` typed, before Apply. | 2880×1800 | B15 |
| UI-05 | `ui-orders-filtered@2x.png` | After Apply filter → 1 row (order 1042) visible, row count visible. | 2880×1800 | B16 |
| UI-06 | `ui-inspector@2x.png` | From filtered/row context, record inspector open on customer 17 **Mira Shah**, `View related record` control visible. | 2880×1800 | B17 |
| UI-07 | `ui-relation@2x.png` | After `View related record` → related record resolved showing **Mira Shah**. | 2880×1800 | B18 |
| UI-08 | `ui-sql-join@2x.png` | SQL workspace → fixed join executed → result rows include `Mira Shah · 2 · 3749` and `Alex Chen · 1 · 750`. | 2880×1800 | B19–B20 |
| UI-09 | `ui-export@2x.png` | Export dialog open on a query/filtered result, showing typed JSON / CSV / JSON Lines options. | 2880×1800 | B21–B22 |
| UI-10 | `ui-restored@2x.png` | Dark theme: records table filtered `id = 500000` (row 500000 visible), sidebar collapsed, then **reload**; capture restored state (snapshot + workspace restored), theme dark. | 2880×1800 | B31–B34, B38 (desktop crop) |
| UI-11 | `ui-theme-light@2x.png` | Same table/state as UI-10 (or `records` first page) after switching header control to Light (`#FFFFFF`/`#FBFAF8`, ink text). | 2880×1800 | B36–B37 |
| UI-12 | `ui-mobile-grid@2x.png` | Mobile 390×844 viewport, demo open, data grid visible, mobile drawer/table picker closed, dark theme. | 780×1688 | B38 |
| UI-13 | `ui-schema-map@2x.png` | Optional: schema map full-page view. | 2880×1800 | optional B-roll / social still |
| UI-14 | `ui-palette@2x.png` | Optional: Ctrl/⌘ K command palette open. | 2880×1800 | optional social still |
| PROOF-01 | `csp-headers.txt` | Exact live response headers: `curl -sI https://bloodlite.morrowoodstudio.dev/` (date, URL, full headers). | UTF-8 text | B26–B27 |
| CAP-01 | `capture-manifest.json` + `capture-log.md` | For every file: source origin, build/commit hash if known, timestamp, viewport, DPR, theme, exact click path, tool/version, sha256. Note any state that needed retries. | JSON + MD | QA |

**Asset rules:** existing `docs/screenshots/*.png` are 1440×900 (1×) and must **not** be used as final film assets — they may be used only as rough layout placeholders before G1. Never capture a user database or personal data. If the live site changes mid-production, re-capture and re-check the claims table.

**Poster:** extracted from final render at **f1500 (25.000 s)**, verified to contain every end-card element (mark, wordmark, chip, tagline, URL, GitHub, three chips, credit). Deliver `launch-video/bloodlite-launch-poster.png` (1920×1080) and `launch-video/bloodlite-launch-poster.jpg` (quality 90, < 5 MB for X).

---

## 10. Bloodshot production pipeline

**Film source (`launch-video/film/`):** Bloodshot 0.1.2 film in Blood, one source of truth for the timeline. Recommended layout: `bloodlite_launch.blood` (film, `t_ns -> Frame`), `copy.blood` (all §6 authored strings as constants, keyed B1–B52), `ui_cards.blood` (card layout/crops/red-edge treatment), `sound_cues.blood` (if film references cue times), `README.md` (Bloodshot version, build command, fonts, asset list, render flags) and `NOTICE` (fonts/GitHub glyph). Use shared `BeatGrid(120.0)`: beat = 0.5 s, bar = 2.0 s, 26.000 s. Declare `Scene.cuts` at every hard cut and `Scene.whips` for workflow pushes; `Scene.holds` for intentional still holds (B51–B52, etc.). Register fonts locally (`register_font_file`), list every custom face in `Scene.fonts`.

**Steps**
1. **Verify layout (no render):** `./scripts/bloodshot verify <film>` → CLEAN; `./target/<film> --lint --fail-fast --json` then `--lint --json` → `"clean": true`, 0 word collisions, 0 clipped type, 0 missing fonts.
2. **Stills approval:** render at least entry + 12-frame hold stills for every beat that introduces copy in §6 (and hold frames for B51–B52), then every 0.5 s beat entry ±2 frames; build contact sheets (`./scripts/bloodshot sheet`) into `launch-video/frames/contact-*.png`. Review every still for: exact copy, contrast, safe area, UI state truth, red-token rule. Approve before any full render.
3. **Audio:** use G2-approved `launch-video/audio/bloodlite-launch-master.wav` via `--audio-copy` on final render (stream-copy, no re-bounce). Confirm film's audio cue times match `cue-sheet.json`; if the film also bounces internal audio, QA checks the delivered track only.
4. **Final render:** 1920×1080, 60 fps, 8-tap shutter (defaults), `CanvasSpec { deep: true }`, `--preset print` (H.264 CRF 14) → `launch-video/bloodlite-launch-1080p60.mp4`. Add `--audio-copy launch-video/audio/bloodlite-launch-master.wav`. Expect 1,560 frames. Record resolved settings + ffmpeg/Bloodshot versions in the film README. If render is slow, use disjoint `[from,to)` sections or `--chunk k/N` with `--resume` and verify joins/timestamps; never drop quality flags.
5. **QA scans:** `./scripts/bloodshot qa --video launch-video/bloodlite-launch-1080p60.mp4 --fps 60 --check-audio --strict-peak --json` and `--sync launch-video/audio/bloodlite-launch-master.wav --json`; independently decode with `ffmpeg -xerror` to PNG frames + PCM WAV and run `qa --frames … --audio … --strict-small-patch --cues …` (cue list from §6). Keep JSON reports for QA-REPORT.md.
6. **Poster + stills:** `./scripts/bloodshot frames launch-video/bloodlite-launch-1080p60.mp4 --at f1500 --out launch-video/frames/poster-source.png` → PNG + JPG poster; select 6–8 social stills (end card, records/1M, CSP beat, join card, restored card, light grid) into `launch-video/frames/social/`.
7. **Hand off to QA:** list every artifact + sha256, render command, totals. QA writes `launch-video/QA-REPORT.md`. No posts until G5.

**Do not:** edit repo files outside `launch-video/`; touch `dist/`, screenshots, or site code for the film; add analytics; use remote assets or network fetches at render time; run git commands from film/QA agents unless the owner asks.

---

## 11. Swarm roster, ownership, gates

| Agent | Owns (write scope) | Reads / inputs | Produces | Gate (definition of done) |
|---|---|---|---|---|
| **Creative director** (this agent) | `launch-video/PLAN.md`, `launch-video/SOCIAL.md` | Repo docs, benchmarks, live headers, references | Copy lock, beat sheet, truth table, social copy | **G0 — Copy lock:** owner signs off §6 strings + §8 claims. |
| **UI-capture agent** | `launch-video/assets/**` only | PLAN §9, live prod or `dist/`, Playwright Chromium | All `ui-*@2x.png`, brand assets, `csp-headers.txt`, capture manifest/log | **G1 — Assets:** every manifest row present; 2× PNGs pass dimension/DPR check; states match brief (spot-check exact strings Mira Shah / 2 / 3749 / 1042 / 500000); no user data; live headers captured; manifest complete. |
| **Sound-designer agent** | `launch-video/audio/**` only | PLAN §7 + §6 cue times | `bloodlite-launch-master.wav`, stems, `cue-sheet.json`, `audio-qa.json`, README | **G2 — Audio:** 26.000 s (1,248,000 samples/ch), 48 kHz stereo; −15.5 ±0.5 LUFS; TP ≤ −1.5 dBTP; 0 clips; clean edges/tail; `qa --audio` passed; cue sheet times match §6; reviewed on headphones + small speaker. |
| **Film-builder agent** | `launch-video/film/**`, `launch-video/frames/**`, `launch-video/bloodlite-launch-1080p60.mp4`, `launch-video/bloodlite-launch-poster.*` | PLAN §4–§6, G1 assets, G2 audio | Bloodshot film source + README, final MP4, stills/contact sheets, posters, checksums | **G3 — Film:** `verify` CLEAN; `lint` clean; 1,560 frames at 26.000 s; copy matches §6 exactly; all captures 2× real UI; audio-copy master; poster from f1500; build command documented. |
| **QA / reviewer agent** | `launch-video/QA-REPORT.md`, `launch-video/bloodlite-launch-captions.srt` (if corner captions/SRT chosen) | Everything above + SOCIAL.md | Pass/fail report per §12 with evidence (raw logs/diffs), defect list, sign-off | **G4 — QA:** all §12 checks pass or explicitly waived by owner; truth audit 100% on-screen strings + social drafts; decoded video + audio verified; watched at delivery speed; zero P0/P1 defects. |
| **Owner (human)** | Publishing only | G4 report, SOCIAL.md | Posts thread, pinned reply, README/release update, optional test-DB attachment | **G5 — Publish approval:** owner posts; agents never post. |

**Handoff checklist (in order)**
1. ☐ G0: owner approves PLAN §6 copy + §8 claims (change requests go back to creative director; any string change updates §6 and `SOCIAL.md`).
2. ☐ Creative director → UI-capture: §9 manifest + capture brief. UI-capture → all: `assets/capture-manifest.json`, `capture-log.md`, `csp-headers.txt`; notify film-builder + QA (G1).
3. ☐ Creative director → sound-designer: §7 + §6 cue table. Sound-designer → film-builder + QA: master WAV, stems, cue sheet, `audio-qa.json` (G2). Film-builder may scaffold visuals before G2 but must not final-render.
4. ☐ Film-builder: placeholder board (using 1× docs screenshots only for rough layout) → swap in G1 assets → stills review with creative director/QA → full render with G2 master → deliver G3 artifacts.
5. ☐ Creative director + QA: still/contact-sheet copy review against §6 before the full render (catch text/claim errors early).
6. ☐ Film-builder → QA: final MP4 + poster + stills + checksums + commands. QA → all: `QA-REPORT.md` (G4) with PASS/FAIL and any defects back to the owning agent.
7. ☐ Owner: final human watch-through at delivery speed (sound on + muted), then G5 publish using `SOCIAL.md` only. Nothing publishes before G5.

---

## 12. QA checklist (initial plan; delivered evidence is in `qa/` and `QA-REVIEW.md`; final 44 s record in §15)

### 12.1 Truth-in-copy audit
- ☐ Extract every authored on-screen string from `copy.blood` and from the decoded frames (OCR/manual stills) and diff against §6: exact text, case, punctuation, em dash/en dash, arrows (`→`), `~`, `'none'` curly vs straight quote (lock straight `'`), numbers (`1,000,000`, `~160 ms`, `~26 ms`, `~2.5 MB`, `2.48`, `6.09`, `5,000`, `1 MiB`, `ct`/`n=5`, `384 MiB`, `8-page`).
- ☐ Every claim maps to T1–T23; no sentence from the "never say" column; no competitor name/logo; no Blood-lang logo; no Transfuse palette or mint/green/teal in any authored graphic (flat grounds, type, chips, rules, diagrams); UI captures are exempt and must stay product-accurate.
- ☐ Footnote present on every performance card (B9–B10 `production spot sample · n=5 · 1 Jan 2027`; B11–B12 adds `1,000,000 rows`; B13–B14 `2.48 MB gzipped · 6.09 MB raw`).
- ☐ CSP strip text byte-matches `assets/csp-headers.txt` (case-insensitive header name; exact directive order and values as captured; ellipsis only if the real line is truncated and marked).
- ☐ Social drafts (SOCIAL.md) pass the same audit; X character counts ≤ 280 (raw and weighted); no do-not-claim phrase.

### 12.2 Visual QA
- ☐ `verify` CLEAN; `lint --json` clean (0 findings, 0 word collisions, 0 missing fonts, draw budgets within 4,096 quads/tris/strokes).
- ☐ 1,560 frames decoded (`-count_frames`), 1920×1080, 60/1 fps, yuv420p, BT.709 primaries/transfer/matrix, limited range; no duplicate/dropped frames at cuts; duration 26.000 s.
- ☐ Cuts land on §6 frame numbers (spot-check all section cuts + 10 random beat cuts); holds are still for ≥12 frames; no accidental flash frames at dark↔light cuts.
- ☐ All UI cards are the G1 2× captures (pixel-compare a crop or SSIM), no upscaled 1× `docs/screenshots`, no synthetic/redrawn UI, no browser chrome, no personal data.
- ☐ Palette audit: flat grounds measure `#191919` / `#FFFFFF`; UI cards match product tokens; red text rule obeyed (`#ff4258` small red on dark, `#dc1f3a` on light); all text ≥ 4.5:1 or ≥ 3:1 for ≥ 24 px display (measure with image probe on worst frames); micro text ≥ 20 px tall, readable at 100% on a phone.
- ☐ Safe area: all authored copy inside 96 px/54 px margins (title safe 5%); nothing clipped by frame; end card complete.
- ☐ Brand: mark is original stacked-pages `icon.svg` in `#dc1f3a`; wordmark spelling `Bloodlite`; `Made by MorrowoodStudio`; chip `READ-ONLY PREVIEW`; GitHub URL exact `github.com/FALAK097/bloodlite`; live URL exact `bloodlite.morrowoodstudio.dev`.
- ☐ Legibility: view every card as a 1:1 still at 1080p and at 50% size (phone feed simulation); 0.5 s lockups (B30, B38) read cold in one pass by a reviewer not on the build; otherwise retime per §6/§13 fallback.
- ☐ Contact sheet of every 0.5 s beat entry (52 frames) reviewed and archived in `launch-video/frames/`.

### 12.3 Audio QA
- ☐ Master: 48 kHz stereo 24-bit, exactly 1,248,000 samples/ch, 26.000 s; `qa --audio` passed; integrated **−15.5 ±0.5 LUFS**; true peak **≤ −1.5 dBTP**; 0 clipped samples; DC < −60 dBFS; no `sof_chop`/`eof_chop`; tail silent by 25.85 s; no hiss/room-tone bed (check quiet passages `hf_floor`).
- ☐ Decoded AAC from MP4: `ffmpeg -c:a pcm_s16le` → `qa --audio`; loudness within ±0.5 of master target; TP ≤ −1.0 dBTP; stereo correlation positive; no click artifacts introduced by AAC priming.
- ☐ A/V sync: `qa --video … --sync launch-video/audio/bloodlite-launch-master.wav` and `--cues` on §6 times; all matched cuts within ±1 frame (±16.7 ms), median offset ≤ 8 ms; spot-check B1 impact, B4 downbeat, 7.0/11.0/15.0/19.0/22.0 section hits, odometer lock 3.45, end-card 23.0/24.0/24.5 ticks.
- ☐ Listen once on headphones and once on a phone/laptop speaker at matched level; confirm foley has a visible cause; no masking of key ticks; no harsh highs; mono fold-down acceptable.
- ☐ Stems + cue-sheet.json present and consistent (music/foley/sub sum ≈ master; times match).

### 12.4 Accessibility, captions, safety
- ☐ Flash safety: `qa` picture scan (`--strict-peak`, `--strict-small-patch`) passes — ≤ 2 flashes in any sliding second, no strict-peak cell failure; manually check red pulses and section cuts; no strobing; holds don't trip freeze checks (declared `Scene.holds`).
- ☐ Deliver `launch-video/bloodlite-launch-captions.srt` (English, 26.000 s) transcribing every authored line with `[music]` / cue descriptions at section changes, timed to the beat; verify with a player. Burned-in type stays; SRT is for platform captions.
- ☐ Alt text finalized from SOCIAL.md (video + poster) and reviewed against poster frame; color-only info never the sole carrier (icons + text).
- ☐ Reduced-motion/flashing already limited by design (no rapid strobing; 0.5 s cards are cuts, not flashes).
- ☐ Reading speed: longest card ≤ 9 words in 1.0 s; micro lines supplementary only; no required info only in audio.

### 12.5 File specs & delivery
- ☐ `bloodlite-launch-1080p60.mp4`: H.264 High profile, yuv420p, 1920×1080, 60 fps CFR, BT.709 limited tags, AAC-LC 48 kHz stereo 256–320 kbps, `moov` atom before `mdat` (faststart), 26.000 s video + 26.000 s audio (±1 frame), file size target ≤ 25 MB (report actual), sha256 recorded.
- ☐ `bloodlite-launch-poster.png` 1920×1080 (lossless, from f1500) and `bloodlite-launch-poster.jpg` quality 90 < 5 MB; both show the complete end card with zero clipped text.
- ☐ `frames/` stills + contact sheets + `frames/social/` stills archived; `assets/capture-manifest.json`, `audio/cue-sheet.json`, `film/README.md`, `NOTICE` present.
- ☐ Upload dry-run on X (draft/private or local preview): native video plays muted with burned-in copy; poster set; captions attach (if using SRT); no re-encode clipping of micro text (download and inspect 1 frame at 1:1).
- ☐ Final human watch-through at 60 fps delivery speed with sound and muted; QA signs name/date + lists what was watched, heard, measured, and anything unreviewed.

---

## 13. Distribution & publish plan (draft only — do not post)

**Pre-flight (owner, after G4):** confirm live URL HTTP 200, CSP header still contains `connect-src 'none'`, no injected analytics script, demo workflow works (Explore Bookshop → orders → filter 1042 → related record → SQL join → export), production asset figures still match the captured spot-sample claims; if anything drifted, re-run the spot probe and update copy + film before posting. Confirm `launch-video/bloodlite-launch-1080p60.mp4`, poster, and `SOCIAL.md` final text.

**X (primary):**
1. Post thread from `SOCIAL.md` §1 (7 posts) after G5. Post 1 attaches the MP4 natively (not a link) + poster (or poster as first media and video as second — prefer video on post 1 for autoplay; poster set as video thumbnail/poster image if available). Attach SRT/captions where the uploader allows.
2. Reply with the pinned reply (SOCIAL.md §4) and pin it. Keep the thread's links in post 7 + pinned reply.
3. Optional quote-post 24–48 h later with one real still (join result or 1M-row count) only if metrics/questions warrant; no engagement bait.
4. Do not post from agent sessions. Owner posts, then verifies playback of the uploaded file (download/inspect one frame and audio).
5. Measurement: use X post analytics only. **Do not add analytics to the site** — "no analytics" is a product claim.

**GitHub / README (after X post 1 is live and the MP4 is committed by the owner):**
- Add a "Launch film" section near the top of README.md (draft in SOCIAL.md §5): poster linked to the MP4, 2–3 sentence caption, link to `launch-video/PLAN.md` / `SOCIAL.md` optional. Commit MP4 + poster + plan/social docs together (owner does the git work).
- Optional GitHub Release for the preview with `bloodlite-launch-1080p60.mp4`, poster, and SRT attached. **Do not** commit the 82.58 MiB test DB to the repo; if offered, attach it to the release or X post only (see SOCIAL.md §7).
- Verify raw/download links work from a logged-out browser after pushing.

**Other channels (optional, staged 24–72 h apart, labeled drafts in SOCIAL.md §6):** Show HN (post the live app; film as comment or linked in repo; be present for boundary questions), Reddit r/sqlite (read each sub's self-promo rules first; disclose maker; lead with the demo and limits, not the film), LinkedIn (wider "local-first tool" framing). No mass cross-posting in one hour, no vote requests, no bot replies.

---

## 14. Risks & fallbacks

| Risk | Likelihood | Impact | Mitigation / fallback |
|---|---|---|---|
| Metric drift or misquoted number | Medium | High (credibility) | §8 table is the single source; footnotes in-film; owner re-runs `benchmarks/launch_probe.py` spot check before publish; if 158.1/25.7 change, update card + social + re-render affected 1 s before committing film. Never use 164 ms or 26.7 ms. |
| Live UI changes between capture and publish | Low–Med | Medium | Capture manifest records build hash/date; re-capture all cards if UI changes; keep assets and film in same commit/PR. |
| Bloodshot font unavailable / shaping diffs | Medium | Medium | Register local licensed faces; verify `missing_scene_font` absent; fallback to the product's own fallback stack (SF Mono / Menlo + system grotesk); approve stills before render. |
| 0.5 s lockups (B30, B38) fail cold-read check | Medium | Medium | Shorten copy (B30: drop subline, keep `Blood → WebAssembly.` at larger size; B38: keep `Desktop. Mobile.` + devices, drop micro); content is repeated in B43–B44 and social/README. Keep cut at 15.0/19.0. |
| Render too slow / timeouts at 60 fps 1,560 frames | Medium | Medium | Flat 2D only; render stills first; chunk with `--chunk k/N`/disjoint ranges + `--resume`; verify joins; do not reduce fps/resolution. |
| UI capture blocked (Playwright/live issues) | Low | High | Capture from local `dist/` served over loopback with the pinned Chromium; if still blocked, use existing 1× docs screenshots only as placeholders and escalate to owner — never final-render placeholders. |
| Audio loudness/platform mismatch | Medium | Low–Med | Master to −15.5 LUFS / −1.5 dBTP per §7; check decoded AAC; optional −14 LUFS variant only if owner requests; X re-encode verified on uploaded file. |
| Flash-safety or red-bloom failure | Low | Medium | No strobes; pulses small-area/sustained; run `--strict-peak`/`--strict-small-patch`; reduce bloom/cycling before render. |
| Overclaim creep in social replies | Medium | High | Pinned reply + do-not-claim list; reply templates stick to §8 allowed wording ("read-only", "restricted SELECT", "Chromium-tested", "not independently audited", "100 MiB cap"). |
| 82.58 MiB test DB mishandled | Medium | Medium | It lives only at `/Users/falakgala/Downloads/bloodlite-million-records.sqlite` (local, not in repo). Do not commit it, do not call it bundled. Attach only if owner chooses; otherwise point to the bundled in-app demo. |
| Brand/legal slip | Low | High | Only original `icon.svg`; no Transfuse assets, logo, mint palette, or name; no Blood-lang logo; font/glyph licenses recorded in film `NOTICE`; MIT repo license noted. |
| Not independently audited / preview status obscured | Low | High | `READ-ONLY PREVIEW` chip in film; §6 "Boundaries" post + pinned reply state it; no "secure/audited/encrypted" wording in film or replies. |

**Caveats deliberately kept out of the film (but stated in long-form copy/pinned reply):** busy-worker cancellation ~2 s misses the 250 ms target; restricted SELECT grammar; 100 MiB snapshot cap; 100-row pages / one sort / one bound predicate in grid; exports capped at 5,000 rows / 1 MiB; Chromium-only testing, no physical-mobile coverage; not independently security audited; persistence is unencrypted on-device until Close/clear; no service worker/installable offline.


---

## 15. Final production record — 44 s slower re-cut

Built 1 January 2027. After reviewing the initial 26 s cut, the owner said it was too fast paced; the film was re-cut to **44.000 s** on the same 120 BPM grid (22 bars, 88 beats, 2,640 frames at 60 fps) with longer holds, 2 s workflow cards, 1 s privacy lines, 1.5 s speed claims, and a freshly composed 44 s score. All product claims and truth-table rules in §8 are unchanged. The earlier 26 s cut is archived at [`quickcut/bloodlite-launch-26s-quickcut.mp4`](quickcut/bloodlite-launch-26s-quickcut.mp4) for reference.

**Final timeline (cuts on the 0.5 s beat grid)**

| Time | Section | Pacing |
|---|---|---|
| 0–5 s | Hook | 2.5 s mark + "Open SQLite." / "in your browser."; 2.5 s "Nothing leaves this tab." + start card |
| 5–11 s | 1,000,000 rows + speed | four 1.5 s claims at 5.0, 6.5, 8.0, 9.5 s |
| 11–19 s | Workflow (light) | four 2.0 s cards: Filter 11–13, Inspect 13–15, Join 15–17, Export 17–19 s |
| 19–26 s | Privacy (dark) | "No backend." 19.0, "No account." 20.0, "No analytics." 21.0; CSP 22–24; "Works offline. after load." 24–26 s |
| 26–34 s | Persistence + themes (light) | Refresh/Still here 26–29; Dark 29–30; Light 30–31; Auto 31–32.5; Desktop. Mobile. 32.5–34 s |
| 34–40 s | Built in Blood (dark) | Written in Blood 34–36; Read-only by design 36–37.5; Engine + SQL validation 37.5–40 s |
| 40–44 s | End card | lockup + tagline + URL + source + chips + credit, content complete by 42.5 s, hold to 44 s |

**Delivered**
- Film: [`bloodlite-launch-1080p60.mp4`](bloodlite-launch-1080p60.mp4) — 44.000 s, 1920×1080, 60 fps CFR, H.264 High / yuv420p BT.709 tv-range (2,640 frames, 2.46 Mbps video), AAC-LC 48 kHz stereo 256 kbps, 15,007,682 bytes, 2.73 Mbps container.
- Poster: [`bloodlite-launch-poster.png`](bloodlite-launch-poster.png) (lossless 43.25 s end-card frame) and [`bloodlite-launch-poster.jpg`](bloodlite-launch-poster.jpg) (social thumbnail).
- Captions: [`bloodlite-launch-captions.srt`](bloodlite-launch-captions.srt) — 22 cue cards for the 44 s cut, including full footnote/CSP/diagram lines.
- Contact sheet: [`bloodlite-launch-contact-sheet.jpg`](bloodlite-launch-contact-sheet.jpg) — 44 frames at 1 s intervals decoded from the final MP4.
- Film source: [`film/bloodlite.blood`](film/bloodlite.blood) (Bloodshot 0.1.2 / Blood 0.0.30).
- Soundtrack: [`audio/bloodlite-launch.wav`](audio/bloodlite-launch.wav) — 44.000 s, 24-bit 48 kHz stereo master; [`audio/bloodlite-launch-aac.m4a`](audio/bloodlite-launch-aac.m4a) delivery encode; [`audio/bloodlite-launch-preview.mp3`](audio/bloodlite-launch-preview.mp3); [`audio/AUDIO.md`](audio/AUDIO.md); [`audio/make_soundtrack.py`](audio/make_soundtrack.py); local stems (ignored by git).
- UI captures: [`assets/`](assets/MANIFEST.md) (25 validated PNG assets) and reproducible [`capture_ui.py`](capture_ui.py).
- Clean reports: [`qa/bloodshot-verify.json`](qa/bloodshot-verify.json), [`qa/bloodshot-qa.json`](qa/bloodshot-qa.json), [`qa/bloodshot-qa-strict-health.json`](qa/bloodshot-qa-strict-health.json), [`qa/ffprobe.json`](qa/ffprobe.json), [`qa/holds.txt`](qa/holds.txt), [`SHA256SUMS`](SHA256SUMS).
- Earlier 26 s cut archived at [`quickcut/bloodlite-launch-26s-quickcut.mp4`](quickcut/bloodlite-launch-26s-quickcut.mp4) with its original SRT.

**Pacing + production decisions vs the initial storyboard**
- **Slower cut:** all sections were extended (total 44 s); animations remain snappy (0.2–0.4 s rolls/fades) while holds and reading time grew substantially. Copy and facts are unchanged.
- **1,000,000 rows reveal:** a single kinetic `RollUp` reveal of `"1,000,000 rows."` rather than a rapidly changing digit counter — the counter caused a WCAG flash-QA local-window violation; the clean reveal keeps the same proof and lets `--strict-peak` pass.
- **Workflow cards:** each 2 s card uses a real capture in its final proof state (`filter_strip_dark`, `inspector_mira`, `sql_result_crop`, `export_dialog`) with static left copy and hard cuts every 2 s; the slower pacing removes the need for mid-beat dialog-to-result swaps. The restored-state capture in persistence is the real `orders` filter `id = 1042` (`orders_filter_dark.png`), not the storyboard's `records` idea.
- **CSP panel:** all shipped `_headers` directives and values now appear in exact header order (including `font-src 'none'`), with `connect-src 'none'` highlighted, beside the `THIS DEVICE` architecture diagram. The sentence "one deterministic Blood module per worker" was changed to "one import-free Blood module per worker" for source precision.
- **Light-ground copy:** workflow/theme/device copy appears on its cut (with the existing fade/lift card entrances) so small red/dim text never dips below WCAG contrast during fades. Theme words and `Written in Blood.` use quick layer fade/lift entrances to avoid small-patch flash-QA warnings.
- **Audio:** the score was recomposed to 44.000 s on the same 120 BPM grid. Cuts and foley accents now align with the slower section beats (5.0 drop; 6.5/8.0/9.5 speed cards; 11/13/15/17 workflow cards; 19/20/21 privacy lines; 22 CSP; 24 offline; 26 restore; 29/30/31/32.5 themes; 34/36/37.5 build; 40 finale). The sync check against the WAV master matched 10 detected cuts at median −9 ms, p90 24 ms, worst −25 ms.
- No third-party fonts, logos, music or footage; original stacked-pages mark only; no Blood-lang logo.

**QA summary (final 44 s cut)**
- `bloodshot verify bloodlite --json`: **CLEAN**, 2,640 frames, 0 findings (0 contrast, motion, pad, dropped, clip, overflow, collision, blur); peak 37 quads, 3 tris, 3 shader rects; min font 8.5 pt.
- `bloodshot qa --video ... --check-audio --strict-small-patch --strict-peak --sync`: **`passed: true`**; 0 flash violations, 0 flash warnings, `strict_peak.passed: true` (raw cell peak 3 general / 3 saturated-red, at the limit of 3); audio `passed: true` at −16.04 LUFS integrated, true peak −2.17 dBTP, 0 clipped samples, 0 clicks, 2,112,000 frames (44.000 s); picture/audio 44.000/44.000 s, delta 0.00 ms; sync matched 10 detected cuts, median −9.0 ms, p90 24.0 ms, worst −25.0 ms.
- `bloodshot qa --strict-health` with the 26 intentional hold ranges from `qa/holds.txt`: **`passed: true`**, 0 warnings, 0 frozen spans (`qa/bloodshot-qa-strict-health.json`). Without holds, the 26 static spans are advisory warnings only.
- `ffprobe`: H.264 High, 1920×1080, yuv420p tv-range BT.709, 60/1 fps, 2,640 frames, 44.000 s; AAC-LC 48 kHz stereo 256 kbps, 44.000 s; container 44.000 s, 15,007,682 bytes, 2.73 Mbps.
- No external downloads at runtime; all UI captures are from the local `dist/` build; no product code changed by the launch-video work.
- Nothing was posted to X, LinkedIn, HN, Reddit, or GitHub Releases; the film, docs and assets are committed to the public repo. Owner controls gate G5.
