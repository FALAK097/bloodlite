// Exercise the real worker router with a counting adapter. No production hooks.
const assert = require('node:assert/strict')
const vm = require('node:vm')
const fs = require('node:fs')
let calls = 0,
  reply,
  id = 0
const context = vm.createContext({
  postMessage: (message) => {
    reply = message
  },
  engine: () => ({
    header: () => 1,
    openFile: () => {},
    query: (q) => {
      if (q.action === 3)
        return {
          rows: [
            ['t', '', true],
            ['u', '', true],
          ],
        }
      if (q.op === 11)
        return {
          rows: [
            [0, 'x'],
            [1, 'y'],
          ],
        }
      if (q.op === 10) return { rows: [] }
      return { rows: [[++calls]] }
    },
    select: () => 'SELECT 1',
    page: () => 0,
  }),
})
vm.runInContext(fs.readFileSync('worker.js', 'utf8'), context)
async function send(payload) {
  reply = null
  await context.onmessage({
    data: { id: ++id, sid: 'session', v: 1, ...payload },
  })
  assert.equal(reply.id, id)
  return reply
}
async function test() {
  await send({ module: true })
  const file = new Blob(['image'])
  await send({ file })
  const base = {
    table: 't',
    skip: 0,
    field: 'x',
    op: 1,
    value: 'a',
    sort: 'x',
    dir: 1,
  }
  async function page(changes) {
    const { result, error } = await send({ request: { ...base, ...changes } })
    assert.equal(error, undefined)
    return result.rows[0][0]
  }
  const first = await page({})
  for (const change of [
    { skip: 100 },
    { field: 'y' },
    { op: 2 },
    { value: 'b' },
    { sort: 'y' },
    { dir: 2 },
    { table: 'u' },
  ]) {
    assert.notEqual(await page(change), first)
    assert.equal(await page({}), first)
  }
  assert.notEqual(await page({ format: 1 }), await page({ format: 1 }))
  for (let skip = 100; skip <= 800; skip += 100) await page({ skip })
  assert.notEqual(await page({}), first)
  // SQL result pages are cached by exact statement and offset, exports bypass.
  const sqlReq = (changes = {}) => ({ request: { action: 12, sql: 'SELECT 1', skip: 0, ...changes } })
  const firstSql = (await send(sqlReq())).result.rows[0][0]
  assert.equal((await send(sqlReq())).result.rows[0][0], firstSql)
  assert.notEqual((await send(sqlReq({ skip: 100 }))).result.rows[0][0], firstSql)
  assert.notEqual((await send(sqlReq({ format: 1 }))).result.rows[0][0], firstSql)
  assert.notEqual((await send(sqlReq({ format: 1 }))).result.rows[0][0], firstSql)
  assert.equal((await send({ file })).error, -4)
  console.log(
    'Worker page identity, LRU eviction, export bypass and isolation passed',
  )
}
test().catch((e) => {
  console.error(e)
  process.exitCode = 1
})
