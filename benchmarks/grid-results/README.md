# Wide grid trials

Local production builds in headless Chromium on Linux, 1120 × 720. Each run loads the same synthetic 100-row, 100-column table and goes offline before opening it. The test moves diagonally between opposite corners in 24 animation frames, alternating direction. It checks the destination row and value after a settling frame. Timings sum the 24 callback intervals and exclude that final check. One warm-up precedes 30 measured traversals per build. Each grid.json contains the raw observations, environment, hashes, errors and summary statistics. Trial P99 is exploratory.

| Build | Commit | Median traversal (ms) | Frame P95 (ms) | Median added cells | Median mounted cells |
|---|---|---:|---:|---:|---:|
| [before](before/grid.json) | d47a9de | 1816.55 | 116.7 | 73073.5 | 2777.5 |
| [after](after/grid.json) | abb6fa2 | 400.00 | 16.8 | 9307.0 | 259.0 |
| [interface](interface/grid.json) | b4c081c | 433.20 | 33.3 | 9024.5 | 249.5 |
| [final](final/grid.json) | b784442 | 400.00 | 16.8 | 6645.0 | 198.0 |

The final traversal was 4.54× faster than the original by median elapsed time (78.0% less time).

The first change limits mounted cells horizontally and reuses overlapping rows vertically. The interface run adds compact navigation, keyboard ranges and visual updates. The final run reduces the horizontal margin from 328 to 164 CSS pixels on each side, trims four extra rows and disables alternating backgrounds on recycled rows to keep colors stable.

Added cells count cells in newly inserted rows via MutationObserver. Mounted cells are sampled at the endpoints. Both include spacer cells. Neither measures bytes allocated. Frame P95 pools 720 correlated callback intervals. Display pacing limits the fastest possible result. These sequential runs include observer overhead and host variability. They do not measure physical display refresh, continuous touch scrolling, end-to-end database speed or Cloudflare latency.

## Reproduce

Follow [setup](../README.md) and build the selected revision. Use the same grid_trial.py from this revision for the original build. Use a fresh fixture directory or verify the existing wide100.db against fixtures.json before reuse.

```sh
export RESULTS=benchmarks/runs/grid
python build.py
python benchmarks/generate.py wide100
python benchmarks/grid_trial.py
python benchmarks/layout_test.py
python benchmarks/privacy.py
```

The layout test targets the new controls. It creates a separate coordinate fixture to check keyboard navigation and clipboard values across unmounted columns. Compact navigation is tested with resized desktop Chromium viewports.
