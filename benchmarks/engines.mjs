// This runner has no connection to the product. All SQL comes from workloads.py.
import init from '@sqlite.org/sqlite-wasm'
import sqljs from 'sql.js'
import fs from 'node:fs'
import { gunzipSync } from 'node:zlib'
import assert from 'node:assert/strict'
import { createHash } from 'node:crypto'
const { cases, iterations, expected, path } = JSON.parse(
  fs.readFileSync(0, 'utf8'),
)
const image = new Uint8Array(fs.readFileSync(path))
const sqlite = await init(),
  c = sqlite.capi
const db = new sqlite.oo1.DB(':memory:')
const address = sqlite.wasm.allocFromTypedArray(image)
assert.equal(
  c.sqlite3_deserialize(
    db.pointer,
    'main',
    address,
    BigInt(image.length),
    BigInt(image.length),
    c.SQLITE_DESERIALIZE_READONLY,
  ),
  0,
)
const SQL = await sqljs(),
  js = new SQL.Database(image)
js.run('PRAGMA query_only=ON')
const jsVersion = js.exec('SELECT sqlite_version()')[0].values[0][0]
const script = fs.readFileSync(
  'dist/assets/' + fs.readdirSync('dist/assets').find((n) => n.endsWith('.js')),
  'utf8',
)
const payload = Buffer.from(script.match(/const binary="([^"]+)"/)[1], 'base64')
const binary = payload[0] === 0x1f ? gunzipSync(payload) : payload
const w = new WebAssembly.Instance(new WebAssembly.Module(binary)).exports
w.__wasm_call_ctors?.()
function check(n) {
  if (n !== 1) throw Error('ABI ' + n)
}
const p = w.blood_alloc(image.length + 65536, 16)
new Uint8Array(w.memory.buffer, p + 16, image.length).set(image)
check(w.bsqlite_open_image(p + 16, image.length, 1, p))
const mem = () => new DataView(w.memory.buffer),
  u64 = () => mem().getBigUint64(p, true)
const database = u64()
const td = new TextDecoder('utf8', { fatal: true }),
  enc = new TextEncoder()
function blood(sql) {
  const bytes = enc.encode(sql)
  assert(bytes.length <= 65536)
  new Uint8Array(w.memory.buffer, p + 16, bytes.length).set(bytes)
  check(w.bsqlite_prepare(database, p + 16, bytes.length, p))
  const s = u64()
  check(w.bsqlite_column_count(s, p))
  const len = mem().getUint32(p, true)
  return {
    step() {
      let rc = w.bsqlite_step(s)
      if (rc === 101) return false
      if (rc !== 100) throw Error('step ' + rc)
      return true
    },
    get() {
      const row = []
      for (let i = 0; i < len; i++) {
        check(w.bsqlite_column_type(s, i, p))
        switch (mem().getUint32(p, true)) {
          case 1: {
            check(w.bsqlite_column_int64(s, i, p))
            const x = mem().getBigInt64(p, true)
            if (BigInt(Number(x)) !== x) throw Error('precision')
            row.push(Number(x))
            break
          }
          case 2:
            check(w.bsqlite_column_double(s, i, p))
            row.push(mem().getFloat64(p, true))
            break
          case 3:
            check(w.bsqlite_column_text(s, i, p + 16, 4096, p))
            row.push(
              td.decode(new Uint8Array(w.memory.buffer, p + 16, Number(u64()))),
            )
            break
          case 5:
            row.push(null)
            break
          default:
            throw Error('unexpected type')
        }
      }
      return row
    },
    free() {
      check(w.bsqlite_finalize(s))
    },
  }
}
const engines = {
  blood,
  official: (sql) => {
    const st = db.prepare(sql)
    return {
      step: () => st.step(),
      get: () => st.get([]),
      free: () => st.finalize(),
    }
  },
  sqljs: (sql) => js.prepare(sql),
}
const now = () => performance.now()
function measure(fn, sql, expected) {
  const t = now(),
    st = fn(sql),
    prepared = now(),
    rows = []
  let first
  try {
    while (st.step()) {
      rows.push(st.get())
      if (rows.length === 1) first = now()
      if (rows.length > 10000) throw Error('over budget')
    }
  } finally {
    st.free()
  }
  const end = now(),
    encoded = JSON.stringify(rows),
    done = now()
  if (encoded !== expected) throw Error('incorrect result')
  return {
    prepare: prepared - t,
    first: first ? first - t : null,
    retrieve: end - prepared,
    total: end - t,
    json: done - end,
    rows_s: (rows.length * 1000) / (end - t),
    linear: w.memory.buffer.byteLength,
  }
}
const results = {
  versions: {
    official: c.sqlite3_libversion(),
    sqljs: jsVersion,
    binary: createHash('sha256').update(binary).digest('hex'),
  },
  queries: {},
}
for (const [key, sql] of Object.entries(cases)) {
  const oracle = JSON.stringify(expected[key])
  const entries = (results.queries[key] = {})
  const names = Object.keys(engines)
  for (const name of names) entries[name] = { samples: [] }
  for (let i = -1; i < iterations; i++) {
    names.push(names.shift())
    for (const name of names) {
      const entry = entries[name]
      if (entry.error) continue
      try {
        const value = measure(engines[name], sql, oracle)
        if (name !== 'blood') delete value.linear
        if (i >= 0) entry.samples.push(value)
        else entry.warmup = value
      } catch (e) {
        entry.error = String(e).slice(0, 150)
        entry.iteration = i
      }
    }
  }
  fs.writeFileSync(
    (process.env.RESULTS || 'benchmarks/results') + '/wasm.json',
    JSON.stringify(results),
  )
}
db.close()
sqlite.wasm.dealloc(address)
js.close()
check(w.bsqlite_close(database))
