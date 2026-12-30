#!/usr/bin/env bash
# Run once per Blood build. The host-only build never needs npm.
set -euo pipefail
npm ci --ignore-scripts --no-audit --no-fund --prefix optimizer
BINARYEN_CORES=2 optimizer/node_modules/.bin/wasm-opt engine.raw.wasm \
  -Oz --all-features -o engine.wasm
