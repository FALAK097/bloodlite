#!/usr/bin/env bash
# Debian 13, amd64. Use only scratch copies of upstream projects.
set -euo pipefail
work=$(mktemp -d)
printf 'Building with temporary dependencies in %s\n' "$work"
(
  cd "$work"
  curl -fLsS -o compiler.tgz https://github.com/anomalyco/blood/releases/download/v0.0.26/blood-0.0.26-linux-x86_64.tar.gz
  echo "48d8559540831112ae35d5699db990eec5176566eee8e3ac29505fd34e62c1e6  compiler.tgz" | sha256sum -c -
  mkdir compiler
  tar xzf compiler.tgz -C compiler
  for pkg in clang-19 libclang-cpp19 libllvm19 lld-19; do
    curl -fLsS -o "$pkg.deb" "https://deb.debian.org/debian/pool/main/l/llvm-toolchain-19/${pkg}_19.1.7-3+b1_amd64.deb"
  done
  curl -fLsS -o libz3-4.deb "https://deb.debian.org/debian/pool/main/z/z3/libz3-4_4.13.3-1.1_amd64.deb"
  sha256sum -c - <<'SUMS'
bbb74458d782b7792b61b0eed92746df5e6d033778c045cf8c2b3835b7c4efc4  clang-19.deb
a7d2b6df51050834f6ea5c0d5e34869c2298b0bcdaa91eff17ba3db2cd545c47  libclang-cpp19.deb
db0d614d61345ca710fb73e75105f1ec6e38898fa7b3aa99fa7eb7d8b0a11d57  libllvm19.deb
756a805e8811d527dd2b5417f016c9342b8631fa9c1ddcd56265c13ae33bf3a4  lld-19.deb
17a0b6d5dba8db60732334ae3eb6be5f0c58f72a77304311add514a4d55bc434  libz3-4.deb
SUMS
  for pkg in *.deb; do dpkg-deb -x "$pkg" llvm; done
  checkout() {
    git init -q "$1"
    git -C "$1" fetch --depth 1 "https://github.com/anomalyco/$1.git" "$2"
    git -C "$1" checkout -q --detach FETCH_HEAD
  }
  checkout blood 3a4ccc4d53ec1cc0ef19a541a2c35c416b14af9d
  checkout blood-web 49f7dca595840836a4edbdd2894113de9f5e3cd0
)
export PATH="$work/compiler:$work/llvm/usr/lib/llvm-19/bin:$PATH"
export LD_LIBRARY_PATH="$work/llvm/usr/lib/x86_64-linux-gnu:${LD_LIBRARY_PATH:-}"
bash compile.sh "$work/blood"
bash web.sh "$work/blood-web"
python3 build.py
