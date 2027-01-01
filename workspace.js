// Workspace state (persisted locally while a database is open). All displayed database content uses text nodes.
let fileInfo,
  selection,
  drafts = [],
  historyList = [],
  draft = 0,
  graph,
  task = 0,
  comparison
const quoteId = (s) => '"' + s.replaceAll('"', '""') + '"'
const literal = (s) => "'" + s.replaceAll("'", "''") + "'"
const selectedTable = () => catalog[current]?.[0]
function snapshotWorkspace() {
  if (!active || !catalog.length) return null
  const savedStates = {}
  for (const [index, state] of states) {
    const name = state.table || catalog[index]?.[0]
    if (!name) continue
    const layout = state.layout
      ? {
          order: Array.isArray(state.layout.order) ? [...state.layout.order] : undefined,
          hidden: [...(state.layout.hidden || [])],
          pin: Number.isInteger(state.layout.pin) ? state.layout.pin : -1,
          widths: state.layout.widths ? { ...state.layout.widths } : undefined,
          windowed: typeof state.layout.windowed === 'boolean' ? state.layout.windowed : undefined,
          x: Number.isFinite(state.layout.x) ? state.layout.x : 0,
          y: Number.isFinite(state.layout.y) ? state.layout.y : 0,
        }
      : undefined
    savedStates[name] = {
      table: name,
      skip: Number.isInteger(state.skip) && state.skip >= 0 ? state.skip : 0,
      field: typeof state.field === 'string' ? state.field : '',
      op: Number.isInteger(state.op) ? state.op : 0,
      value: typeof state.value === 'string' ? state.value.slice(0, 1024) : '',
      sort: typeof state.sort === 'string' ? state.sort : '',
      dir: [0, 1, 2].includes(state.dir) ? state.dir : 0,
      layout,
    }
  }
  return {
    version: 1,
    currentTable: selectedTable(),
    tab,
    drafts: drafts.map((d) => String(d ?? '').slice(0, 8192)).slice(0, 12),
    historyList: historyList.map((d) => String(d ?? '').slice(0, 8192)).slice(0, 20),
    draft,
    sidebarCollapsed,
    states: savedStates,
  }
}
function restoreWorkspaceState(data) {
  if (!data || data.version !== 1) return false
  if (Array.isArray(data.drafts)) {
    const saved = data.drafts.filter((d) => typeof d === 'string').map((d) => d.slice(0, 8192)).slice(0, 12)
    drafts = saved.length ? saved : ['']
  }
  if (Array.isArray(data.historyList))
    historyList = data.historyList.filter((d) => typeof d === 'string').map((d) => d.slice(0, 8192)).slice(0, 20)
  draft = Number.isInteger(data.draft) ? Math.max(0, Math.min(drafts.length - 1, data.draft)) : 0
  if (typeof data.sidebarCollapsed === 'boolean') toggleSidebar(data.sidebarCollapsed)
  states = new Map()
  if (data.states && typeof data.states === 'object') {
    for (const [name, saved] of Object.entries(data.states)) {
      const index = catalog.findIndex((row) => row[0] === name)
      if (index < 0 || !saved || typeof saved !== 'object') continue
      let layout
      if (saved.layout && typeof saved.layout === 'object') {
        layout = {
          hidden: new Set(Array.isArray(saved.layout.hidden) ? saved.layout.hidden.filter(Number.isInteger) : []),
          pin: Number.isInteger(saved.layout.pin) ? saved.layout.pin : -1,
          x: Number.isFinite(saved.layout.x) ? saved.layout.x : 0,
          y: Number.isFinite(saved.layout.y) ? saved.layout.y : 0,
        }
        if (Array.isArray(saved.layout.order)) layout.order = saved.layout.order.filter(Number.isInteger)
        if (saved.layout.widths && typeof saved.layout.widths === 'object') layout.widths = saved.layout.widths
        if (typeof saved.layout.windowed === 'boolean') layout.windowed = saved.layout.windowed
      }
      states.set(index, {
        table: name,
        skip: Number.isInteger(saved.skip) && saved.skip >= 0 ? saved.skip : 0,
        field: typeof saved.field === 'string' ? saved.field : '',
        op: Number.isInteger(saved.op) && saved.op >= 0 && saved.op <= 8 ? saved.op : 0,
        value: typeof saved.value === 'string' ? saved.value.slice(0, 1024) : '',
        sort: typeof saved.sort === 'string' ? saved.sort : '',
        dir: [0, 1, 2].includes(saved.dir) ? saved.dir : 0,
        layout,
      })
    }
  }
  let index = catalog.findIndex((row) => row[0] === data.currentTable)
  if (index < 0) index = 0
  select(index)
  if (data.tab === 'structure' || data.tab === 'sql') switchTab(data.tab)
  if (typeof scheduleSaveUi === 'function') scheduleSaveUi()
  return true
}
function field(labelText, control) {
  const label = make('label', '', 'field')
  label.append(make('span', labelText, 'field-label'), control)
  return label
}
function clearWorkspace() {
  task++
  comparison?.terminate()
  comparison = null
  graph = selection = fileInfo = null
  drafts = []
  historyList = []
  draft = 0
  el('query').value = ''
  highlight()
  el('drafts').replaceChildren()
  syncSelects(el('drafts'))
  el('modal').classList.remove('large', 'palette')
  el('modal').onclose = null
}
function goPage(skip) {
  if (!source || !Number.isInteger(skip) || skip < 0) return
  if (tab === 'sql') refresh({ ...source, skip })
  else if (tab === 'data') change({ skip })
}
function countRows() {
  if (!source?.table) return
  const started = performance.now()
  el('status').textContent = 'Counting rows…'
  send(
    {
      request: {
        action: 16,
        table: source.table,
        field: source.field || '',
        op: source.op || 0,
        value: source.value || '',
      },
    },
    ({ total }) => {
      if (!active || !source) return
      const n = typeof total === 'bigint' ? total : BigInt(total)
      el('status').textContent =
        'Exact count · ' +
        n.toLocaleString() +
        ' rows' +
        (source.op ? ' matching filter' : '') +
        ' · ' +
        Math.round(performance.now() - started) +
        ' ms'
    },
  )
}
click('jump', () => {
  if (!source) return
  const n = make('input', '')
  n.type = 'number'
  n.min = '1'
  n.max = tab === 'sql' ? '10000' : '5000001'
  n.value = source.skip + 1
  n.inputMode = 'numeric'
  const field = make('label', '', 'field')
  field.append(make('span', 'Row number', 'field-label'), n)
  sheet(
    'Jump to row',
    make('p', 'Enter the first row number to display.', 'form-note'),
    field,
    button(
      'Go',
      (e) => {
        if (!n.value || !n.reportValidity()) return
        closeDialogs()
        goPage(Number(n.value) - 1)
      },
      'pointer',
      'primary',
    ),
  )
  n.focus()
  n.select()
})
function setupEditor() {
  if (!drafts.length)
    drafts.push(
      isDemo
        ? el('demoQuery').content.textContent.trim()
        : 'SELECT * FROM ' + quoteId(selectedTable()) + ' LIMIT 100;',
    )
  el('drafts').replaceChildren(
    ...drafts.map((_, i) => new Option('Query ' + (i + 1), i)),
  )
  el('drafts').value = String(draft)
  syncSelects(el('editor'))
  el('query').value = drafts[draft]
  highlight()
}
el('query').oninput = () => {
  drafts[draft] = el('query').value
  highlight()
  if (source?.sql) el('status').textContent = 'Previous result · run to refresh'
}
el('drafts').onchange = () => {
  draft = Number(el('drafts').value)
  switchTab('sql')
}
function newDraft(sql) {
  closeDialogs()
  if (drafts.length >= 12)
    return sheet('Query limit', make('p', 'Use one of the 12 open queries.'))
  draft = drafts.push(sql) - 1
  switchTab('sql')
  el('query').focus()
}
click('addQuery', () => newDraft(''))
click('closeQuery', () => {
  drafts.splice(draft, 1)
  if (!drafts.length) drafts.push('')
  draft = Math.min(draft, drafts.length - 1)
  switchTab('sql')
})
function selectedLineRange(value, start, end) {
  const lineStarts = [0]
  for (let i = 0; i < value.length; i++)
    if (value[i] === '\n') lineStarts.push(i + 1)
  const probe = end > start && value[end - 1] === '\n' ? end - 1 : end
  let first = 0,
    last = 0
  for (let i = 0; i < lineStarts.length; i++) {
    if (lineStarts[i] <= start) first = i
    if (lineStarts[i] <= probe) last = i
  }
  return { lineStarts, first, last }
}
function indentLines(input, outdent) {
  const value = input.value
  const start = input.selectionStart,
    end = input.selectionEnd
  const { lineStarts, first, last } = selectedLineRange(value, start, end)
  let result = '',
    lastIndex = 0,
    removedTotal = 0,
    removedFirst = 0
  for (let li = first; li <= last; li++) {
    const s = lineStarts[li]
    const e = li + 1 < lineStarts.length ? lineStarts[li + 1] : value.length
    result += value.slice(lastIndex, s)
    let line = value.slice(s, e)
    if (outdent) {
      let rem = 0
      while (rem < 2 && line[rem] === ' ') rem++
      if (!rem && line[0] === '\t') rem = 1
      removedTotal += rem
      if (li === first) removedFirst = rem
      line = line.slice(rem)
    } else {
      line = '  ' + line
    }
    result += line
    lastIndex = e
  }
  result += value.slice(lastIndex)
  let nextStart, nextEnd
  if (outdent) {
    if (start === end) {
      nextStart = nextEnd = Math.max(lineStarts[first], start - removedFirst)
    } else {
      nextStart = Math.max(lineStarts[first], start - removedFirst)
      nextEnd = Math.max(nextStart, end - removedTotal)
    }
  } else {
    nextStart = start + 2
    nextEnd = end + 2 * (last - first + 1)
  }
  input.value = result
  input.setSelectionRange(nextStart, nextEnd)
  input.oninput()
  return true
}
function autoIndentNewline(input) {
  const pos = input.selectionStart
  const before = input.value.slice(0, pos)
  const lineStart = before.lastIndexOf('\n') + 1
  const indent = before.slice(lineStart).match(/^[ \t]*/)?.[0] || ''
  input.setRangeText('\n' + indent, pos, input.selectionEnd, 'end')
  input.oninput()
}
el('query').onkeydown = (e) => {
  const input = e.target
  if (e.key === 'Tab') {
    if (e.shiftKey) {
      e.preventDefault()
      indentLines(input, true)
      return
    }
    const multi =
      input.selectionEnd > input.selectionStart &&
      input.value
        .slice(input.selectionStart, input.selectionEnd)
        .includes('\n')
    if (multi) {
      e.preventDefault()
      indentLines(input, false)
      return
    }
    const word = input.value
      .slice(0, input.selectionStart)
      .match(/[a-z_][a-z_0-9]*$/i)?.[0]
    if (!word) return
    const candidates = [
      'SELECT',
      'WHERE',
      'ORDER BY',
      'GROUP BY',
      'FROM',
      'COUNT',
      'DISTINCT',
      'JOIN',
      'LIMIT',
      'OFFSET',
      ...catalog.map((t) => t[0]),
      ...(result?.cols || []),
      ...(graph || []).flatMap((t) => t.cols?.map((c) => c[0]) || []),
    ]
    const completion = candidates.find(
      (v) =>
        v.length > word.length &&
        v.toLowerCase().startsWith(word.toLowerCase()) &&
        /^[\w ]+$/.test(v),
    )
    if (completion) {
      e.preventDefault()
      input.setRangeText(
        completion,
        input.selectionStart - word.length,
        input.selectionStart,
        'end',
      )
      input.oninput()
    }
    return
  }
  if (
    e.key === 'Enter' &&
    !e.shiftKey &&
    !e.ctrlKey &&
    !e.metaKey &&
    !e.altKey &&
    !e.isComposing &&
    input.selectionStart === input.selectionEnd
  ) {
    e.preventDefault()
    autoIndentNewline(input)
  }
}
for (const type of ['click', 'keyup', 'select', 'mouseup', 'focus'])
  el('query').addEventListener(type, () => highlight())
document.addEventListener('selectionchange', () => {
  if (document.activeElement === el('query')) highlight()
})
function runEditor() {
  const e = el('query')
  const sql = (
    e.value.substring(e.selectionStart, e.selectionEnd) || e.value
  ).trim()
  if (!sql) return e.focus()

  refresh({ action: 12, sql, skip: 0 })
}
click('history', () => {
  const list = make('div', '', 'query-list')
  if (!historyList.length) {
    const empty = make('div', '', 'inline-empty')
    empty.append(icon('history', 'icon-lg'), make('p', 'No successful queries yet.'))
    list.append(empty)
  } else {
    for (const sql of historyList)
      list.append(
        button(
          sql,
          () => {
            drafts[draft] = sql
            closeDialogs()
            switchTab('sql')
          },
          'history',
          'query-item',
        ),
      )
  }
  const toolbar = make('div', '', 'sheet-toolbar')
  toolbar.append(
    button(
      'Clear history',
      () => {
        historyList = []
        closeDialogs()
      },
      'trash',
      'ghost',
    ),
  )
  toolbar.firstChild.disabled = !historyList.length
  sheet(
    'Recent queries',
    make(
      'p',
      'Last 20 successful queries. Choose one to restore in this tab.',
      'form-note',
    ),
    toolbar,
    list,
  )
})
click('syntax', () => {
  const list = make('div', '', 'help-list')
  for (const [ic, text] of [
    ['database', 'One SELECT from simple tables. Use AS for aliases. INNER and LEFT JOIN with ON, WHERE, IN, LIKE, GROUP BY, HAVING, ORDER BY, LIMIT and OFFSET are supported. Up to 10,000 results, 100 per page.'],
    ['code', 'Functions include count, avg, sum, min, max, lower, upper, length, coalesce, json_extract and row_number() over (order by …). One non-recursive WITH clause and IN (SELECT …) are supported. No comments, writes or PRAGMA. Cancellation closes the snapshot.'],
    ['terminal', 'Editor keys: Tab completes a keyword, table or column at the word end, or indents selected lines by 2 spaces. Shift+Tab outdents selected lines. Enter keeps the current indentation. Matching parentheses highlight beside the cursor.'],
  ]) {
    const row = make('div', '', 'help-row wrap')
    const icWrap = make('span', '', 'help-icon')
    icWrap.append(icon(ic))
    row.append(icWrap, make('span', text, 'help-label'))
    list.append(row)
  }
  sheet('Supported SQL', list)
})
function withGraph(fn) {
  if (!active) return
  if (graph) return fn(graph)
  send({ request: { action: 13 } }, ({ tables }) => {
    graph = tables
    fn(tables)
  })
}
function menu(values, label) {
  const s = make('select', '')
  s.setAttribute('aria-label', label)
  s.append(...values.map((x) => new Option(x, x)))
  return s
}
click('insert', () =>
  withGraph((tables) => {
    const entries = tables.flatMap((t) =>
      t.skipped ? [] : [t.name, ...t.cols.map((c) => c[0])],
    )
    const list = menu([...new Set(entries)], 'Identifier')
    const field = make('label', '', 'field')
    field.append(make('span', 'Name', 'field-label'), list)
    sheet(
      'Insert identifier',
      make('p', 'Insert a quoted table or column name at the cursor.', 'form-note'),
      field,
      button(
        'Insert',
        () => {
          const e = el('query')
          closeDialogs()
          e.setRangeText(
            quoteId(list.value),
            e.selectionStart,
            e.selectionEnd,
            'end',
          )
          e.oninput()
          e.focus()
        },
        'insert',
        'primary',
      ),
    )
  }),
)
click('builder', () =>
  withGraph((tables) => {
    const available = tables.filter((t) => !t.skipped)
    if (!available.length) return sheet('No supported tables')
    const table = menu(
        available.map((t) => t.name),
        'Table',
      ),
      rows = make('div', '', 'condition-rows'),
      join = menu(['AND', 'OR'], 'Combine conditions')
    const sort = menu([], 'Sort column'),
      dir = menu(['ASC', 'DESC'], 'Direction')
    let filters = []
    function add() {
      if (filters.length >= 6) return
      const cols = available
        .find((t) => t.name === table.value)
        .cols.map((c) => c[0])
      const colSelect = menu(cols, 'Column'),
        op = menu(
          [
            '=',
            '!=',
            '>',
            '<',
            '>=',
            '<=',
            'contains',
            'IS NULL',
            'IS NOT NULL',
          ],
          'Operator',
        ),
        value = make('input', '')
      value.placeholder = 'Value'
      value.maxLength = 256
      value.setAttribute('aria-label', 'Condition value')
      const line = make('div', '', 'row condition-row')
      const item = { field: colSelect, op, value }
      filters.push(item)
      line.append(
        colSelect,
        op,
        value,
        button(
          'Remove',
          () => {
            line.remove()
            filters = filters.filter((x) => x !== item)
          },
          'trash',
          'ghost remove-cond',
        ),
      )
      rows.append(line)
      enhanceSelects(line)
      syncSelects(line)
      value.focus()
    }
    function resetForm() {
      filters = []
      rows.replaceChildren()
      sort.replaceChildren(
        new Option('No sorting', ''),
        ...available
          .find((t) => t.name === table.value)
          .cols.map((c) => new Option(c[0], c[0])),
      )
      syncSelects(sort)
    }
    if (available.some((t) => t.name === selectedTable()))
      table.value = selectedTable()
    table.onchange = resetForm
    resetForm()
    const top = make('div', '', 'form-grid')
    top.append(field('Table', table), field('Combine conditions', join))
    const conditionsHead = make('div', '', 'section-row')
    conditionsHead.append(
      make('span', 'Conditions', 'field-label'),
      button('Add condition', add, 'plus', 'secondary'),
    )
    const order = make('div', '', 'form-grid')
    order.append(field('Sort by', sort), field('Direction', dir))
    const actions = make('div', '', 'sheet-actions')
    actions.append(
      button(
        'Open in SQL',
        () => {
          let sql = 'SELECT * FROM ' + quoteId(table.value)
          if (filters.length)
            sql +=
              '\nWHERE ' +
              filters
                .map(({ field: f, op, value }) => {
                  const name = quoteId(f.value),
                    v = literal(value.value)
                  if (op.value === 'contains')
                    return 'INSTR(' + name + ', ' + v + ') > 0'
                  return (
                    name +
                    ' ' +
                    op.value +
                    (op.value.startsWith('IS') ? '' : ' ' + v)
                  )
                })
                .join(' ' + join.value + ' ')
          if (sort.value)
            sql += '\nORDER BY ' + quoteId(sort.value) + ' ' + dir.value
          newDraft(sql + ';')
        },
        'run',
        'primary',
      ),
    )
    sheet('Build query', top, conditionsHead, rows, order, actions)
    el('modal').classList.add('large')
  }),
)
el('modal').addEventListener('close', () => {
  if (!el('modal').open) {
    task++
    closeSelectMenu()
    el('modal').classList.remove('large', 'palette')
  }
})

function openInfoPage() {
  if (!fileInfo) return
  const { size, pages, pageSize, encoding } = fileInfo
  const view = {
    kind: 'info',
    title: 'Database info',
    icon: 'dbsettings',
    actions: [
      button(
        'Compare snapshot…',
        () => openCompare(() => openInfoPage()),
        'sync',
        'secondary',
      ),
      button(
        'Schema map',
        () => openMap(() => openInfoPage()),
        'map',
        'ghost page-extra',
      ),
    ],
    build(content) {
      const stats = make('div', '', 'stat-grid')
      for (const [label, value, ic] of [
        ['File size', size.toLocaleString() + ' bytes', 'file'],
        ['Tables', catalog.length.toLocaleString(), 'grid'],
        ['Header pages', pages.toLocaleString(), 'database'],
        ['Page size', pageSize + ' bytes', 'layout'],
        [
          'Encoding',
          encoding === 1 ? 'UTF-8' : 'Encoding ' + encoding,
          'code',
        ],
      ]) {
        const card = make('div', '', 'stat-card')
        const icWrap = make('span', '', 'stat-icon')
        icWrap.append(icon(ic))
        const text = make('div', '')
        text.append(make('span', label, 'stat-label'), make('strong', value))
        card.append(icWrap, text)
        stats.append(card)
      }
      const note = make('div', '', 'info-note')
      const noteHead = make('div', '', 'section-heading')
      noteHead.append(icon('database'), make('h3', 'Local snapshot'))
      note.append(
        noteHead,
        make(
          'p',
          'Blood bsqlite · read-only memory image · 100 MiB file limit · 384 MiB WASM ceiling',
        ),
        make(
          'p',
          'Local worker · eight cached result pages · no saved query history after close.',
        ),
        make(
          'p',
          'Files stay on this device. Nothing is uploaded and no data is stored in the browser.',
        ),
      )
      content.append(stats, note)
    },
  }
  openPage(view)
}
click('info', openInfoPage)

function openMap(back) {
  const view = {
    kind: 'map',
    title: 'Schema map',
    icon: 'map',
    back,
    actions: [
      button(
        'Other objects',
        () => openOther(() => openMap(back)),
        'doccode',
        'secondary',
      ),
    ],
    build(content) {
      const loading = make('div', '', 'page-loading')
      loading.append(icon('refresh', 'icon-lg spin'), make('p', 'Loading schema…'))
      content.append(loading)
    },
  }
  openPage(view)
  withGraph((tables) => {
    if (page !== view) return
    renderMap(view, tables, back)
  })
}
function renderMap(view, tables, back) {
  const content = el('pageContent')
  const header = make('div', '', 'page-tools')
  const searchWrap = make('div', '', 'search-field')
  searchWrap.append(icon('search'))
  const search = make('input', '', 'search-input')
  search.placeholder = 'Find a table or column'
  search.autocomplete = 'off'
  search.spellcheck = false
  search.setAttribute('aria-label', 'Find a table or column')
  searchWrap.append(search)
  const legend = make('span', '', 'page-note')
  legend.append(
    icon('info'),
    document.createTextNode(
      'PK marks a primary key · Select a foreign key to jump to its table',
    ),
  )
  header.append(searchWrap, legend)
  const board = make('div', '', 'board')
  const cards = new Map()
  function focus(name) {
    search.value = ''
    search.oninput()
    const card = cards.get(name)
    if (card) {
      card.scrollIntoView({ block: 'nearest' })
      card.querySelector('.entity-name')?.focus()
    }
  }
  tables.forEach(({ name, cols = [], refs = [], partial, skipped }) => {
    const card = make('section', '', 'entity')
    cards.set(name, card)
    const head = make('button', '', 'entity-name')
    head.type = 'button'
    head.append(icon('grid'), make('span', name))
    head.onclick = () => {
      closePage(false)
      const index = catalog.findIndex(([table]) => table === name)
      if (index >= 0) select(index)
    }
    card.append(head)
    if (skipped || partial) {
      const badge = make('span', skipped ? 'Metadata unavailable' : 'Partial metadata', 'badge muted')
      card.append(badge)
    }
    for (const [column, type, pk] of cols) {
      const row = make('div', '', 'entity-col' + (pk ? ' is-pk' : ''))
      const badge = make('span', pk ? 'PK' : '', 'pk-badge')
      row.append(
        badge,
        make('span', column, 'col-name'),
        make('span', type || '', 'col-type'),
      )
      card.append(row)
    }
    for (const [to, from, target] of refs) {
      const ref = make('button', '', 'entity-ref')
      ref.type = 'button'
      ref.setAttribute(
        'aria-label',
        from + ' references ' + to + '.' + (target || 'PK'),
      )
      ref.append(
        icon('link'),
        make('span', from, 'ref-from'),
        icon('right', 'ref-arrow'),
        make('span', to + '.' + (target || 'PK'), 'ref-to'),
      )
      ref.onclick = () => focus(to)
      card.append(ref)
    }
    board.append(card)
  })
  const empty = make('div', '', 'empty-state')
  const art = make('div', '', 'empty-art')
  art.append(icon('search', 'icon-xl'))
  empty.append(
    art,
    make('h3', 'No matching tables'),
    make('p', 'Try a different table or column name.'),
  )
  empty.hidden = true
  search.oninput = () => {
    const term = search.value.toLowerCase()
    let shown = 0
    for (const card of cards.values()) {
      card.hidden = !!term && !card.textContent.toLowerCase().includes(term)
      if (!card.hidden) shown++
    }
    empty.hidden = shown > 0
  }
  search.onkeydown = (e) => {
    if (e.key === 'Escape' && search.value) {
      e.preventDefault()
      e.stopPropagation()
      search.value = ''
      search.oninput()
    }
  }
  content.replaceChildren(header, board, empty)
  if (!tables.length) {
    board.hidden = true
    empty.hidden = false
    empty.querySelector('h3').textContent = 'No table metadata available'
    empty.querySelector('p').textContent =
      'This snapshot has no readable tables to map.'
  }
}
click('map', () => openMap())

function openOther(back) {
  const view = {
    kind: 'other',
    title: 'Other objects',
    icon: 'doccode',
    back,
    actions: [
      button(
        'Schema map',
        () => openMap(() => openOther(back)),
        'map',
        'secondary',
      ),
    ],
    build(content) {
      const loading = make('div', '', 'page-loading')
      loading.append(icon('refresh', 'icon-lg spin'), make('p', 'Loading objects…'))
      content.append(loading)
    },
  }
  openPage(view)
  send({ request: { action: 8 } }, ({ rows, more }) => {
    if (page !== view) return
    const content = el('pageContent')
    if (!rows.length) {
      const empty = make('div', '', 'empty-state')
      const art = make('div', '', 'empty-art')
      art.append(icon('view', 'icon-xl'))
      empty.append(
        art,
        make('h3', 'No other objects'),
        make('p', 'This database has no indexes, views or triggers.'),
      )
      content.replaceChildren(empty)
      return
    }
    const list = make('div', '', 'object-list')
    for (const [kind, name, owner, sql] of rows) {
      const card = make('article', '', 'object-card')
      const head = make('div', '', 'object-head')
      const kindText = String(kind)
      const badge = make('span', kindText, 'badge kind-' + kindText.toLowerCase())
      const title = make('strong', name, 'object-name')
      const ownerText = make('span', owner ? 'on ' + owner : '', 'object-owner')
      head.append(badge, title, ownerText)
      const code = make('pre', '', 'object-sql')
      code.append(make('code', sql || 'Unknown'))
      card.append(head, code)
      list.append(card)
    }
    content.replaceChildren(
      make(
        'p',
        rows.length +
          ' object' +
          (rows.length === 1 ? '' : 's') +
          ' · indexes, views and triggers' +
          (more ? ' · only the first 100 objects are shown' : ''),
        'page-note',
      ),
      list,
    )
  })
}
click('schema', () => openOther())

function openSearchPage() {
  if (!active) return
  const view = {
    kind: 'search',
    title: 'Search all tables',
    icon: 'search-list',
    onClose() {
      task++
    },
    build(content) {
      const bar = make('div', '', 'page-tools')
      const searchWrap = make('div', '', 'search-field')
      searchWrap.append(icon('search'))
      const input = make('input', '', 'search-input')
      input.placeholder = 'Search across tables'
      input.maxLength = 100
      input.autocomplete = 'off'
      input.spellcheck = false
      input.setAttribute('aria-label', 'Search across tables')
      searchWrap.append(input)
      const status = make(
        'p',
        'Search text and numbers in ordinary tables.',
        'status-line',
      )
      status.setAttribute('role', 'status')
      const results = make('div', '', 'matches')
      const stop = button(
        'Stop',
        () => {
          task++
          status.textContent = 'Stopped · partial results'
          stop.hidden = true
        },
        'close',
        'secondary',
      )
      stop.hidden = true
      const searchBtn = button('Search', run, 'search', 'primary')
      const actions = make('div', '', 'search-actions')
      actions.append(searchBtn, stop)
      bar.append(searchWrap, actions)
      content.append(bar, status, results)
      function run() {
        const text = input.value.toLowerCase(),
          ticket = ++task
        results.replaceChildren()
        if (!text) {
          status.textContent = 'Enter a search term'
          return
        }
        let index = 0,
          skip = 0,
          checked = 0,
          omitted = 0,
          found = 0,
          perTable = 0
        stop.hidden = false
        function step() {
          if (ticket !== task || page !== view) return
          while (index < catalog.length && !catalog[index][2]) {
            index++
            omitted++
          }
          if (index === catalog.length || found >= 100 || checked >= 50000) {
            status.textContent =
              (index < catalog.length || omitted || found >= 100
                ? 'Partial'
                : 'Complete') +
              ' · ' +
              found +
              ' matches · ' +
              checked +
              ' rows checked · ' +
              omitted +
              ' tables skipped or capped'
            stop.hidden = true
            return
          }
          const name = catalog[index][0]
          status.textContent =
            'Searching ' +
            name +
            ' · ' +
            checked +
            ' rows checked · ' +
            found +
            ' matches'
          send({ request: { action: 14, table: name, skip, text } }, (r) => {
            if (ticket !== task || page !== view) return
            if (r.skipped) omitted++
            checked += r.count || 0
            for (const [offset, col, value] of r.hits || []) {
              if (found >= 100 || perTable >= 10) break
              perTable++
              found++
              const table = index
              results.append(
                button(
                  name + ' · ' + col + ' · row ' + (offset + 1) + ' — ' + value,
                  () => {
                    task++
                    closePage(false)
                    const idx = catalog.findIndex(([t]) => t === name)
                    states.set(idx >= 0 ? idx : table, {
                      table: name,
                      skip: offset,
                    })
                    select(idx >= 0 ? idx : table)
                  },
                  'grid',
                  'result-item',
                ),
              )
            }
            if (r.more && perTable < 10) skip += 100
            else {
              if (perTable >= 10) omitted++
              index++
              skip = perTable = 0
            }
            step()
          })
        }
        step()
      }
      input.onkeydown = (e) => {
        if (e.key === 'Enter') run()
      }
      input.oninput = () => {
        task++
        stop.hidden = true
        results.replaceChildren()
        status.textContent = 'Press Enter to search'
      }
      input.focus()
    },
  }
  openPage(view)
}
click('find', openSearchPage)

let compareRun = 0
function openCompare(back) {
  let disposeCompare = () => {}
  const view = {
    kind: 'compare',
    title: 'Compare snapshot',
    icon: 'sync',
    back,
    onClose() {
      compareRun++
      disposeCompare()
      disposeCompare = () => {}
    },
    build(content) {
      const intro = make('div', '', 'sheet-summary compare-intro')
      const iconWrap = make('span', '', 'summary-icon')
      iconWrap.append(icon('upload', 'icon-lg'))
      const introText = make('div', '')
      introText.append(
        make('strong', 'Choose a snapshot to compare'),
        make(
          'p',
          'Compare ordinary table definitions without closing this database. Record comparison requires identical DDL, one primary key and at most 100 rows per table.',
          'form-note',
        ),
      )
      intro.append(iconWrap, introText)
      const pickerWrap = make('label', '', 'file-picker')
      const picker = make('input', '', 'file-input')
      picker.type = 'file'
      picker.setAttribute('aria-label', 'Choose snapshot file')
      const buttonText = make('span', '', 'file-picker-btn')
      buttonText.append(icon('upload'), make('span', 'Choose snapshot file…'))
      const fileName = make('span', '', 'file-picker-name')
      pickerWrap.append(picker, buttonText, fileName)
      const notice = make('div', '', 'page-notice error')
      notice.hidden = true
      const result = make('div', '', 'compare-result')
      content.append(intro, pickerWrap, notice, result)
      let timeout = null
      let other = null
      let finished = true
      const release = () => {
        clearTimeout(timeout)
        timeout = null
        if (other) {
          other.terminate()
          if (comparison === other) comparison = null
          other = null
        }
        finished = true
      }
      disposeCompare = release
      picker.onchange = () => {
        const file = picker.files[0]
        picker.value = ''
        if (!file) return
        release()
        const currentRun = ++compareRun
        notice.hidden = true
        result.replaceChildren()
        fileName.textContent = file.name
        const url = URL.createObjectURL(
          new Blob([workerSource], { type: 'text/javascript' }),
        )
        const worker = (comparison = new Worker(url))
        URL.revokeObjectURL(url)
        other = worker
        finished = false
        const token = crypto.randomUUID()
        const failCompare = () => {
          if (finished) return
          release()
          if (page === view && currentRun === compareRun) {
            picker.disabled = false
            notice.hidden = false
            notice.replaceChildren(
              icon('warning'),
              make(
                'span',
                'Comparison unavailable. Choose another supported standalone file.',
              ),
            )
            result.replaceChildren()
          }
        }
        timeout = setTimeout(failCompare, 5000)
        picker.disabled = true
        worker.onerror = failCompare
        worker.onmessage = ({ data: m }) => {
          if (
            finished ||
            worker !== other ||
            m.sid !== token ||
            currentRun !== compareRun ||
            page !== view
          )
            return
          if (m.error) return failCompare()
          if (m.id === 1)
            return worker.postMessage({ id: 2, sid: token, v: 1, file })
          clearTimeout(timeout)
          timeout = null
          const left = new Map(catalog.map(([k, v]) => [k, v])),
            right = new Map(m.result.rows.map(([k, v]) => [k, v]))
          const entries = []
          for (const name of new Set([...left.keys(), ...right.keys()])) {
            if (left.get(name) === right.get(name)) continue
            const diff = make('details', '', 'diff-item')
            const body = make('div', '', 'diff-body')
            body.append(
              make('span', 'Current', 'diff-label'),
              make('pre', left.get(name) || '—'),
              make('span', 'Selected', 'diff-label'),
              make('pre', right.get(name) || '—'),
            )
            diff.append(
              make(
                'summary',
                (!left.has(name)
                  ? 'Added'
                  : !right.has(name)
                    ? 'Removed'
                    : 'Changed') +
                  ' · ' +
                  name,
              ),
              body,
            )
            entries.push(diff)
          }
          const eligible = catalog
            .filter(([k, v, ok]) => ok && right.get(k) === v)
            .map((r) => r[0])
          const parts = [
            make(
              'p',
              entries.length +
                ' differences · current snapshot first, selected snapshot second. Record comparison requires identical DDL, one primary key and at most 100 rows per table.',
              'form-note',
            ),
          ]
          if (eligible.length) {
            const rowSection = make('div', '', 'compare-section')
            const table = menu(eligible, 'Compare table records')
            const rowNote = make('p', '', 'status-line')
            const rowResults = make('div', '', 'compare-rows')
            const compareBtn = button(
              'Compare rows',
              () => {
                const name = table.value
                compareBtn.disabled = true
                rowNote.textContent = 'Comparing…'
                rowResults.replaceChildren(rowNote)
                timeout = setTimeout(failCompare, 5000)
                const reply = ({ data: r }) => {
                  if (
                    finished ||
                    r.sid !== token ||
                    r.id !== 3 ||
                    page !== view ||
                    currentRun !== compareRun
                  )
                    return
                  if (r.error) return failCompare()
                  release()
                  picker.disabled = false
                  if (r.result.unavailable) {
                    rowNote.textContent = r.result.unavailable
                    return
                  }
                  send({ request: { action: 15, table: name } }, (currentPage) => {
                    if (page !== view || !rowNote.isConnected) return
                    if (currentPage.unavailable) {
                      rowNote.textContent = currentPage.unavailable
                      return
                    }
                    diffRows(rowNote, currentPage, r.result)
                  })
                }
                worker.onmessage = reply
                worker.postMessage({
                  id: 3,
                  sid: token,
                  v: 1,
                  request: { action: 15, table: name },
                })
              },
              'grid',
              'secondary',
            )
            const rowBar = make('div', '', 'compare-row-bar')
            rowBar.append(table, compareBtn)
            rowSection.append(rowBar, rowResults)
            parts.push(rowSection)
          }
          parts.push(...entries)
          result.replaceChildren(...parts)
          enhanceSelects(result)
          syncSelects(result)
          picker.disabled = false
        }
        worker.postMessage({ id: 1, v: 1, sid: token, module })
      }
    },
  }
  openPage(view)
}
function compareFile() {
  openCompare()
}
function saveBytes(name, data) {
  const url = URL.createObjectURL(
    new Blob([data], { type: 'application/octet-stream' }),
  )
  const link = document.createElement('a')
  link.href = url
  link.download = name
  link.click()
  setTimeout(() => URL.revokeObjectURL(url), 1000)
}
function enrichValue(pane, v) {
  if (typeof v === 'string' && /^\s*[\[{]/.test(v)) {
    if (v.length > 65536) {
      pane.append(make('small', 'JSON preview skipped · value exceeds 64 KiB.'))
    } else
      try {
        const value = JSON.parse(v)
        const details = make('details', '')
        details.append(
          make('summary', 'JSON preview · numbers may round'),
          make('pre', JSON.stringify(value, null, 2)),
        )
        pane.append(details)
      } catch {}
  }
  if (typeof v === 'bigint' && /^\d{10}(\d{3})?$/.test(String(v))) {
    pane.append(
      make(
        'small',
        'As Unix time · ' +
          new Date(Number(v) * (v < 10000000000n ? 1000 : 1)).toISOString(),
      ),
    )
  }
  if (v?.data) {
    const code = Array.from(v.data, (x) =>
      x.toString(16).padStart(2, '0'),
    ).join(' ')
    pane.append(
      make('pre', code, 'blob-hex'),
      button('Download bytes', () => saveBytes('cell.bin', v.data), 'export', 'secondary'),
    )
  }
}
function safeCell(v) {
  if (v === null) return ''
  if (typeof v === 'object') return 'base64:' + blobBase64(v.data)
  if (typeof v === 'string' && /^[\s=+@\-]|^[^\x20-\x7e]/.test(v))
    return "'" + v
  return String(v)
}
function asTSV(rows) {
  return rows
    .map((row) =>
      row.map((v) => safeCell(v).replace(/[\r\n\t]/g, ' ')).join('\t'),
    )
    .join('\n')
}
function typedRow(row) {
  return row.map((v) =>
    v === null
      ? null
      : typeof v === 'bigint'
        ? { integer: String(v) }
        : typeof v === 'string'
          ? { text: v }
          : typeof v === 'number'
            ? { real: String(v) }
            : { base64: blobBase64(v.data) },
  )
}
function selectedRowRange() {
  if (!result || !selection || !result.rows.length) return null
  if (selection.table && !selection.table.isConnected) return null
  const { y, endY, x, endX } = selection
  const firstRow = Math.max(0, Math.min(y, endY))
  const lastRow = Math.min(result.rows.length - 1, Math.max(y, endY))
  if (
    !Number.isInteger(firstRow) ||
    !Number.isInteger(lastRow) ||
    firstRow > lastRow
  )
    return null
  const firstCol = Math.max(1, Math.min(x, endX))
  const lastCol = Math.max(1, Math.max(x, endX))
  if (!Number.isFinite(firstCol) || !Number.isFinite(lastCol)) return null
  return {
    rows: result.rows.slice(firstRow, lastRow + 1),
    firstRow,
    lastRow,
    firstCol,
    lastCol,
  }
}
function delimitedRows(cols, rows, delimiter) {
  const cell = (v) => {
    if (v === null) return ''
    const text = safeCell(v)
    if (text === '' || text.includes(delimiter) || /["\r\n]/.test(text))
      return '"' + text.replaceAll('"', '""') + '"'
    return text
  }
  return [cols, ...rows].map((row) => row.map(cell).join(delimiter)).join('\n')
}
function exportSelectedRows(format) {
  const range = selectedRowRange()
  if (!range) return false
  const { cols } = result
  const { rows } = range
  let name, text
  if (format === 'csv') {
    name = 'selected-rows.csv'
    text = delimitedRows(cols, rows, ',')
  } else if (format === 'tsv') {
    name = 'selected-rows.tsv'
    text = delimitedRows(cols, rows, '\t')
  } else if (format === 'json') {
    name = 'selected-rows.json'
    text = JSON.stringify({ cols, rows: rows.map(typedRow) }, null, 2)
  } else {
    name = 'selected-rows.jsonl'
    text = [
      JSON.stringify(cols),
      ...rows.map((row) => JSON.stringify(typedRow(row))),
    ].join('\n')
  }
  saveBytes(name, text)
  if (active)
    el('status').textContent =
      'Exported ' +
      rows.length +
      ' selected row' +
      (rows.length === 1 ? '' : 's') +
      ' · ' +
      format.toUpperCase()
  return true
}
function pageFormats() {
  const { cols, rows } = result
  const lines = rows.map((row) => JSON.stringify(typedRow(row)))
  const markdown = [cols, cols.map(() => '---'), ...rows]
    .map(
      (row) =>
        '| ' +
        row
          .map((v) =>
            safeCell(v)
              .replaceAll('\\', '\\\\')
              .replaceAll('|', '\\|')
              .replaceAll('<', '&lt;')
              .replace(/[\r\n]/g, ' '),
          )
          .join(' | ') +
        ' |',
    )
    .join('\n')
  const save = (ext, text) =>
    button(
      ext,
      () => {
        if (new Blob([text]).size > 1048576) return sheet('Page exceeds 1 MiB')
        saveBytes('page.' + ext, text)
      },
      'export',
      'secondary',
    )
  const actions = make('div', '', 'sheet-actions')
  actions.append(
    save('tsv', asTSV([cols, ...rows])),
    save('jsonl', [JSON.stringify(cols), ...lines].join('\n')),
    save('md', markdown),
  )
  sheet(
    'Export this page',
    make(
      'p',
      'Current page only, all columns. TSV flattens line breaks. JSON Lines uses a header array then typed rows. Markdown is plain text, review before publishing.',
      'form-note',
    ),
    actions,
  )
}
click('explore', () => {
  if (!result) return
  const { cols, rows } = result
  const column = menu(cols, 'Profile column'),
    panel = make('div', '', 'distribution')
  function update() {
    const values = rows.map((row) => row[column.selectedIndex]),
      counts = new Map()
    for (const v of values) {
      const k = typeof v + ':' + display(v)
      const item = counts.get(k) || { label: display(v), count: 0 }
      item.count++
      counts.set(k, item)
    }
    panel.replaceChildren(
      make(
        'p',
        rows.length +
          ' rows · ' +
          values.filter((x) => x === null).length +
          ' NULL · ' +
          counts.size +
          ' distinct previews',
        'status-line',
      ),
    )
    for (const { label, count } of [...counts.values()]
      .sort((a, b) => b.count - a.count)
      .slice(0, 12)) {
      const row = make('div', '', 'dist-row')
      const bar = make('meter', '')
      bar.max = rows.length
      bar.value = count
      row.append(
        make('label', label.slice(0, 90) + ' · ' + count),
        bar,
      )
      panel.append(row)
    }
  }
  column.onchange = update
  update()
  sheet(
    'Page distribution',
    make('p', 'Top 12 values on this page. BLOBs grouped by length.', 'form-note'),
    field('Column', column),
    panel,
  )
})
function markRange(table) {
  if (!selection || selection.table !== table) return
  const { y, x, endY, endX } = selection
  for (const row of table.tBodies[table.tBodies.length - 1].rows) {
    const i = Number(row.dataset.index)
    for (const cell of row.cells) {
      const j = Number(cell.dataset.col || 0)
      cell.classList.toggle(
        'chosen',
        i >= Math.min(y, endY) &&
          i <= Math.max(y, endY) &&
          j >= Math.min(x, endX) &&
          j <= Math.max(x, endX),
      )
    }
  }
}
async function copyRange() {
  if (!result || !selection) {
    const note = make('div', '', 'notice-card')
    const icWrap = make('span', '', 'summary-icon')
    icWrap.append(icon('copy', 'icon-lg'))
    note.append(
      icWrap,
      make(
        'p',
        'Click a cell, then Shift-click or use Shift and the arrow keys to select a rectangle. Click a row number to copy a record.',
      ),
    )
    return sheet('Select cells first', note)
  }
  const { y, x, endY, endX, ordered } = selection
  const indices = ordered.slice(Math.min(x, endX) - 1, Math.max(x, endX))
  const values = result.rows
    .slice(Math.min(y, endY), Math.max(y, endY) + 1)
    .map((row) => indices.map((j) => row[j]))
  try {
    await navigator.clipboard.writeText(asTSV(values))
    if (active)
      el('status').textContent =
        'Copied ' +
        values.length +
        ' × ' +
        indices.length +
        ' cells as protected TSV'
  } catch {
    if (active) sheet('Copy manually', make('pre', asTSV(values)))
  }
}
click('copy', copyRange)
function enhanceGrid(table, ordered, layout, resize) {
  table.onclick = (e) => {
    const cell = e.target.closest('td')
    if (!cell || cell.matches('.gap')) return
    const y = Number(cell.parentNode.dataset.index),
      x = Number(cell.dataset.col || 0)
    if (!e.shiftKey || selection?.table !== table)
      selection = { table, ordered, x: x || 1, y }
    selection.endX = x || ordered.length
    selection.endY = y
    markRange(table)
  }
  table.addEventListener('keydown', (e) => {
    if (!e.ctrlKey && !e.metaKey) return
    if (e.key.toLowerCase() === 'a') {
      e.preventDefault()
      selection = {
        table,
        ordered,
        x: 1,
        y: 0,
        endX: ordered.length,
        endY: result.rows.length - 1,
      }
      markRange(table)
    }
    if (e.key.toLowerCase() === 'c' && e.target.matches('td[data-col]')) {
      e.preventDefault()
      if (!selection) e.target.click()
      copyRange()
    }
  })
  const widths = (layout.widths ??= {})
  ordered.forEach((index, j) => {
    const th = table.tHead.rows[0].cells[j + 1]
    const columnName = th.dataset.name || th.textContent.trim() || 'column'
    if (tab === 'data') {
      th.draggable = true
      let from
      th.ondragstart = (e) => {
        layout.drag = index
        e.dataTransfer.setData('text/plain', 'column')
      }
      th.ondragend = () => delete layout.drag
      th.ondragover = (e) => {
        if (layout.drag !== undefined) {
          e.preventDefault()
          e.stopPropagation()
        }
      }
      th.ondrop = (e) => {
        if (layout.drag === undefined) return
        e.preventDefault()
        e.stopPropagation()
        from = layout.order.indexOf(layout.drag)
        const to = layout.order.indexOf(index)
        layout.order.splice(from, 1)
        layout.order.splice(to, 0, layout.drag)
        delete layout.drag
        render()
      }
    }
    const grip = make('span', '', 'grip')
    grip.title = 'Drag to resize · Arrow keys resize · double-click to reset'
    grip.tabIndex = 0
    grip.setAttribute('role', 'separator')
    grip.setAttribute('aria-orientation', 'vertical')
    grip.setAttribute('aria-label', 'Resize column ' + columnName)
    grip.setAttribute('aria-valuemin', '76')
    grip.setAttribute('aria-valuemax', '350')
    grip.setAttribute(
      'aria-valuenow',
      String(widths[index] || th.offsetWidth || 164),
    )
    const apply = (n) => {
      widths[index] = n
      th.style.width = th.style.minWidth = n + 'px'
      grip.setAttribute('aria-valuenow', String(n))
      if (table.isConnected) resize()
    }
    if (widths[index]) apply(widths[index])
    grip.onpointerdown = (e) => {
      e.preventDefault()
      grip.setPointerCapture(e.pointerId)
      const start = e.clientX,
        w = th.offsetWidth
      grip.onpointermove = (ev) =>
        apply(Math.max(76, Math.min(350, w + ev.clientX - start)))
      grip.onlostpointercapture = () => (grip.onpointermove = null)
    }
    grip.ondblclick = () => {
      delete widths[index]
      th.style.width = th.style.minWidth = ''
      resize()
      grip.setAttribute('aria-valuenow', String(th.offsetWidth || 164))
    }
    grip.onkeydown = (e) => {
      if (e.key !== 'ArrowLeft' && e.key !== 'ArrowRight') return
      e.preventDefault()
      e.stopPropagation()
      const current = widths[index] ?? th.offsetWidth ?? 164
      const next = Math.max(
        76,
        Math.min(350, current + (e.key === 'ArrowLeft' ? -8 : 8)),
      )
      apply(next)
    }
    th.append(grip)
  })
}
function editorCaret(text, pos) {
  const before = text.slice(0, pos)
  const lineStart = before.lastIndexOf('\n') + 1
  return { line: before.split('\n').length, col: pos - lineStart + 1 }
}
function bracketPairs(text) {
  const stack = [],
    pairs = new Map()
  let quote = ''
  for (let i = 0; i < text.length; i++) {
    const c = text[i]
    if (quote) {
      if (c === quote) {
        if (text[i + 1] === quote) i++
        else quote = ''
      }
      continue
    }
    if (c === "'" || c === '"') {
      quote = c
      continue
    }
    if (c === '(') stack.push(i)
    else if (c === ')') {
      const open = stack.pop()
      if (open !== undefined) {
        pairs.set(i, open)
        pairs.set(open, i)
      }
    }
  }
  return pairs
}
function renderGutter(text, activeLine) {
  const gutter = el('gutter')
  if (!gutter) return
  const count = text.split('\n').length
  if (gutter.childElementCount !== count) {
    const fragment = document.createDocumentFragment()
    for (let i = 1; i <= count; i++)
      fragment.append(make('span', String(i), 'gutter-line'))
    gutter.replaceChildren(fragment)
  }
  const lines = gutter.children
  for (let i = 0; i < lines.length; i++)
    lines[i].classList.toggle('active', i === activeLine - 1)
  gutter.scrollTop = el('query').scrollTop
}
function updateEditorStatus() {
  const input = el('query'),
    text = input.value
  const start = input.selectionStart ?? 0,
    end = input.selectionEnd ?? 0
  const { line, col } = editorCaret(text, start)
  const status = el('editorPos')
  if (status) {
    const selected = Math.max(0, end - start)
    status.textContent =
      'Ln ' + line + ', Col ' + col + (selected ? ' · ' + selected + ' sel' : '')
  }
  const gutter = el('gutter')
  if (gutter) {
    const lines = gutter.children
    for (let i = 0; i < lines.length; i++)
      lines[i].classList.toggle('active', i === line - 1)
    gutter.scrollTop = input.scrollTop
  }
}
// Highlight a text-only mirror. The native control owns selection and editing.
function highlight() {
  const input = el('query'),
    layer = el('highlight'),
    text = input.value
  const spans = []
  const tokenRe =
    /'(?:[^']|'')*'|"(?:[^"]|"")*"|\b(?:with|select|distinct|as|from|inner|left|join|on|where|and|or|like|in|group|order|by|having|limit|offset|asc|desc|is|not|null|over|partition|count|sum|avg|max|min)\b|\b\d+(?:\.\d+)?\b/gi
  let tokenMatch
  while ((tokenMatch = tokenRe.exec(text))) {
    const token = tokenMatch[0]
    spans.push({
      start: tokenMatch.index,
      end: tokenMatch.index + token.length,
      cls: /^['"]/.test(token)
        ? 'string'
        : /^\d/.test(token)
          ? 'number'
          : 'keyword',
    })
  }
  const cursor = input.selectionStart ?? 0
  let near = -1
  if (text[cursor] === '(' || text[cursor] === ')') near = cursor
  else if (text[cursor - 1] === '(' || text[cursor - 1] === ')') near = cursor - 1
  if (near >= 0) {
    const pairs = bracketPairs(text)
    if (pairs.has(near)) {
      spans.push({ start: near, end: near + 1, cls: 'bracket' })
      const other = pairs.get(near)
      spans.push({ start: other, end: other + 1, cls: 'bracket' })
    }
  }
  spans.sort((a, b) => a.start - b.start)
  const fragment = document.createDocumentFragment()
  let offset = 0
  for (const span of spans) {
    if (span.start < offset) continue
    if (span.start > offset) fragment.append(text.slice(offset, span.start))
    fragment.append(make('span', text.slice(span.start, span.end), span.cls))
    offset = span.end
  }
  fragment.append(text.slice(offset) + '\n')
  layer.replaceChildren(fragment)
  layer.scrollTop = input.scrollTop
  layer.scrollLeft = input.scrollLeft
  renderGutter(text, editorCaret(text, cursor).line)
  updateEditorStatus()
}
el('query').onscroll = () => {
  el('highlight').scrollTop = el('query').scrollTop
  el('highlight').scrollLeft = el('query').scrollLeft
  el('gutter').scrollTop = el('query').scrollTop
}
function runWithData(fn) {
  if (!active || !catalog[current]?.[2]) return
  if (tab === 'data' && result) return fn()
  pendingResultAction = fn
  if (tab !== 'data') {
    closePage(false)
    switchTab('data')
  } else if (!busy) refresh()
}
function commandMenu() {
  const groups = [
    { name: 'Actions', items: [] },
    { name: 'Databases', items: [] },
    { name: 'Tables', items: [] },
    { name: 'Tools', items: [] },
    { name: 'Queries', items: [] },
  ]
  const add = (groupName, item) =>
    groups.find((g) => g.name === groupName).items.push({
      group: groupName,
      ...item,
    })
  add('Actions', {
    label: 'Open another database…',
    icon: 'folder',
    keywords: 'file picker sqlite open snapshot switch',
    shortcut: 'Ctrl O',
    run: () => pick(),
  })
  if (active && typeof sessionFiles !== 'undefined')
    for (const entry of sessionFiles)
      add('Databases', {
        label: entry.name,
        icon: 'database',
        hint:
          currentFile && sessionKey(currentFile.file) === sessionKey(entry.file)
            ? 'Current'
            : Math.max(1, Math.round(entry.size / 1024)).toLocaleString() +
              ' KiB',
        keywords: 'database file switch session ' + entry.name,
        run: () => switchDatabase(entry),
      })
  add('Actions', {
    label: 'Explore Bookshop sample',
    icon: 'sparkles',
    keywords: 'demo sample bookshop example database',
    run: () => el('demo').click(),
  })
  if (active)
    add('Actions', {
      label: 'Close database',
      icon: 'trash',
      keywords: 'close session disconnect stop',
      run: () => requestClose(),
    })
  add('Actions', {
    label: 'Help',
    icon: 'help',
    keywords: 'keyboard shortcuts keys commands',
    shortcut: '?',
    run: () => help(),
  })
  add('Actions', {
    label: 'Toggle theme',
    icon: 'sun',
    keywords: 'theme dark light system appearance color',
    run: () => el('chrome').querySelector('button')?.click(),
  })
  add('Actions', {
    label: 'Toggle sidebar',
    icon: 'sidebar',
    keywords: 'sidebar panel explorer collapse expand hide show navigation',
    run: () => toggleSidebar(),
  })
  if (active) {
    add('Tools', {
      label: 'Data tab',
      icon: 'grid',
      keywords: 'table rows browse view data',
      run: () => {
        closePage(false)
        switchTab('data')
      },
    })
    add('Tools', {
      label: 'Structure tab',
      icon: 'layout',
      keywords: 'schema ddl columns definition table structure',
      run: () => {
        closePage(false)
        switchTab('structure')
      },
    })
    add('Tools', {
      label: 'SQL tab',
      icon: 'terminal',
      keywords: 'sql editor select',
      run: () => {
        closePage(false)
        switchTab('sql')
      },
    })
    add('Tools', {
      label: 'Filter',
      icon: 'filter',
      keywords: 'filter rows where condition column value',
      shortcut: '/',
      run: () =>
        runWithData(() => {
          closePage(false)
          el('filter').click()
        }),
    })
    add('Tools', {
      label: 'Columns',
      icon: 'columns',
      keywords: 'hide show pin layout column width visible',
      run: () =>
        runWithData(() => {
          closePage(false)
          el('columns').click()
        }),
    })
    add('Tools', {
      label: 'Explore',
      icon: 'explore',
      keywords: 'page distribution profile column values chart',
      disabled: !result || !result.rows.length,
      run: () => {
        closePage(false)
        el('explore').click()
      },
    })
    add('Tools', {
      label: 'Export',
      icon: 'export',
      keywords: 'download csv json jsonl tsv markdown save file',
      disabled: !result || !result.rows.length,
      run: () => {
        closePage(false)
        el('export').click()
      },
    })
    add('Tools', {
      label: 'Jump to row',
      icon: 'pointer',
      keywords: 'go page row number offset',
      disabled: !result,
      run: () => {
        closePage(false)
        el('jump').click()
      },
    })
    add('Tools', {
      label: 'Count rows',
      icon: 'database',
      keywords: 'count total rows exact filter number size',
      disabled: !source?.table,
      run: () => countRows(),
    })
    add('Tools', {
      label: 'Copy selection',
      icon: 'copy',
      keywords: 'copy cells clipboard tsv record',
      disabled: !result || !result.rows.length,
      run: () => {
        closePage(false)
        el('copy').click()
      },
    })
    for (const [label, format, ic, keywords] of [
      [
        'Export selected rows as CSV',
        'csv',
        'file',
        'download selection range copy spreadsheet csv',
      ],
      [
        'Export selected rows as TSV',
        'tsv',
        'grid',
        'download selection range copy spreadsheet tsv tab',
      ],
      [
        'Export selected rows as Typed JSON',
        'json',
        'doccode',
        'download selection range typed exact json',
      ],
      [
        'Export selected rows as JSON Lines',
        'jsonl',
        'file',
        'download selection range typed exact jsonl ndjson',
      ],
    ])
      add('Tools', {
        label,
        icon: ic,
        keywords,
        disabled: !selectedRowRange(),
        run: () => {
          closePage(false)
          exportSelectedRows(format)
        },
      })
    add('Tools', {
      label: 'Previous page',
      icon: 'left',
      keywords: 'back previous rows page',
      disabled: !result || !(source?.skip > 0),
      run: () => {
        closePage(false)
        el('prev').click()
      },
    })
    add('Tools', {
      label: 'Next page',
      icon: 'right',
      keywords: 'forward next rows page more',
      disabled: !result || !result.more,
      run: () => {
        closePage(false)
        el('next').click()
      },
    })
    add('Tools', {
      label: 'Schema map',
      icon: 'map',
      keywords: 'diagram graph tables relationships foreign keys',
      run: () => openMap(),
    })
    add('Tools', {
      label: 'Other objects',
      icon: 'doccode',
      keywords: 'indexes views triggers definitions schema',
      run: () => openOther(),
    })
    add('Tools', {
      label: 'Database info',
      icon: 'info',
      keywords: 'size pages encoding stats file details',
      run: () => openInfoPage(),
    })
    add('Tools', {
      label: 'Search all',
      icon: 'search-list',
      keywords: 'find text numbers across tables search',
      run: () => openSearchPage(),
    })
    add('Tools', {
      label: 'Compare snapshot…',
      icon: 'sync',
      keywords: 'diff compare file snapshot differences',
      run: () => openCompare(),
    })
    add('Queries', {
      label: 'History',
      icon: 'history',
      keywords: 'recent queries sql previous',
      run: () => {
        closePage(false)
        el('history').click()
      },
    })
    add('Queries', {
      label: 'Build query',
      icon: 'workflow',
      keywords: 'builder select where order conditions',
      run: () => {
        closePage(false)
        el('builder').click()
      },
    })
    add('Queries', {
      label: 'Insert identifier',
      icon: 'insert',
      keywords: 'table column name quote sql',
      run: () => {
        closePage(false)
        el('insert').click()
      },
    })
    add('Queries', {
      label: 'Run query',
      icon: 'play',
      keywords: 'execute select sql ctrl enter',
      shortcut: 'Ctrl Enter',
      run: () => {
        closePage(false)
        if (tab !== 'sql') switchTab('sql')
        el('run').click()
      },
    })
    add('Queries', {
      label: 'New query',
      icon: 'plus-circle',
      keywords: 'add tab query sql',
      run: () => {
        closePage(false)
        el('addQuery').click()
      },
    })
    add('Queries', {
      label: 'Close query',
      icon: 'close',
      keywords: 'remove tab query sql',
      disabled: !drafts.length && tab !== 'sql',
      run: () => {
        closePage(false)
        el('closeQuery').click()
      },
    })
    catalog.forEach(([name, , ok], index) => {
      const columns = new Set([
        ...(columnCache.get(name) || []),
        ...(graph?.find((t) => t.name === name)?.cols?.map((c) => c[0]) || []),
      ])
      add('Tables', {
        label: name,
        icon: 'grid',
        keywords: [...columns].join(' ') + ' table',
        hint: `${columns.size} col${columns.size === 1 ? '' : 's'}${ok ? '' : ' · unsupported'}`,
        run: () => {
          closePage(false)
          select(index)
        },
      })
    })
  }

  const searchWrap = make('div', '', 'palette-search')
  searchWrap.append(icon('search', 'icon-lg'))
  const input = make('input', '', 'palette-input')
  input.type = 'text'
  input.placeholder = 'Search tables, commands and actions…'
  input.setAttribute('aria-label', 'Search tables, commands and actions')
  input.autocomplete = 'off'
  input.spellcheck = false
  input.setAttribute('role', 'combobox')
  input.setAttribute('aria-controls', 'paletteList')
  input.setAttribute('aria-expanded', 'true')
  input.setAttribute('aria-autocomplete', 'list')
  searchWrap.append(input, make('kbd', 'Esc'))
  const listEl = make('div', '', 'palette-groups')
  listEl.id = 'paletteList'
  listEl.setAttribute('role', 'listbox')
  listEl.setAttribute('aria-label', 'Commands')
  let rendered = []
  let activeIndex = -1
  function setActive(index, scroll = true) {
    activeIndex = index
    rendered.forEach((entry, i) =>
      entry.el.classList.toggle('active', i === activeIndex),
    )
    const entry = rendered[activeIndex]
    if (entry) {
      entry.el.setAttribute('aria-selected', 'true')
      rendered.forEach((e, i) => {
        if (i !== activeIndex) e.el.setAttribute('aria-selected', 'false')
      })
      input.setAttribute('aria-activedescendant', entry.el.id)
      if (scroll) entry.el.scrollIntoView({ block: 'nearest' })
    } else {
      input.removeAttribute('aria-activedescendant')
    }
  }
  function move(delta) {
    if (!rendered.length) return
    let i = activeIndex
    for (let n = 0; n < rendered.length; n++) {
      i = (i + delta + rendered.length) % rendered.length
      if (!rendered[i].item.disabled) {
        setActive(i)
        return
      }
    }
  }
  function runEntry(entry) {
    if (!entry || entry.item.disabled) return
    closeDialogs()
    entry.item.run()
  }
  function scoreItem(item, raw, terms) {
    const label = item.label.toLowerCase()
    const keywords = (item.keywords || '').toLowerCase()
    const hint = (item.hint || '').toLowerCase()
    const group = (item.group || '').toLowerCase()
    const hay = [label, keywords, hint, group].join(' ')
    if (!terms.every((term) => hay.includes(term))) return -1
    if (!raw) return 0
    let score = 0
    if (label === raw) score += 1000
    else if (label.startsWith(raw)) score += 260
    else if (label.includes(raw)) score += 220
    const words = label.split(/[^a-z0-9_]+/).filter(Boolean)
    for (const term of terms) {
      if (words.includes(term)) score += 45
      else if (words.some((word) => word.startsWith(term))) score += 30
      else if (label.includes(term)) score += 20
      else if (keywords.includes(term)) score += 6
      else if (hint.includes(term)) score += 4
      else score += 1
    }
    return score
  }
  function render() {
    const previousLabel = rendered[activeIndex]?.item.label
    const raw = input.value.trim().toLowerCase()
    const terms = raw.split(/\s+/).filter(Boolean)
    rendered = []
    listEl.replaceChildren()
    groups.forEach((group) => {
      const scored = group.items
        .map((item, order) => ({
          item,
          order,
          score: scoreItem(item, raw, terms),
        }))
        .filter((entry) => entry.score >= 0)
      if (!scored.length) return
      if (raw)
        scored.sort((a, b) => b.score - a.score || a.order - b.order)
      const section = make('div', '', 'palette-group')
      section.setAttribute('role', 'group')
      section.setAttribute('aria-label', group.name)
      section.append(make('div', group.name, 'palette-group-title'))
      for (const { item, score } of scored) {
        const btn = make('button', '', 'palette-item')
        btn.type = 'button'
        btn.tabIndex = -1
        btn.setAttribute('role', 'option')
        if (item.disabled) {
          btn.disabled = true
          btn.setAttribute('aria-disabled', 'true')
        }
        if (item.icon) btn.append(icon(item.icon))
        btn.append(make('span', item.label, 'palette-label'))
        if (item.hint)
          btn.append(make('span', item.hint, 'palette-hint'))
        if (item.shortcut) btn.append(make('kbd', item.shortcut))
        const index = rendered.length
        btn.id = 'palette-item-' + index
        btn.addEventListener('mouseenter', () => {
          if (!item.disabled) setActive(index, false)
        })
        btn.addEventListener('click', () => runEntry(rendered[index]))
        rendered.push({ item, el: btn, score })
        section.append(btn)
      }
      listEl.append(section)
    })
    if (!rendered.length) {
      const empty = make('div', '', 'palette-empty')
      empty.append(
        icon('search-list', 'icon-xl'),
        make('p', 'No matching commands'),
        make('span', 'Try a table name, action or keyword.'),
      )
      listEl.append(empty)
      activeIndex = -1
      input.removeAttribute('aria-activedescendant')
      return
    }
    let next = -1
    if (raw) {
      let best = -Infinity
      rendered.forEach((entry, i) => {
        if (!entry.item.disabled && entry.score > best) {
          best = entry.score
          next = i
        }
      })
    } else {
      next = rendered.findIndex(
        (entry) => entry.item.label === previousLabel && !entry.item.disabled,
      )
    }
    if (next < 0)
      next = rendered.findIndex((entry) => !entry.item.disabled)
    if (next < 0) next = 0
    setActive(next, !!raw && next > 0)
  }
  input.oninput = render
  input.onkeydown = (e) => {
    if (e.key === 'ArrowDown') {
      e.preventDefault()
      move(1)
    } else if (e.key === 'ArrowUp') {
      e.preventDefault()
      move(-1)
    } else if (e.key === 'Home' || e.key === 'End') {
      e.preventDefault()
      if (e.key === 'Home') {
        const first = rendered.findIndex((entry) => !entry.item.disabled)
        if (first >= 0) setActive(first)
      } else {
        let last = -1
        for (let i = rendered.length - 1; i >= 0; i--)
          if (!rendered[i].item.disabled) {
            last = i
            break
          }
        if (last >= 0) setActive(last)
      }
    } else if (e.key === 'Enter') {
      e.preventDefault()
      runEntry(rendered[activeIndex])
    } else if (e.key === 'Escape') {
      e.preventDefault()
      e.stopPropagation()
      closeDialogs()
    }
  }
  sheet('Commands', searchWrap, listEl)
  el('modal').classList.add('palette')
  input.focus()
  render()
}
function diffRows(note, left, right) {
  const exact = (v) =>
    v === null
      ? 'NULL'
      : typeof v === 'object'
        ? safeCell(v)
        : typeof v + ':' + String(v)
  const index = (page) =>
    new Map(page.rows.map((row) => [exact(row[page.key]), row]))
  const a = index(left),
    b = index(right)
  if (
    left.key < 0 ||
    right.key < 0 ||
    a.has('NULL') ||
    b.has('NULL') ||
    a.size !== left.rows.length ||
    b.size !== right.rows.length
  ) {
    note.textContent = 'Keys must be unique and non-null.'
    return
  }
  const changes = []
  for (const key of new Set([...a.keys(), ...b.keys()])) {
    const before = a.get(key),
      after = b.get(key)
    const changed = left.cols.flatMap((col, i) => {
      if (before && after && exact(before[i]) === exact(after[i])) return []
      return [
        col +
          '  ' +
          (before ? exact(before[i]) : '—') +
          ' -> ' +
          (after ? exact(after[i]) : '—'),
      ]
    })
    if (!changed.length) continue
    const group = make('details', '')
    group.append(
      make(
        'summary',
        (!before ? 'Added' : !after ? 'Removed' : 'Changed') + ' · ' + key,
      ),
      make('pre', changed.join('\n')),
    )
    changes.push(group)
  }
  note.textContent =
    changes.length +
    ' record changes · ' +
    a.size +
    ' original rows · ' +
    b.size +
    ' selected rows'
  note.after(...changes)
}

// Move the same navigation into a native modal on compact displays so search,
// active table and keyboard focus stay synchronized with the desktop view.
const narrowScreen = matchMedia('(max-width:850px)')
function closeDrawer() {
  const drawer = el('drawer')
  if (drawer.open) drawer.close()
  if (drawer.contains(el('sidebar'))) el('app').prepend(el('sidebar'))
  el('browse').setAttribute('aria-expanded', 'false')
}
click('browse', () => {
  el('drawer').append(el('sidebar'))
  el('drawer').showModal()
  el('browse').setAttribute('aria-expanded', 'true')
  ;(
    el('objects').querySelector('button') ||
    el('drawer').querySelector('.close')
  )?.focus()
})
el('drawer').addEventListener('close', () => {
  if (!el('drawer').open) closeDrawer()
})
el('drawer').addEventListener('cancel', () => {
  el('browse').setAttribute('aria-expanded', 'false')
})
el('sidebar').addEventListener(
  'click',
  (e) => {
    if (e.target.closest('button') && el('drawer').open) closeDrawer()
  },
  true,
)
narrowScreen.addEventListener('change', closeDrawer)
click('commands', commandMenu)
function foldEditor(collapsed) {
  el('editor').classList.toggle('folded', collapsed)
  setLabel(el('fold'), collapsed ? 'Show editor' : 'Hide editor')
  setIcon(el('fold'), collapsed ? 'down' : 'up')
  el('fold').setAttribute('aria-expanded', String(!collapsed))
}
click('fold', () => foldEditor(!el('editor').classList.contains('folded')))
function setResultActions(available) {
  el('copy').disabled = el('explore').disabled =
    !available || !result.rows.length
  el('jump').disabled = !available
}
