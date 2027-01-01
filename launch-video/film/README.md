# Film source — `bloodlite.blood`

[`bloodlite.blood`](bloodlite.blood) is the complete Bloodshot film: **44.000 s**, 1920×1080 @ 60 fps, 120 BPM (22 bars), 2D kinetic type, real Bloodlite UI captures, the "THIS DEVICE" architecture diagram, and an end card. No custom font files or third-party media are used; type uses Bloodshot's built-in SF Pro / SF Mono faces.

## Rebuild

Requires [Bloodshot](https://github.com/anomalyco/bloodshot) `0.1.2` + its pinned Blood `0.0.30` toolchain (`./scripts/bloodshot setup`) and macOS arm64 (for SF Symbols and Apple clang). On macOS, make sure Apple's clang comes before the Swift toolchain clang that crashes compiling `pathtrace_aether_mac.m`:

```sh
git clone --branch dev https://github.com/anomalyco/bloodshot.git /tmp/bloodshot
cd /tmp/bloodshot
./scripts/bloodshot setup
ln -s /Users/falakgala/bloodlite/launch-video/assets launch_assets
cp /Users/falakgala/bloodlite/launch-video/film/bloodlite.blood src/examples/flagship/bloodlite.blood

export PATH="/Library/Developer/CommandLineTools/usr/bin:$PATH"
./scripts/bloodshot verify bloodlite --json

# encode the WAV master to AAC once (the film uses --audio-copy)
ffmpeg -y -i /Users/falakgala/bloodlite/launch-video/audio/bloodlite-launch.wav \
  -c:a aac -b:a 256k -ar 48000 -ac 2 -movflags +faststart \
  /Users/falakgala/bloodlite/launch-video/audio/bloodlite-launch-aac.m4a

./scripts/bloodshot render bloodlite /Users/falakgala/bloodlite/launch-video/bloodlite-launch-1080p60.mp4 \
  --preset print --audio-copy /Users/falakgala/bloodlite/launch-video/audio/bloodlite-launch-aac.m4a

# poster
./target/bloodlite --still /Users/falakgala/bloodlite/launch-video/bloodlite-launch-poster.png --at 43.25s
```

The source expects UI captures and the transparent logo under the relative `launch_assets/` path (resolved from the Bloodshot checkout root). The film declares every hard cut in `Scene.cuts`; every text/graphic entrance is either on a cut, a Bloodshot `TextReveal`, or a layer opacity fade, so `bloodshot verify` stays `CLEAN` with no contrast or motion findings and `bloodshot qa --strict-small-patch` has zero flash warnings.

The soundtrack master is a separate reproducible 44 s synthesis in [`../audio/make_soundtrack.py`](../audio/make_soundtrack.py); `--audio-copy` stream-copies the AAC master with zero audio/video duration drift (44.000 s / 44.000 s). The previous 26 s cut source/history is archived in `../quickcut/`; this file is the final 44 s re-cut.
