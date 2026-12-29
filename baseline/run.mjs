// Node only. No part of this reference package goes into dist.
import init from '@sqlite.org/sqlite-wasm'
import fs from 'node:fs'
import assert from 'node:assert/strict'
import { createHash } from 'node:crypto'
const data = fs.readFileSync(0)
const blood = engine(new WebAssembly.Module(fs.readFileSync('engine.wasm')))
blood.open(data)
const sqlite = await init()
const db = new sqlite.oo1.DB(':memory:')
const capi = sqlite.capi
const address = sqlite.wasm.allocFromTypedArray(new Uint8Array(data))
assert.equal(
  capi.sqlite3_deserialize(
    db.pointer,
    'main',
    address,
    BigInt(data.length),
    BigInt(data.length),
    capi.SQLITE_DESERIALIZE_READONLY,
  ),
  0,
)
const summary = {
  node: process.version,
  sqlite: capi.sqlite3_libversion(),
  sha256: createHash('sha256').update(data).digest('hex'),
  ms: {},
}
const cases = {
  page: [
    { table: 'items' },
    'SELECT * FROM "items" LIMIT 101 OFFSET ?2',
    [null, 0],
  ],
  lookup: [
    { table: 'items', field: 'id', op: 1, value: '1042' },
    'SELECT * FROM "items" WHERE "id" = ?1 LIMIT 101 OFFSET ?2',
    ['1042', 0],
  ],
  scan: [
    { table: 'items', field: 'name', op: 7, value: 'ZZZ' },
    'SELECT * FROM "items" WHERE instr("name", ?1) > 0 LIMIT 101 OFFSET ?2',
    ['ZZZ', 0],
  ],
}
for (const [name, [query, sql, bind]] of Object.entries(cases)) {
  const functions = [
    () => blood.query(query).rows,
    () =>
      db
        .selectArrays(sql, bind)
        .slice(0, 100)
        .map((row) =>
          row.map((x) =>
            typeof x === 'number'
              ? BigInt(x)
              : x instanceof Uint8Array
                ? { blob: x.length }
                : x,
          ),
        ),
  ]
  const times = [[], []]
  for (let i = 0; i < 35; i++) {
    const values = []
    for (const j of [i % 2, 1 - (i % 2)]) {
      const t = performance.now()
      values[j] = functions[j]()
      if (i >= 5) times[j].push(performance.now() - t)
    }
    assert.deepEqual(values[0], values[1])
  }
  summary.ms[name] = {}
  times.forEach((values, i) => {
    const sorted = values.slice().sort((a, b) => a - b)
    summary.ms[name][i ? 'sqlite' : 'blood'] = {
      median: (sorted[14] + sorted[15]) / 2,
      p95: sorted[28],
      samples: values,
    }
  })
}
db.close()
sqlite.wasm.dealloc(address)
fs.writeFileSync(
  'baseline/report.json',
  JSON.stringify(summary, null, 2) + '\n',
)
