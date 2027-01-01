# Launch film QA evidence

Generated 1 January 2027 from the final committed build.

## Source + verify

```sh
./scripts/bloodshot verify bloodlite --json          # qa/bloodshot-verify.json
./scripts/bloodshot qa --video launch-video/bloodlite-launch-1080p60.mp4 \
  --check-audio --strict-small-patch --strict-peak \
  --sync launch-video/audio/bloodlite-launch.wav --json   # qa/bloodshot-qa.json
ffprobe -v error -count_frames \
  -show_entries format=duration,size,bit_rate:stream=index,codec_type,codec_name,profile,width,height,pix_fmt,color_range,color_space,color_transfer,color_primaries,avg_frame_rate,nb_read_frames,sample_rate,channels,bit_rate,duration \
  -of json launch-video/bloodlite-launch-1080p60.mp4  # qa/ffprobe.json
```

## Results

- **Bloodshot verify:** `clean: true`, 1,560 frames, 0 findings, 0 word collisions, 0 contrast failures, 0 motion/blur risks. Visual audit: peak 37 quads, 3 tris, 3 shader rects; minimum type 8.5 pt.
- **Bloodshot `qa --video --check-audio --strict-small-patch --strict-peak`:** `passed: true`.
  - Picture: 1,560 frames, 1920×1080 @ 60 fps; 0 flash violations, 0 flash warnings (`peak_general_flashes_per_s` 3, `peak_red_flashes_per_s` 3 — at the limit of 3; `strict_peak.passed: true`); no black head/tail, no low-luma spans, no crushed frames.
  - Frozen spans: 18 advisory warnings from intentional holds in the edit (static proof beats and the final end-card hold). They do not fail default or `--strict-small-patch` QA. Passing those exact ranges from `holds.txt` via `--hold` also makes `--strict-health` pass with `passed: true`, zero warnings and zero frozen spans — stored in `bloodshot-qa-strict-health.json`.
  - Audio (decoded from the film's AAC stream): passed at −16.04 LUFS integrated, true peak −2.10 dBTP, LRA 5.6 LU, 0 clipped samples, 0 clicks, stereo correlation 0.7215, clean start/end edges, 1,248,000 frames (26.000 s).
  - A/V sync: picture 26.0000 s / audio 26.0000 s, delta 0.00 ms (tolerance 100 ms). Cut-to-onset sync check against the WAV master matched 10 detected hard cuts: median offset −1.0 ms, p90 absolute offset 11.0 ms, worst offset −19.0 ms (frame 1050 / 17.5 s cut), all well inside the ±150 ms window.
- **ffprobe:** H.264 High, 1920×1080, yuv420p (tv range, BT.709 primaries/transfer/matrix), 60/1 fps, 1,560 decoded frames, 26.000 s; AAC-LC 48 kHz stereo 256 kbps, 26.000 s; container 26.000 s, 12,457,157 bytes, 3.83 Mbps.

Full JSON reports and `holds.txt` are in this folder. `bloodshot-qa-strict-health.json` is the same final video scanned with `--strict-health` and the 18 intentional holds declared. The score was placed on the same 120 BPM/section grid described in `../audio/AUDIO.md`.
