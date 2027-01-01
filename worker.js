let session,
  api,
  last = 0,
  receivedFile = false,
  catalog,
  demo
const metadata = new Map()
// One immutable snapshot per worker. Keep at most eight bounded result
// pages (browse and SQL, LRU). Exports, metadata and the sample join always
// run independently.
const PAGE_CACHE_LIMIT = 8
const pages = new Map()
function remember(key, page) {
  pages.delete(key)
  pages.set(key, page)
  while (pages.size > PAGE_CACHE_LIMIT) pages.delete(pages.keys().next().value)
}
function cached(key) {
  if (!key || !pages.has(key)) return null
  const hit = pages.get(key)
  pages.delete(key)
  pages.set(key, hit)
  return hit
}
function pageKey(q) {
  return JSON.stringify([
    q.table,
    q.field,
    q.op,
    q.value,
    q.sort,
    q.dir,
    q.skip,
  ])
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
      await api.openFile(m.file)
      catalog = api.query({ action: 3 })
      const view = new DataView(head.buffer)
      return reply({
        ...catalog,
        pageSize: view.getUint16(16) === 1 ? 65536 : view.getUint16(16),
        pages: view.getUint32(28),
        encoding: view.getUint32(56),
      })
    }
    const q = m.request
    if ('compiled' in q) throw Error()
    if (q.action === 12) {
      const key = q.format ? null : JSON.stringify([12, q.sql, q.skip])
      const hit = cached(key)
      if (hit) return reply(hit)
      try {
        const compiled = api.select(q.sql, catalog.rows, q.skip, !!q.format)
        const out = api.query({ compiled, format: q.format })
        if (!q.format) {
          out.next = q.skip + 100
          out.previous = Math.max(0, q.skip - 100)
          remember(key, out)
        }
        return reply(out)
      } catch (err) {
        if (err instanceof WebAssembly.RuntimeError) throw err
        return reply({
          problem:
            err instanceof SyntaxError
              ? err.message
              : q.format
                ? 'Result exceeds the export budget or contains unsupported values.'
                : 'Query refused. Check names, supported expressions and result limits.',
        })
      }
    }
    if (q.action === 13) {
      const tables = []
      for (const [name, , allowed] of catalog.rows) {
        if (!allowed) {
          tables.push({ name, skipped: true })
          continue
        }
        try {
          const info = api.query({ table: name, op: 11 })
          const refs = api.query({ table: name, op: 10 })
          tables.push({
            name,
            cols: info.rows.map((r) => [r[1], r[2], !!r[5]]),
            refs: refs.rows.map((r) => [r[2], r[3], r[4]]),
            partial: info.more || refs.more,
          })
        } catch (e) {
          if (e instanceof WebAssembly.RuntimeError) throw e
          tables.push({ name, skipped: true })
        }
      }
      return reply({ tables })
    }
    if (q.action === 15) {
      if (!catalog.rows.some(([name, , ok]) => ok && name === q.table))
        throw Error()
      try {
        const pk = api
          .query({ op: 11, table: q.table })
          .rows.filter((row) => row[5] !== 0n)
        if (pk.length !== 1)
          return reply({
            unavailable: 'Choose a table with a single primary key.',
          })
        const r = api.query({ table: q.table })
        if (r.more)
          return reply({
            unavailable: 'This table exceeds the 100-row comparison budget.',
          })
        return reply({ ...r, key: r.cols.indexOf(pk[0][1]) })
      } catch (e) {
        if (e instanceof WebAssembly.RuntimeError) throw e
        return reply({ unavailable: 'This table could not be compared.' })
      }
    }
    if (q.action === 14) {
      if (
        !catalog.rows.some(([name, , ok]) => ok && name === q.table) ||
        !Number.isSafeInteger(q.skip) ||
        q.skip < 0 ||
        q.skip > 50000 ||
        typeof q.text !== 'string' ||
        q.text.length > 128
      )
        throw Error()
      try {
        const { cols, rows, more } = api.query({ table: q.table, skip: q.skip })
        const hits = []
        rows.forEach((row, i) => {
          const cell = row.findIndex(
            (v) =>
              v !== null &&
              typeof v !== 'object' &&
              String(v).toLowerCase().includes(q.text),
          )
          if (cell >= 0)
            hits.push([q.skip + i, cols[cell], String(row[cell]).slice(0, 120)])
        })
        return reply({ hits, more, count: rows.length })
      } catch (e) {
        if (e instanceof WebAssembly.RuntimeError) throw e
        return reply({ skipped: true })
      }
    }
    if (q.action === 16) {
      if (
        !catalog.rows.some(([name, , ok]) => ok && name === q.table) ||
        !Number.isInteger(q.op) ||
        q.op < 0 ||
        q.op > 8 ||
        typeof q.field !== 'string' ||
        q.field.length > 256 ||
        typeof q.value !== 'string' ||
        q.value.length > 1024
      )
        return reply(null, -4)
      try {
        if (!metadata.has(q.table)) {
          const info = api.query({ table: q.table, op: 11 })
          const refs = api.query({ table: q.table, op: 10 })
          if (info.more || refs.more) throw Error()
          metadata.set(q.table, { info, refs })
        }
        const { info } = metadata.get(q.table)
        if (q.op && !info.rows.some((r) => r[1] === q.field)) throw Error()
        return reply({ total: api.count(q) })
      } catch (e) {
        if (e instanceof WebAssembly.RuntimeError) throw e
        return reply(null, -4)
      }
    }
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
    const hit = cached(key)
    if (hit) return reply(hit)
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
      remember(key, out)
    }
    reply(out)
  } catch {
    reply(null, -4)
  }
}
