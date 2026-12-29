set -eu
trap 'unlink baseline/generated.mjs' EXIT
cat bridge.js baseline/run.mjs > baseline/generated.mjs
python -c 'from benchmark import dataset; import sys; sys.stdout.buffer.write(dataset(5))' | node baseline/generated.mjs
