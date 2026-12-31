const fs = require('node:fs'),
  assert = require('node:assert/strict')
const { image, rows } = JSON.parse(fs.readFileSync(0, 'utf8'))
const moduleBytes = fs.readFileSync('engine.wasm')
const e = engine(new WebAssembly.Module(moduleBytes))
const data = Buffer.from(image, 'base64')
for (const n of [0, 50, 99, 512, 1000, data.length - 1])
  assert.equal(e.header(data.subarray(0, Math.min(n, 100)), n), -1)
const head = data.subarray(0, 100)
assert.equal(e.header(head, 104857601), -2)
for (const offset of [0, 16, 18, 19]) {
  const bad = Buffer.from(head)
  bad[offset] = offset < 18 ? 3 : 2
  assert.equal(e.header(bad, data.length), offset < 18 ? -1 : -3)
}
e.open(data)
const q = { table: 'we"ird', sort: 'id', dir: 1 }
const expected = rows.map(([i, v]) => [BigInt(i), v])
const actual = [0, 100, 200].flatMap((skip) => e.query({ ...q, skip }).rows)
assert.deepEqual(actual, expected)
for (const value of ['%', '_', '🎨', "x' OR 1=1 --"]) {
  assert.deepEqual(
    e.query({ ...q, field: 'txt', op: 7, value }).rows,
    expected.filter((r) => r[1]?.includes(value)),
  )
}
assert.deepEqual(
  e.query({ ...q, field: 'txt', op: 5 }).rows,
  expected.filter((r) => r[1] === null),
)
const decode = (format) => new TextDecoder().decode(e.query({ ...q, format }))
assert.deepEqual(
  JSON.parse(decode(1)).rows.map(([i, v]) => [i.integer, v.text ?? null]),
  rows,
)
assert(decode(2).includes('"\'\t=1"'))
assert.deepEqual(e.query({ table: 'payload' }).rows, [
  [1n, { blob: 0, data: new Uint8Array() }, 3.5],
  [2n, { blob: 4, data: new Uint8Array([202, 254, 186, 190]) }, -0.25],
])
assert.deepEqual(e.query({ table: 'pair' }).rows, [
  [1n, 'one'],
  [1n, 'two'],
])
assert.deepEqual(
  e.query({ action: 8 }).rows.map((r) => r[1]),
  ['never_run'],
)
console.log('Differential checks passed')
