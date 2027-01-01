# Launch film QA evidence — 44 s slower re-cut

Generated 1 January 2027 from the final 44 s build.

## Commands

```sh
./scripts/bloodshot verify bloodlite --json                  # qa/bloodshot-verify.json
./scripts/bloodshot qa --video launch-video/bloodlite-launch-1080p60.mp4 \
  --check-audio --strict-small-patch --strict-peak \
  --sync launch-video/audio/bloodlite-launch.wav --json     # qa/bloodshot-qa.json
./scripts/bloodshot qa --video launch-video/bloodlite-launch-1080p60.mp4 \
  --check-audio --strict-small-patch --strict-peak --strict-health \
  $(sed 's/^/--hold /' launch-video/qa/holds.txt | tr '\n' ' ') --json  # qa/bloodshot-qa-strict-health.json
ffprobe -v error -count_frames \
  -show_entries format=duration,size,bit_rate:stream=index,codec_type,codec_name,profile,width,height,pix_fmt,color_range,color_space,color_transfer,color_primaries,avg_frame_rate,nb_read_frames,sample_rate,channels,bit_rate,duration \
  -of json launch-video/bloodlite-launch-1080p60.mp4        # qa/ffprobe.json
```

## Results

- **Bloodshot verify:** `clean: true`, **2,640 frames**, **0 findings**, 0 word collisions, 0 contrast failures, 0 motion/blur risks. Visual audit: peak 37 quads, 3 tris, 3 shader rects; minimum type 8.5 pt.
- **Bloodshot `qa --video --check-audio --strict-small-patch --strict-peak --sync`:** **`passed: true`**.
  - Picture: 2,640 frames, 1920×1080 @ 60 fps; **0 flash violations, 0 flash warnings**; raw cell peak `peak_general_flashes_per_s` 3 / `peak_red_flashes_per_s` 3 (at the limit of 3; `strict_peak.passed: true`); no black head/tail, no low-luma spans, no crushed frames.
  - Frozen spans: 26 advisory warnings from intentional static holds (proof holds and the end-card hold); they do not fail default or `--strict-small-patch` QA. Passing those exact 26 ranges from `holds.txt` via `--hold` makes **`--strict-health` pass too** with `passed: true`, 0 warnings, 0 frozen spans (`bloodshot-qa-strict-health.json`).
  - Audio (decoded from the film's AAC stream): passed — **−16.04 LUFS** integrated, true peak **−2.17 dBTP**, 0 clipped samples, 0 clicks, 2,112,000 frames (44.000 s); stereo correlation 0.7731; clean start/end edges.
  - A/V timing: picture 44.0000 s / audio 44.0000 s, delta **0.00 ms** (tolerance 100 ms). Cut-to-onset sync against the WAV master matched **10 detected cuts**: median offset **−9.0 ms**, p90 absolute offset **24.0 ms**, worst **−25.0 ms** (cut at 29.0 s) — all inside the ±150 ms window.
- **ffprobe:** H.264 High, 1920×1080, yuv420p (tv range, BT.709 primaries/transfer/matrix), 60/1 fps, 2,640 decoded frames, 44.000 s, 2.46 Mbps video; AAC-LC 48 kHz stereo 256 kbps, 44.000 s; container 44.000 s, **15,007,682 bytes**, 2.73 Mbps.
- **Full decode:** `ffmpeg -v error -xerror -nostdin -i ... -f null -` exits 0 on the final MP4.

Full JSON reports and `holds.txt` are in this folder. The earlier 26 s cut's reports were superseded by this 44 s build; the old cut is archived in `../quickcut/`.
