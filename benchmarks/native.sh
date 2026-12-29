set -eu
cd "$1"
test "$(git rev-parse HEAD)" = 3a4ccc4d53ec1cc0ef19a541a2c35c416b14af9d
blood build bsqlite.cabi --cdylib --release --emit-header /tmp/bsqlite.h -o /tmp/libbsqlite.so
