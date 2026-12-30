#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export RESULTS="${RESULTS:-benchmarks/runs/current}"
mkdir -p "$RESULTS" benchmarks/fixtures
if [[ -d benchmarks/tools/desktop ]]; then
 export APPS="$PWD/benchmarks/tools/desktop"
 export SQLITE_CLI="$APPS/usr/bin/sqlite3"
fi
if [[ -d benchmarks/tools/chrome ]]; then export GOOGLE_CHROME="$PWD/benchmarks/tools/chrome/opt/google/chrome/chrome"; fi
if [[ -d benchmarks/tools/edge ]]; then export EDGE="$PWD/benchmarks/tools/edge/opt/microsoft/msedge/msedge"; fi
if [[ -d benchmarks/tools/webkit ]]; then export WEBKIT_LIBS="$PWD/benchmarks/tools/webkit/usr/lib/x86_64-linux-gnu"; fi
bench() { python "benchmarks/$1.py" "${@:2}"; }
fixtures() { bench generate; python fixture.py; }
case "${1:-quick}" in
 workspace)
   export N=30
   bench generate mib1 mib5 rows1000000
   bench matrix mib5 mib10 mib16 mib17 wide100 rows1000000
   bench privacy
   bench lookup
   bench startup startup
   bench workspace_report ;;
 fixtures) fixtures ;;
 quick) export N=2; fixtures; bench startup after; bench matrix mib1 mib5 mib10; bench privacy; bench engines wasm ;;
 engine) fixtures; bench engines "${@:2}" ;;
 browser) fixtures; bench startup after; bench phases; bench ui ui; bench export; bench browsers ;;
 matrix) fixtures; bench matrix ;;
 scroll) fixtures; bench ui scroll ;;
 memory) fixtures; bench ui cycles; bench ui stress; bench resources; bench idle ;;
 privacy) bench privacy ;;
 competitors) bench desktop; bench webapps ;;
 deployed) bench startup deployed ;;
 round2) fixtures; ROUND2=1 N=30 bench compare b446051 35b8755 ad03e25 ;;
 compare) bench compare "${@:2}" ;;
 reports) bench report ;;
 full)
   export N=30
   fixtures
   bench startup after
   bench phases
   bench engines
   bench matrix
   bench privacy
   bench ui ui
   bench ui cycles
   bench ui stress
   bench ui scroll
   bench resources
   bench export
   bench cancel
   bench browsers
   bench desktop
   bench webapps
   bench idle
   bench decode
   bench compare "${2:-HEAD}" HEAD
   cp "$RESULTS/variant0.json" "$RESULTS/before.json"
   bench report ;;
 *) echo "Unknown suite: $1" >&2; exit 2 ;;
esac
