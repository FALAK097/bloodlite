set -eu
root=$(pwd)
cd "$1"
test "$(git rev-parse HEAD)" = 49f7dca595840836a4edbdd2894113de9f5e3cd0
# Reuse the upstream generic island ABI and package manifest in a disposable checkout.
git show HEAD:examples/counter/counter.blood | sed -n '/^@export("bw_open")/,$p' | cat "$root/chrome.blood" - > examples/counter/counter.blood
head -n 761 js/blood-dom.js > "$root/patcher.js"
# Keep the pinned upstream island ABI and trim the browser adapter portably (GNU/BSD).
awk '/@export\("bw_root"\)/{exit} {print}' examples/counter/counter.blood > examples/counter/counter.tmp
mv examples/counter/counter.tmp examples/counter/counter.blood
echo '@export("bw_root") pub fn root(flag: u32) -> u32 { flag }' >> examples/counter/counter.blood
blood build counter.root --emit cdylib --target wasm32-unknown-unknown --opt z -o "$root/chrome.wasm"
# Remove unused dynamic hooks and trusted HTML operations from the pinned adapter.
awk '
  NR == 186 { print "    return false;" }
  NR == 529 { print "            throw Error(\"HTML disabled\")" }
  NR == 595 { print "          throw Error(\"Templates disabled\")" }
  (NR >= 186 && NR <= 205) || NR == 529 || NR == 595 { next }
  { print }
' "$root/patcher.js" > "$root/patcher.tmp"
mv "$root/patcher.tmp" "$root/patcher.js"
