// One engine instance per worker. Never retain views across memory growth.
function engine(module) {
  const w = new WebAssembly.Instance(module, {}).exports
  w.__wasm_call_ctors?.()
  const ptr = w.blood_alloc(1048608, 16)
  // Growth replaces the backing buffer. Reuse the view only while it matches.
  let view
  function mem() {
    const buffer = w.memory.buffer
    if (view?.buffer !== buffer) view = new DataView(buffer)
    return view
  }
  const check = (code) => {
    if (code !== 1) throw Error('ABI ' + code)
  }
  const handle = () => mem().getBigUint64(ptr, true)
  const bytes = (p, n) => new Uint8Array(w.memory.buffer, p, n)
  const decoder = new TextDecoder('utf8', { fatal: true, ignoreBOM: true })
  const encoder = new TextEncoder()
  const SQL_OFF = ptr + 16,
    CAT_OFF = ptr + 16 + 8192,
    CAT_CAP = 32768,
    OUT_OFF = CAT_OFF + CAT_CAP,
    OUT_CAP = 32768
  let db
  function header(data, size) {
    bytes(ptr, data.length).set(data)
    return w.bsqlite_header(ptr, data.length, BigInt(size))
  }
  function select(sqlText, catalogRows, skip = 0, exporting = false) {
    if (typeof sqlText !== 'string')
      throw new SyntaxError('Use up to 8192 characters')
    const data = encoder.encode(sqlText)
    let sqlLen = data.length
    if (sqlLen <= 8192) bytes(SQL_OFF, sqlLen).set(data)
    else sqlLen = 8193
    let used = 0
    for (const row of catalogRows) {
      if (!row || !row[2]) continue
      const name = encoder.encode(row[0])
      if (used + 4 + name.length > CAT_CAP) throw Error('catalog length')
      const head = bytes(CAT_OFF + used, 4)
      const n = name.length
      head[0] = n & 255
      head[1] = (n >>> 8) & 255
      head[2] = (n >>> 16) & 255
      head[3] = (n >>> 24) & 255
      used += 4
      bytes(CAT_OFF + used, n).set(name)
      used += n
    }
    const skipValue =
      Number.isInteger(skip) && skip >= 0 && skip <= 10000 ? BigInt(skip) : -1n
    const n = w.bsqlite_select(
      SQL_OFF,
      sqlLen,
      CAT_OFF,
      used,
      skipValue,
      exporting ? 1 : 0,
      OUT_OFF,
      OUT_CAP,
    )
    if (n >= 0) return decoder.decode(bytes(OUT_OFF, n))
    let m = 0
    const buf = bytes(OUT_OFF, OUT_CAP)
    while (m < OUT_CAP && buf[m] !== 0) m++
    const message = m ? decoder.decode(buf.subarray(0, m)) : ''
    if (n === -1) throw new SyntaxError(message || 'Unsupported SELECT syntax')
    throw Error(message || 'Query refused')
  }
  function open(image) {
    const p = w.blood_alloc(image.length, 16)
    bytes(p, image.length).set(image)
    check(w.bsqlite_open_image(p, image.length, 1, ptr))
    db = handle()
    w.blood_free(p, image.length)
  }
  async function openFile(file) {
    // A single WASM image, fed by short-lived 1 MiB slices.
    const size = file.size,
      p = w.blood_alloc(size, 16)
    if (!p) throw Error('allocation')
    try {
      for (let start = 0; start < size; start += 1048576) {
        const data = await file.slice(start, start + 1048576).arrayBuffer()
        if (data.byteLength !== Math.min(size - start, 1048576))
          throw Error('short read')
        bytes(p + start, data.byteLength).set(new Uint8Array(data))
      }
      check(w.bsqlite_open_image(p, size, 1, ptr))
      db = handle()
    } finally {
      w.blood_free(p, size)
    }
  }
  function query({
    compiled,
    action = 0,
    key = 0n,
    table = '',
    field = '',
    op = 0,
    value = '',
    sort = '',
    dir = 0,
    skip = 0,
    format,
  }) {
    let cursor = ptr + 16
    function put(str) {
      const data = encoder.encode(str)
      if (data.length > 4096) throw Error('length')
      const p = cursor
      bytes(p, data.length).set(data)
      cursor += data.length
      return [p, data.length]
    }
    if (compiled) {
      const data = encoder.encode(compiled)
      if (data.length > 32768) throw Error('length')
      bytes(ptr + 16, data.length).set(data)
      check(w.bsqlite_read_query(db, ptr + 16, data.length, ptr))
    } else if (action) check(w.bsqlite_view(db, action, key, ptr))
    else
      check(
        w.bsqlite_browse(
          db,
          ...put(table),
          ...put(field),
          op,
          ...put(value),
          ...put(sort),
          dir,
          BigInt(format ? 0 : skip),
          format ? 1 : 0,
          ptr,
        ),
      )
    const s = handle()
    function text(fn, i) {
      check(fn(s, i, ptr + 16, 4096, ptr))
      return decoder.decode(bytes(ptr + 16, Number(handle())))
    }
    try {
      if (format) {
        const n = w.bsqlite_download(s, format, ptr + 16, 1048576)
        if (n <= 0) throw Error('export')
        return bytes(ptr + 16, n).slice().buffer
      }
      check(w.bsqlite_column_count(s, ptr))
      const count = mem().getUint32(ptr, true)
      if (count > 128) throw Error('width')
      const cols = Array.from({ length: count }, (_, i) =>
        text(w.bsqlite_column_name, i),
      )
      const rows = []
      let budget = 900000
      for (;;) {
        const code = w.bsqlite_step(s)
        if (code === 101) return { cols, rows, more: false }
        if (code !== 100) throw Error('step ' + code)
        if (rows.length === (op === 11 ? 128 : 100)) {
          if (action === 3) throw Error('catalog limit')
          return { cols, rows, more: true }
        }
        const row = cols.map((_, i) => {
          check(w.bsqlite_column_type(s, i, ptr))
          budget -= 32
          switch (mem().getUint32(ptr, true)) {
            case 1:
              check(w.bsqlite_column_int64(s, i, ptr))
              return mem().getBigInt64(ptr, true)
            case 2:
              check(w.bsqlite_column_double(s, i, ptr))
              return mem().getFloat64(ptr, true)
            case 3: {
              const v = text(w.bsqlite_column_text, i)
              budget -= v.length * 2
              return v
            }
            case 4: {
              const rc = w.bsqlite_column_blob(s, i, ptr + 16, 4096, ptr)
              check(rc)
              const blob = Number(handle())
              if (blob > 4096) throw Error('blob')
              budget -= blob
              return { blob, data: bytes(ptr + 16, blob).slice() }
            }
            case 5:
              return null
            default:
              throw Error('unsupported')
          }
        })
        if (budget < 0) throw Error('page limit')
        if (action === 3) {
          cursor = ptr + 16
          row.push(w.bsqlite_simple(...put(row[1])) === 1)
        }
        rows.push(row)
      }
    } finally {
      check(w.bsqlite_finalize(s))
    }
  }
  function count({ table = '', field = '', op = 0, value = '' } = {}) {
    let cursor = ptr + 16
    function put(str) {
      const data = encoder.encode(str)
      if (data.length > 4096) throw Error('length')
      const p = cursor
      bytes(p, data.length).set(data)
      cursor += data.length
      return [p, data.length]
    }
    const total = w.bsqlite_count(
      db,
      ...put(table),
      ...put(field),
      op,
      ...put(value),
    )
    if (typeof total !== 'bigint' || total < 0n) throw Error('count')
    return total
  }
  return {
    open,
    openFile,
    header,
    query,
    select,
    count,
    page: w.bsqlite_page,
    link: w.bsqlite_link,
  }
}
