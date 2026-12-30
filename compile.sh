set -eu
root=$(pwd)
cd "$1"
test "$(git rev-parse HEAD)" = 3a4ccc4d53ec1cc0ef19a541a2c35c416b14af9d
cp "$root/viewer.blood" pkg/bsqlite/cabi/bloodlite.blood
blood build bsqlite.cabi --cdylib --release --target wasm32 -o "$root/engine.raw.wasm"
cd "$root"
bash optimize.sh
