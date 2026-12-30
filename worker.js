let session,
  api,
  last = 0,
  receivedFile = false,
  catalog,
  demo
const metadata = new Map()
// One immutable snapshot per worker. Keep at most four bounded browse
// pages. Exports, metadata and the sample join always run independently.
const pages = new Map()
function pageKey(q) {
  return JSON.stringify([q.table, q.field, q.op, q.value, q.sort, q.dir, q.skip])
}
onmessage = async ({ data: m }) => {
  const { id, sid, v } = m
  if (v !== 1 || id <= last || (session && sid !== session)) return
  session = sid
  last = id
  const reply = (result, error) =>
    postMessage(
      { v, id, sid, result, error },
      result instanceof ArrayBuffer ? [result] : [],
    )
  try {
    if (m.module) {
      if (api) throw Error()
      api = engine(m.module)
      return reply(true)
    }
    if (m.file) {
      if (!api || receivedFile) throw Error()
      receivedFile = true
      demo = m.demo
      const head = new Uint8Array(await m.file.slice(0, 100).arrayBuffer())
      const rc = api.header(head, m.file.size)
      if (rc !== 1) return reply(null, rc)
      api.open(new Uint8Array(await m.file.arrayBuffer()))
      catalog = api.query({ action: 3 })
      return reply(catalog)
    }
    const q = m.request
    if (q.action === 8) return reply(api.query({ action: 8 }))
    if (q.action === 4 && demo) return reply(api.query(q))
    if (
      q.action ||
      q.op > 8 ||
      !catalog.rows.some(([name, , ok]) => ok && name === q.table)
    )
      return reply(null, -4)
    if (!metadata.has(q.table)) {
      const info = api.query({ table: q.table, op: 11 })
      const refs = api.query({ table: q.table, op: 10 })
      if (info.more || refs.more) throw Error()
      metadata.set(q.table, { info, refs })
    }
    const { info, refs } = metadata.get(q.table)
    if (q.structure) return reply({ info, refs })
    if (q.op && !info.rows.some((r) => r[1] === q.field)) throw Error()
    if (q.dir && !info.rows.some((r) => r[1] === q.sort)) throw Error()
    const key = q.format ? null : pageKey(q)
    if (key && pages.has(key)) {
      const hit = pages.get(key)
      pages.delete(key)
      pages.set(key, hit)
      return reply(hit)
    }
    const out = api.query(q)
    if (!q.format) {
      out.previous = api.page(q.skip, 1)
      out.next = api.page(q.skip, 2)
      out.links = []
      for (const [id, , table, field, target] of refs.rows) {
        const arity = refs.rows.filter((r) => r[0] === id).length
        const ok = catalog.rows.some(
          ([name, , allowed]) => allowed && name === table,
        )
        if (target && api.link(arity, 1, +ok))
          out.links.push({ table, field, target })
      }
      if (pages.size === 4) pages.delete(pages.keys().next().value)
      pages.set(key, out)
    }
    reply(out)
  } catch {
    reply(null, -4)
  }
}
