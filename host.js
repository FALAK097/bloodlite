const el = (id) => document.getElementById(id)
const make = (tag, text, cls = '') =>
  Object.assign(document.createElement(tag), {
    textContent: text,
    className: cls,
  })
const button = (text, onclick) =>
  Object.assign(make('button', text), { onclick })
function bytes(str) {
  if (typeof Uint8Array.fromBase64 === 'function')
    return Uint8Array.fromBase64(str)
  const decoded = atob(str)
  const data = new Uint8Array(decoded.length)
  for (let i = 0; i < data.length; ++i) data[i] = decoded.charCodeAt(i)
  return data
}
const show = (id, visible = true) => (el(id).hidden = !visible)
const click = (id, fn) => (el(id).onclick = fn)
const closeDialogs = () =>
  document.querySelectorAll('dialog[open]').forEach((d) => d.close())
function sheet(title, ...nodes) {
  const d = el('modal')
  d.querySelector('h2').textContent = title
  el('content').replaceChildren(...nodes)
  if (!d.open) d.showModal()
}
for (const b of document.querySelectorAll('.close'))
  b.onclick = () => b.closest('dialog').close()
async function mountChrome() {
  const { instance } = await WebAssembly.instantiate(bytes(chromeBytes), {})
  const w = instance.exports
  w.__wasm_call_ctors?.()
  const p = w.blood_alloc(8192, 16),
    h = w.bw_open(p, 0)
  const apply = (n) => host.apply(new Uint8Array(w.memory.buffer, p, n))
  const host = createHost(el('chrome'), (slot) =>
    apply(w.bw_event(h, slot, p, 0, p, 8192)),
  )
  apply(w.bw_mount(h, p, 8192))
}
let module,
  worker,
  sid,
  serial = 0,
  timer,
  pristine = false,
  ready = false,
  active = false,
  isDemo = false,
  busy = false,
  opening = false,
  operation = 'Request'
let catalog = [],
  current,
  states = new Map(),
  result,
  source,
  tab
function reset() {
  closeDrawer()
  clearWorkspace()
  pristine = false
  serial++
  clearTimeout(timer)
  timer = null
  busy = opening = false
  operation = 'Request'
  worker?.terminate()
  worker = null
  active = false
  detachGrid()
  catalog = []
  states.clear()
  current = result = source = tab = null
  closeDialogs()
  for (const id of [
    'file',
    'grid',
    'objects',
    'content',
    'ddl',
    'status',
    'title',
    'field',
  ])
    el(id).replaceChildren()
  for (const id of ['record', 'related'])
    el(id).querySelector('div').replaceChildren()
  el('recordTitle').textContent = 'Row details'
  el('relatedTitle').textContent = 'Related record'
  el('count').title = el('count').textContent = ''
  el('search').value = ''
  el('filter').textContent = 'Filter'
  el('picker').value = el('value').value = ''
  show('activity', false)
  show('app', false)
  show('file', false)
  show('commands', false)
  show('noTables', false)
  el('mobileTitle').textContent = ''
  show('start')
}
function fail(message) {
  reset()
  if (!ready)
    return sheet(
      'This browser could not start the local engine.',
      button('Retry loading app', () => location.reload()),
    )
  sheet(
    'Viewer stopped',
    make('p', message),
    button('Choose another file', pick),
  )
}
function send(payload, done) {
  const id = ++serial
  clearTimeout(timer)
  busy = true
  operation = payload.file
    ? 'Open'
    : payload.request?.format
      ? 'Export'
      : payload.request?.action === 12
        ? 'Query'
        : payload.request?.action === 14
          ? 'Search'
          : payload.request?.action === 15
            ? 'Comparison'
            : 'Request'
  show('activity')
  timer = setTimeout(
    () => fail(operation + ' stopped. Your file is unchanged.'),
    5000,
  )
  worker.onmessage = ({ data: m }) => {
    if (m.id !== serial || m.sid !== sid || m.v !== 1) return
    clearTimeout(timer)
    timer = null
    busy = false
    show('activity', false)
    if (m.error) {
      if (active && m.error === -4 && payload.request?.format)
        return sheet(
          'Export unavailable',
          make(
            'p',
            'Only complete results up to 5,000 rows and 1 MiB with values up to 4 KiB per cell can be exported.',
          ),
        )
      if (active && payload.request?.action === 12) {
        if (tab === 'sql') foldEditor(false)
        el('status').textContent = 'Query unavailable'
        return sheet(
          'Query unavailable',
          make(
            'p',
            m.error === -4
              ? 'This query needs a feature unavailable here, or exceeds the preview limits.'
              : 'This snapshot is unsupported or damaged.',
          ),
        )
      }
      if (active && m.error === -4)
        return fail(
          'This object needs a feature unavailable here, or exceeds the preview limits.',
        )
      return fail(
        {
          '-1': 'This file is not a readable SQLite 3 snapshot. Encrypted files are unsupported.',
          '-2': 'This file exceeds the 16 MiB local limit.',
          '-3': 'Open a standalone database backup. Recent changes may be in a separate journal.',
        }[m.error] || 'This snapshot is unsupported or damaged.',
      )
    }
    if (m.result?.problem) {
      if (tab === 'sql') foldEditor(false)
      el('status').textContent = m.result.problem
      return sheet('Query unavailable', make('p', m.result.problem))
    }
    done(m.result)
  }
  worker.postMessage({ v: 1, id, sid, ...payload })
}
function startWorker(done) {
  sid = crypto.randomUUID()
  const url = URL.createObjectURL(
    new Blob([workerSource], { type: 'text/javascript' }),
  )
  worker = new Worker(url)
  URL.revokeObjectURL(url)
  const owner = worker
  worker.onerror = () => {
    if (worker === owner) fail('The local viewer stopped.')
  }
  send({ module }, done)
}
function load(file, demo = false) {
  if (!ready || !file || opening) return
  if (document.querySelector('dialog[open]')) return
  if (active && !confirm('Close database and discard this session?')) return
  // Only the boot probe can be handed off. A worker that has received a
  // file is always disposed, including during a pending or failed open.
  const reuse = pristine
  if (reuse) closeDialogs()
  else reset()
  pristine = false
  opening = true
  isDemo = demo
  const openFile = () =>
    send({ file, demo }, ({ rows, ...meta }) => {
      opening = false
      catalog = rows
      fileInfo = { ...meta, size: file.size }
      active = true
      show('start', false)
      show('app')
      show('file')
      show('commands')
      el('file').textContent = file.name + ' ▾'
      el('count').title = file.size.toLocaleString() + ' bytes'
      el('count').textContent = rows.length
      rows.forEach(([name], index) => {
        const b = button(name, () => select(index))
        b.dir = 'auto'
        el('objects').append(b)
      })
      if (rows.length) select(0)
      else {
        for (const id of ['jump', 'copy', 'explore']) show(id, false)
        show('tools', false)
        show('editor', false)
        show('tabs', false)
        show('ddl', false)
        show('prev', false)
        show('next', false)
        el('grid').append(
          make('p', 'No supported tables in this database'),
          button('Open another file', pick),
        )
      }
    })
  if (reuse) openFile()
  else startWorker(openFile)
}
function pick() {
  if (!ready) return
  closeDialogs()
  el('picker').click()
}
click('open', pick)
click('demo', () => load(new File([bytes(sample)], 'Bookshop.db'), true))
click('cancel', () =>
  fail(operation + ' stopped. Your file is unchanged.'),
)
el('picker').onchange = (e) => {
  const f = e.target.files[0]
  e.target.value = ''
  load(f)
}
const canDropFile = () =>
  ready && !opening && !document.querySelector('dialog[open]')
window.ondragover = (e) => {
  e.preventDefault()
  if (canDropFile()) document.body.classList.add('drag')
}
window.ondragleave = () => document.body.classList.remove('drag')
window.ondrop = (e) => {
  e.preventDefault()
  window.ondragleave()
  if (!canDropFile()) return
  const { files, items } = e.dataTransfer
  if (
    files.length !== 1 ||
    items.length !== 1 ||
    items[0].webkitGetAsEntry?.()?.isDirectory
  )
    return sheet(
      'Open one file',
      make('p', 'Choose a single standalone SQLite backup.'),
    )
  load(files[0])
}
function hasSessionWork() {
  return (
    busy ||
    drafts.some((d) => String(d ?? '').trim()) ||
    historyList.length > 0
  )
}
function requestClose() {
  if (!active) return reset()
  if (!hasSessionWork()) return reset()
  sheet(
    'Close database?',
    make('p', 'Close database and discard this session?'),
    button('Keep open', () => {
      closeDialogs()
      el('file').focus()
    }),
    button('Close database', () => {
      closeDialogs()
      reset()
    }),
  )
  Array.from(el('content').querySelectorAll('button'))
    .find((b) => b.textContent === 'Keep open')
    ?.focus()
}
function fileMenu() {
  sheet(
    'Database',
    make(
      'p',
      el('count').title +
        ' · ' +
        catalog.length +
        ' ordinary tables · bsqlite · Read-only',
    ),
    button('Open another file', pick),
    button('Close database', requestClose),
  )
}
click('file', fileMenu)
function help() {
  sheet(
    'Keyboard help',
    make(
      'pre',
      'Ctrl / ⌘ O     Open database\nCtrl / ⌘ K     Commands\nArrow keys     Move between cells\nEnter          Inspect row\nEscape         Go back\n?              Keyboard help',
    ),
  )
}
el('chrome').onclick = (e) => {
  if (e.target.closest('.help')) help()
  if (e.target.closest('.privacy'))
    sheet(
      'Privacy',
      make(
        'p',
        'This experimental build reads a memory copy in a local worker. Use trusted, standalone backups only. An external journal may contain newer changes. Your browser handles any downloads. The host receives normal page requests.',
      ),
      ...(active ? [button('Close database', requestClose)] : []),
    )
}
el('search').oninput = () => {
  for (const b of el('objects').children)
    b.hidden = !b.textContent
      .toLowerCase()
      .includes(el('search').value.toLowerCase())
  show('noTables', !el('objects').querySelector('button:not([hidden])'))
}
click('schema', () =>
  send({ request: { action: 8 } }, ({ rows, more }) => {
    const nodes = []
    for (const [kind, name, owner, sql] of rows)
      nodes.push(
        make('label', kind + ' · ' + name),
        make('pre', sql || 'Unknown'),
      )
    sheet(
      'Indexes, views and triggers',
      ...(nodes.length ? nodes : [make('p', 'No other objects')]),
      ...(more ? [make('p', 'Only the first 100 objects are shown.')] : []),
    )
  }),
)
function select(index) {
  current = index
  el('mobileTitle').textContent = catalog[index][0]
  if (!states.has(index))
    states.set(index, { table: catalog[index][0], skip: 0 })
  Array.from(el('objects').children).forEach((b, i) =>
    b.setAttribute(
      'aria-current',
      String(b.classList.toggle('active', i === index)),
    ),
  )
  switchTab(catalog[index][2] ? 'data' : 'structure')
}
function switchTab(name) {
  serial++
  clearTimeout(timer)
  show('activity', false)
  tab = name
  selection = null
  for (const id of ['jump', 'copy', 'explore']) show(id, name !== 'structure')
  result = source = null
  for (const t of ['data', 'structure', 'sql'])
    el(t).setAttribute(
      'aria-pressed',
      String(el(t).classList.toggle('active', tab === t)),
    )
  const [table, ddl, supported] = catalog[current]
  show('tabs')
  show('tools', tab !== 'structure')
  show('filter', tab === 'data')
  show('columns', tab === 'data')
  show('clear', false)
  show('ddl', tab === 'structure')
  show('editor', tab === 'sql')
  if (tab === 'sql') {
    foldEditor(false)
    setupEditor()
  }
  show('prev', false)
  show('next', false)
  setResultActions(false)
  el('ddl').textContent = ddl
  detachGrid()
  el('grid').replaceChildren()
  el('status').textContent = ''
  el('title').textContent = tab === 'sql' ? 'Query results' : table
  el('columns').disabled = el('export').disabled = el('filter').disabled = true
  if (!supported && tab !== 'sql') {
    el('status').textContent = 'Preview supports simple tables only.'
    return
  }
  if (tab === 'structure') {
    send({ request: { table, structure: true } }, ({ info, refs }) => {
      el('grid').append(make('h3', 'Columns'), metaTable(info))
      if (refs.rows.length)
        el('grid').append(make('h3', 'Foreign keys'), metaTable(refs))
    })
  }
  if (tab === 'data') refresh()
}
for (const name of ['data', 'structure', 'sql'])
  click(name, () => switchTab(name))
click('run', runEditor)
function refresh(request) {
  const { layout, ...q } = request || states.get(current)
  selection = null
  result = source = null
  setResultActions(false)
  el('status').textContent = 'Working…'
  const start = performance.now()
  detachGrid()
  el('grid').replaceChildren()
  el('columns').disabled = el('export').disabled = el('filter').disabled = true
  show('prev', false)
  show('next', false)
  send({ request: q }, (r) => {
    result = r
    source = q
    if (q.sql)
      historyList = [q.sql, ...historyList.filter((s) => s !== q.sql)].slice(
        0,
        20,
      )
    render()
    setResultActions(true)
    el('export').disabled = !r.rows.length
    el('columns').disabled = el('filter').disabled = false
    show('clear', !!q.op)
    el('filter').textContent = q.op
      ? q.field + ' ' + el('op').options[q.op - 1].text + ' ' + q.value
      : 'Filter'
    el('status').textContent =
      (r.rows.length
        ? 'Rows ' + (q.skip + 1) + '–' + (q.skip + r.rows.length)
        : '0 rows') +
      (r.more ? ' · More available' : '') +
      (q.sql && q.skip + r.rows.length >= 10000
        ? ' · 10,000 row limit reached'
        : '') +
      ' · ' +
      Math.round(performance.now() - start) +
      ' ms'
    show('prev', q.skip > 0)
    show('next', r.more)
    if (q.sql && narrowScreen.matches && r.rows.length && innerHeight < 650)
      foldEditor(true)
  })
}
function change(options) {
  if (states.get(current).layout) states.get(current).layout.y = 0
  Object.assign(states.get(current), { skip: 0 }, options)
  refresh()
}
click('next', () => goPage(result.next))
click('prev', () => goPage(result.previous))
click('clear', () => change({ op: 0, field: '', value: '' }))
click('filter', () => {
  el('field').replaceChildren(...result.cols.map((c) => new Option(c, c)))
  el('field').value = source.field || result.cols[0]
  el('op').selectedIndex = (source.op || 1) - 1
  el('value').value = source.value || ''
  el('op').onchange()
  el('filters').showModal()
  if (el('inputLabel').hidden) el('field').focus()
  else el('value').focus()
})
el('op').onchange = () => {
  show('inputLabel', ![4, 5].includes(el('op').selectedIndex))
  if (el('inputLabel').hidden && document.activeElement === el('value'))
    el('op').focus()
}
click('apply', () => {
  el('filters').close()
  change({
    field: el('field').value,
    op: el('op').selectedIndex + 1,
    value: el('inputLabel').hidden ? '' : el('value').value,
  })
})
el('value').onkeydown = (e) => {
  if (e.key === 'Enter') el('apply').click()
}
function display(v) {
  if (v === null) return 'NULL'
  if (typeof v === 'object') {
    const size = typeof v.blob === 'number' ? v.blob : (v.data?.length ?? 0)
    return (
      'BLOB · ' +
      (size >= 1024 ? (size / 1024).toFixed(1) + ' KiB' : size + ' B')
    )
  }
  if (typeof v === 'string' && !v.trim()) return JSON.stringify(v)
  return String(v)
}
function blobBase64(data) {
  let text = ''
  for (let i = 0; i < data.length; i += 0x8000)
    text += String.fromCharCode(...data.subarray(i, i + 0x8000))
  return btoa(text)
}
function metaTable({ cols, rows }) {
  const table = make('table', '')
  const head = table.createTHead().insertRow()
  for (const c of cols) head.append(make('th', c))
  for (const row of rows) {
    const tr = table.insertRow()
    for (const v of row) tr.insertCell().textContent = display(v)
  }
  return table
}
let gridObserver
function detachGrid() {
  gridObserver?.disconnect()
  gridObserver = null
  el('grid').onscroll = null
}
function render() {
  detachGrid()
  selection = null
  const { cols, rows } = result
  const state = tab === 'data' ? states.get(current) : {}
  const layout = (state.layout ??= { hidden: new Set(), pin: -1, x: 0, y: 0 })
  const order = (layout.order ??= cols.map((_, i) => i))
  const visible = order.filter((i) => !layout.hidden.has(i))
  const ordered = visible.sort(
    (a, b) => Number(b === layout.pin) - Number(a === layout.pin),
  )
  const table = make('table', '')
  table.setAttribute('aria-rowcount', rows.length + 1)
  table.setAttribute('aria-colcount', ordered.length + 1)
  function moveColumn(index, delta) {
    const pos = ordered.indexOf(index)
    const other = ordered[pos + delta]
    if (
      pos < 0 ||
      other === undefined ||
      index === layout.pin ||
      other === layout.pin
    )
      return
    const a = layout.order.indexOf(index),
      b = layout.order.indexOf(other)
    if (a < 0 || b < 0) return
    layout.order[a] = other
    layout.order[b] = index
    render()
    el('grid')
      .querySelector('th[data-column="' + index + '"] button')
      ?.focus()
  }
  const head = table.createTHead().insertRow()
  head.append(make('th', '#'))
  ordered.forEach((index) => {
    const name = cols[index]
    const th = make('th', '')
    th.dataset.column = index
    const dir = source.sort === name ? source.dir : 0
    if (tab === 'data') {
      const sortButton = button(name + ['', ' ↑', ' ↓'][dir], () =>
        change({ sort: name, dir: (dir + 1) % 3 }),
      )
      sortButton.title = 'Sort · Alt+Arrow keys to move column'
      sortButton.setAttribute('aria-keyshortcuts', 'Alt+ArrowLeft Alt+ArrowRight')
      sortButton.onkeydown = (e) => {
        if (!e.altKey || !['ArrowLeft', 'ArrowRight'].includes(e.key)) return
        e.preventDefault()
        e.stopPropagation()
        moveColumn(index, e.key === 'ArrowLeft' ? -1 : 1)
      }
      th.append(sortButton)
      th.setAttribute('aria-sort', ['none', 'ascending', 'descending'][dir])
    } else th.textContent = name
    if (index === layout.pin) th.className = 'pinned'
    head.append(th)
  })
  const windowed = layout.windowed ?? cols.length > 32
  const pane = el('grid')
  const rowHeight = matchMedia('(pointer: coarse)').matches ? 44 : 32
  const pinned = ordered[0] === layout.pin ? 1 : 0
  let first = -1,
    last = -1,
    left = -1,
    right = -1,
    edges = []
  const spacer = windowed ? table.createTBody() : null
  const body = table.createTBody()
  if (windowed) {
    table.classList.add('windowed')
    spacer.setAttribute('aria-hidden', 'true')
    spacer.insertRow()
  }
  function sizeColumns() {
    if (!windowed) return
    edges = [48]
    ordered.forEach((index, j) => {
      const width = layout.widths?.[index] || 164
      head.cells[j + 1].style.width = width + 'px'
      edges.push(edges[j] + width)
    })
    table.style.width = edges.at(-1) + 'px'
  }
  function paint(y, x = layout.x) {
    const begin = windowed
      ? Math.max(0, Math.min(rows.length - 1, Math.floor(y / rowHeight) - 4))
      : 0
    const end = windowed
      ? Math.min(
          rows.length,
          begin + Math.ceil(pane.clientHeight / rowHeight) + 10,
        )
      : rows.length
    let lo = pinned,
      hi = ordered.length
    if (windowed && ordered.length > 16) {
      const width = pane.clientWidth
      while (lo < hi - 1 && edges[lo + 1] < x - 164) lo++
      while (hi > lo + 1 && edges[hi - 1] > x + width + 164) hi--
    }
    if (first === begin && last === end && left === lo && right === hi) return
    const focused = body.contains(document.activeElement)
      ? document.activeElement
      : null
    const focusRow = focused?.parentNode.dataset.index,
      focusCol = focused?.dataset.col
    const sameColumns = lo === left && hi === right
    if (!sameColumns) body.replaceChildren()
    first = begin
    last = end
    left = lo
    right = hi
    if (windowed) {
      spacer.rows[0].style.height = begin * rowHeight + 'px'
      table.style.paddingBottom = (rows.length - end) * rowHeight + 'px'
    }
    // Keep overlapping rows in place. Horizontal gaps span the original
    // header tracks, so indices in the result never depend on mounted cells.
    while (body.rows.length && Number(body.rows[0].dataset.index) < begin)
      body.deleteRow(0)
    while (
      body.rows.length &&
      Number(body.rows[body.rows.length - 1].dataset.index) >= end
    )
      body.deleteRow(-1)
    function addRow(i, at) {
      const tr = body.insertRow(at)
      tr.dataset.index = i
      tr.setAttribute('aria-rowindex', i + 2)
      tr.insertCell().textContent = source.skip + i + 1
      function addCell(j) {
        const index = ordered[j],
          v = rows[i][index],
          cell = tr.insertCell(),
          shown = display(v)
        cell.textContent =
          shown.length > 256 ? shown.slice(0, 256) + '…' : shown
        cell.tabIndex = -1
        cell.dataset.col = j + 1
        cell.setAttribute('aria-colindex', j + 2)
        cell.dir = 'auto'
        if (v === null) cell.className = 'null'
        else if (typeof v === 'bigint' || typeof v === 'number')
          cell.className = 'num'
        if (index === layout.pin) cell.classList.add('pinned')
      }
      if (pinned) addCell(0)
      if (lo > pinned) {
        const gap = tr.insertCell()
        gap.colSpan = lo - pinned
        gap.className = 'gap'
        gap.setAttribute('aria-hidden', 'true')
      }
      for (let j = lo; j < hi; j++) addCell(j)
    }
    const kept = body.rows.length ? Number(body.rows[0].dataset.index) : begin
    for (let i = kept - 1; i >= begin; i--) addRow(i, 0)
    for (let i = begin + body.rows.length; i < end; i++) addRow(i, -1)
    if (focused && !focused.isConnected) {
      let rowEl = body.querySelector('tr[data-index="' + focusRow + '"]')
      if (!rowEl && body.rows.length)
        rowEl =
          Number(focusRow) < first
            ? body.rows[0]
            : body.rows[body.rows.length - 1]
      const target =
        rowEl?.querySelector('td[data-col="' + focusCol + '"]') ||
        rowEl?.querySelector('td[data-col]')
      if (target) {
        for (const cell of body.querySelectorAll('td[tabindex="0"]'))
          cell.tabIndex = -1
        target.tabIndex = 0
        target.focus({ preventScroll: true })
      }
    }
    const roving = body.querySelectorAll('td[tabindex="0"]')
    if (!roving.length) {
      const entry = body.querySelector('td[data-col]')
      if (entry) entry.tabIndex = 0
    } else {
      for (let i = 1; i < roving.length; i++) roving[i].tabIndex = -1
    }
    if (selection) markRange(table)
  }
  sizeColumns()
  paint(layout.y)
  table.onfocusin = (e) => {
    if (!e.target.matches('td[tabindex]')) return
    const old = body.querySelector('td[tabindex="0"]')
    if (old) old.tabIndex = -1
    e.target.tabIndex = 0
  }
  table.onkeydown = (e) => {
    const c = e.target
    if (!c.matches('td')) return
    const i = Number(c.parentNode.dataset.index),
      j = Number(c.dataset.col)
    const pos = {
      ArrowUp: [i - 1, j],
      ArrowDown: [i + 1, j],
      ArrowRight: [i, j + 1],
      ArrowLeft: [i, j - 1],
      Home: [i, 1],
      End: [i, ordered.length],
      PageDown: [i + 10, j],
      PageUp: [i - 10, j],
    }[e.key]
    if (pos) {
      e.preventDefault()
      const target = Math.max(0, Math.min(rows.length - 1, pos[0]))
      const col = Math.max(1, Math.min(ordered.length, pos[1]))
      if (windowed) {
        if (target < first || target >= last)
          pane.scrollTop = target * rowHeight
        if (col > pinned && (col <= left || col > right))
          pane.scrollLeft = Math.max(0, edges[col - 1] - edges[pinned])
        paint(pane.scrollTop, pane.scrollLeft)
      }
      if (!e.shiftKey || selection?.table !== table)
        selection = {
          table,
          ordered,
          x: e.shiftKey ? j : col,
          y: e.shiftKey ? i : target,
        }
      selection.endX = col
      selection.endY = target
      markRange(table)
      body.rows[target - first]
        ?.querySelector('td[data-col="' + col + '"]')
        ?.focus()
    }
    if (e.key === 'Enter') inspect(i)
  }
  table.ondblclick = (e) => {
    if (e.target.matches('td:not(.gap)'))
      inspect(Number(e.target.parentNode.dataset.index))
  }
  const repaint = () => {
    if (table.isConnected) paint(pane.scrollTop, pane.scrollLeft)
  }
  enhanceGrid(table, ordered, layout, () => {
    sizeColumns()
    repaint()
  })
  if (windowed) {
    gridObserver = new ResizeObserver(repaint)
    gridObserver.observe(pane)
  }
  el('grid').replaceChildren(table)
  el('grid').scrollTo(layout.x, layout.y)
  el('grid').onscroll = () => {
    if (table.isConnected) {
      layout.x = el('grid').scrollLeft
      layout.y = el('grid').scrollTop
      if (windowed) paint(layout.y)
    }
  }
  if (!rows.length) {
    const empty = make('div', '', 'empty-state')
    empty.append(
      make(
        'p',
        source.op
          ? 'No matching rows'
          : source.sql
            ? 'Query returned no rows'
            : 'This table has no rows',
      ),
    )
    if (source.op)
      empty.append(
        button('Clear filters', () =>
          change({ op: 0, field: '', value: '' }),
        ),
      )
    else if (!source.sql && tab === 'data' && catalog[current]?.[2])
      empty.append(button('View structure', () => switchTab('structure')))
    el('grid').append(empty)
  }
}
click('columns', () => {
  const state = states.get(current)
  const layout = state.layout
  const controls = result.cols.map((name, i) => {
    const line = make('div', '', 'choice')
    const box = make('input', '')
    box.type = 'checkbox'
    box.checked = !layout.hidden.has(i)
    box.setAttribute('aria-label', 'Show ' + name)
    box.onchange = () => {
      if (!box.checked && layout.hidden.size === result.cols.length - 1) {
        box.checked = true
        return
      }
      if (box.checked) layout.hidden.delete(i)
      else layout.hidden.add(i)
      render()
    }
    line.append(
      box,
      make('span', name),
      button(layout.pin === i ? 'Unpin' : 'Pin', () => {
        layout.pin = layout.pin === i ? -1 : i
        layout.hidden.delete(i)
        closeDialogs()
        render()
      }),
    )
    return line
  })
  sheet(
    'Visible columns',
    button(
      (layout.windowed ?? result.cols.length > 32)
        ? 'Render full page'
        : 'Use virtual rows',
      () => {
        layout.windowed = !(layout.windowed ?? result.cols.length > 32)
        layout.y = 0
        closeDialogs()
        render()
      },
    ),
    ...controls,
    button('Reset layout', () => {
      delete state.layout
      closeDialogs()
      render()
    }),
  )
})
function fields(dialog, cols, row) {
  const pane = el(dialog).querySelector('div')
  pane.replaceChildren()
  row.forEach((v, j) => {
    const type =
      v === null
        ? 'NULL'
        : { bigint: 'INTEGER', string: 'TEXT', number: 'REAL', object: 'BLOB' }[
            typeof v
          ]
    pane.append(make('label', cols[j] + ' · ' + type), make('pre', display(v)))
    enrichValue(pane, v)
    if (type !== 'NULL')
      pane.append(
        button('Copy exact value', async (e) => {
          if (
            type === 'TEXT' &&
            !confirm(
              'Raw text may contain spreadsheet formulas. Copy the exact text?',
            )
          )
            return
          if (
            type === 'BLOB' &&
            !confirm('Binary data copies as base64 text. Copy the exact bytes?')
          )
            return
          const b = e.currentTarget
          const text = type === 'BLOB' ? blobBase64(v.data) : String(v)
          try {
            await navigator.clipboard.writeText(text)
            b.textContent = 'Copied'
          } catch {
            b.textContent = 'Copy blocked · select the text above'
          }
        }),
      )
  })
  el(dialog).showModal()
  return pane
}
function inspect(i) {
  const row = result.rows[i]
  el('record').querySelector('h2').textContent =
    (source.table || 'Join') + ' · Row ' + (source.skip + i + 1)
  const pane = fields('record', result.cols, row)
  for (const link of result.links || []) {
    const value = row[result.cols.indexOf(link.field)]
    if (!['bigint', 'string'].includes(typeof value)) continue
    pane.append(
      button('View related record · ' + link.field + ' → ' + link.table, () => {
        send(
          {
            request: {
              table: link.table,
              field: link.target,
              op: 1,
              value: String(value),
              skip: 0,
            },
          },
          (r) => {
            if (!el('record').open) return
            el('relatedTitle').textContent =
              (source.table || 'Result') + ' › ' + link.table
            if (r.rows.length === 1) fields('related', r.cols, r.rows[0])
            else sheet('Referenced record unavailable')
          },
        )
      }),
    )
  }
}
click('export', () => {
  const download = (format) => {
    el('modal').close()
    send({ request: { ...source, format } }, (buffer) => {
      const url = URL.createObjectURL(new Blob([buffer]))
      const a = document.createElement('a')
      a.download = 'query-result.' + (format === 1 ? 'json' : 'csv')
      a.href = url
      a.click()
      setTimeout(() => URL.revokeObjectURL(url), 1000)
    })
  }
  sheet(
    'Export ' + (source.table || 'Bookshop join'),
    make(
      'p',
      (result.more || source.skip
        ? 'All matching rows'
        : result.rows.length + ' rows') +
        ' · Current order · ' +
        result.cols.join(', '),
    ),
    make(
      'p',
      'Export includes hidden columns in schema order. Complete results only. Limit of 5,000 rows and 1 MiB. Typed JSON tags integers, REALs, text, BLOBs (base64) and NULL explicitly; CSV shows BLOBs as base64: prefixes.',
    ),
    make(
      'p',
      'CSV uses blank fields for NULL and quoted empty strings. Protective prefixes change some text, including non-ASCII starts. Spreadsheet behavior varies. Use typed JSON for exact values.',
    ),
    button('Typed JSON', () => download(1)),
    button('CSV', () => download(2)),
    button('Page formats…', pageFormats),
  )
})
window.onkeydown = (e) => {
  if (document.querySelector('dialog[open]')) return
  const key = e.key.toLowerCase()
  if (e.key === '/' && e.target.matches('td') && tab === 'data') {
    e.preventDefault()
    el('filter').click()
    el('op').selectedIndex = 6
    el('op').onchange()
    el('value').focus()
    return
  }
  if (e.ctrlKey || e.metaKey) {
    if (key === 'enter' && tab === 'sql') {
      e.preventDefault()
      el('run').click()
    }
    if (key === 'o') {
      e.preventDefault()
      pick()
    }
    if (key === 'k') {
      e.preventDefault()
      commandMenu()
    }
  } else if (key === '?' && !e.target.matches('input,select,textarea')) help()
}
window.onpagehide = reset
async function compileEngine() {
  // Only the build-generated engine is compressed. Never pass input files here.
  const stream = new Blob([bytes(binary)])
    .stream()
    .pipeThrough(new DecompressionStream('gzip'))
  return WebAssembly.compile(await new Response(stream).arrayBuffer())
}
async function boot() {
  try {
    const pending = setTimeout(() => {
      el('open').textContent = 'Starting the local viewer…'
    }, 300)
    const [compiled] = await Promise.all([compileEngine(), mountChrome()])
    module = compiled
    if (WebAssembly.Module.imports(module).length) throw Error()
    startWorker(() => {
      clearTimeout(pending)
      pristine = true
      ready = true
      el('open').textContent = 'Open database'
      el('open').disabled = el('demo').disabled = false
    })
  } catch {
    sheet(
      'This browser could not start the local engine.',
      button('Retry loading app', () => location.reload()),
    )
  }
}
boot()
