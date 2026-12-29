set -eu
root=$(pwd)
cd "$1"
test "$(git rev-parse HEAD)" = 49f7dca595840836a4edbdd2894113de9f5e3cd0
# Reuse the upstream generic island ABI and package manifest in a disposable checkout.
git show HEAD:examples/counter/counter.blood | sed -n '/^@export("bw_open")/,$p' | cat "$root/chrome.blood" - > examples/counter/counter.blood
head -n 761 js/blood-dom.js > "$root/patcher.js"
sed -i '/@export("bw_root")/,$d' examples/counter/counter.blood
echo '@export("bw_root") pub fn root(flag: u32) -> u32 { flag }' >> examples/counter/counter.blood
blood build counter.root --emit cdylib --target wasm32-unknown-unknown --opt z -o "$root/chrome.wasm"
# Remove unused dynamic hooks and trusted HTML operations from the pinned adapter.
sed -i '186,205c\    return false;
529c\            throw Error("HTML disabled")
595c\          throw Error("Templates disabled")' "$root/patcher.js"
