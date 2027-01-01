const fs = require('node:fs'),
  assert = require('node:assert/strict')
const wasm = new WebAssembly.Module(fs.readFileSync('engine.wasm'))
assert.deepEqual(WebAssembly.Module.imports(wasm), [])
const image = fs.readFileSync('bookshop.db')
const e = engine(wasm)
assert.equal(e.header(image.subarray(0, 100), image.length), 1)
assert.equal(e.header(image.subarray(0, 100), 104857600), 1)
assert.equal(e.header(image.subarray(0, 100), 104857601), -2)
e.open(image)
for (const key of [-(2n ** 63n), 2n ** 63n - 1n])
  assert.equal(e.query({ action: 7, key }).rows[0][0], key)
const request = { table: 'orders', field: 'id', op: 1, value: '1042' }
assert.deepEqual(e.query(request).rows, [[1042n, 17n, 2499n, null]])
assert.deepEqual(
  e.query({ table: 'orders', sort: 'id', dir: 2 }).rows.map((r) => r[0]),
  [1043n, 1042n, 1041n],
)
assert.deepEqual(e.query({ action: 4 }).rows, [
  ['Mira Shah', 2n, 3749n],
  ['Alex Chen', 1n, 750n],
])
assert.equal(e.count({ table: 'orders' }), 3n)
assert.equal(e.count({ table: 'orders', field: 'id', op: 1, value: '1042' }), 1n)
assert.equal(e.count({ table: 'orders', field: 'note', op: 5 }), 1n)
console.log('engine OK')
assert.equal(e.query({ action: 3 }).rows.length, 2)
const output = (options) => new TextDecoder().decode(e.query(options))
assert.deepEqual(JSON.parse(output({ ...request, format: 1 })).rows[0][0], {
  integer: '1042',
})
assert.equal(
  output({ action: 4, format: 2 }),
  '"name","orders","cents"\r\n"Mira Shah","2","3749"\r\n"Alex Chen","1","750"',
)
console.log('exports OK')
// Probe the underlying read-only connection independently of the UI allowlist.
const w = new WebAssembly.Instance(wasm).exports
w.__wasm_call_ctors?.()
const ptr = w.blood_alloc(image.length + 16, 16)
new Uint8Array(w.memory.buffer, ptr + 16, image.length).set(image)
assert.equal(w.bsqlite_open_image(ptr + 16, image.length, 1, ptr), 1)
const db = new DataView(w.memory.buffer).getBigUint64(ptr, true)
for (const sql of [
  "INSERT INTO customers VALUES (19,'N')",
  'UPDATE orders SET note=NULL',
  'DROP TABLE orders',
  'CREATE TABLE attack(x)',
]) {
  const b = Buffer.from(sql)
  new Uint8Array(w.memory.buffer, ptr + 16, b.length).set(b)
  const rc = w.bsqlite_exec(db, ptr + 16, b.length)
  assert(rc < 0, 'Mutation passed: ' + sql)
}
assert.equal(w.bsqlite_close(db), 1)
console.log('Engine rejected all four mutation probes')
