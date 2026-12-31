// Session-only workspace. All displayed database content uses text nodes.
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
  el('modal').classList.remove('large')
  el('modal').onclose = null
}
function goPage(skip) {
  if (!source || !Number.isInteger(skip) || skip < 0) return
  if (tab === 'sql') refresh({ ...source, skip })
  else if (tab === 'data') change({ skip })
}
click('jump', () => {
  if (!source) return
  const n = make('input', '')
  n.type = 'number'
  n.min = '1'
  n.max = tab === 'sql' ? '10000' : '5000001'
  n.value = source.skip + 1
  sheet(
    'Jump to result',
    make('p', 'Enter the first row number to display.'),
    n,
    button('Go', () => {
      if (!n.value || !n.reportValidity()) return
      closeDialogs()
      goPage(Number(n.value) - 1)
    }),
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
el('query').onkeydown = (e) => {
  if (e.key !== 'Tab' || e.shiftKey) return
  const input = e.target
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
}
function runEditor() {
  const e = el('query')
  const sql = (
    e.value.substring(e.selectionStart, e.selectionEnd) || e.value
  ).trim()
  if (!sql) return e.focus()

  refresh({ action: 12, sql, skip: 0 })
}
click('history', () =>
  sheet(
    'Recent queries',
    make('p', 'Last 20 successful queries. Choose to restore in this tab.'),
    button('Clear history', () => {
      historyList = []
      closeDialogs()
    }),
    ...historyList.map((sql) =>
      button(sql, () => {
        drafts[draft] = sql
        closeDialogs()
        switchTab('sql')
      }),
    ),
  ),
)
click('syntax', () =>
  sheet(
    'Supported SQL',
    make(
      'p',
      'One SELECT from simple tables. Use AS for aliases. INNER and LEFT JOIN with ON, WHERE, IN, LIKE, GROUP BY, HAVING, ORDER BY, LIMIT and OFFSET are supported. Up to 10,000 results, 100 per page.',
    ),
    make(
      'p',
      'Functions include count, avg, sum, min, max, lower, upper, length, coalesce, json_extract and row_number() over (order by …). One non-recursive WITH clause and IN (SELECT …) are supported. No comments, writes or PRAGMA. Cancellation closes the snapshot.',
    ),
  ),
)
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
    sheet(
      'Insert identifier',
      list,
      button('Insert', () => {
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
      }),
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
      rows = make('div', ''),
      join = menu(['AND', 'OR'], 'Combine conditions')
    const sort = menu([], 'Sort column'),
      dir = menu(['ASC', 'DESC'], 'Direction')
    let filters = []
    function add() {
      if (filters.length >= 6) return
      const cols = available
        .find((t) => t.name === table.value)
        .cols.map((c) => c[0])
      const field = menu(cols, 'Column'),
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
      const line = make('div', '', 'row')
      const item = { field, op, value }
      filters.push(item)
      line.append(
        field,
        op,
        value,
        button('Remove', () => {
          line.remove()
          filters = filters.filter((x) => x !== item)
        }),
      )
      rows.append(line)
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
    }
    if (available.some((t) => t.name === selectedTable()))
      table.value = selectedTable()
    table.onchange = resetForm
    resetForm()
    sheet(
      'Build SELECT',
      table,
      make('label', 'Combine filters'),
      join,
      rows,
      button('+ Condition', add),
      make('label', 'Order results'),
      sort,
      dir,
      button('Open in SQL', () => {
        let sql = 'SELECT * FROM ' + quoteId(table.value)
        if (filters.length)
          sql +=
            '\nWHERE ' +
            filters
              .map(({ field, op, value }) => {
                const f = quoteId(field.value),
                  v = literal(value.value)
                if (op.value === 'contains')
                  return 'INSTR(' + f + ', ' + v + ') > 0'
                return (
                  f +
                  ' ' +
                  op.value +
                  (op.value.startsWith('IS') ? '' : ' ' + v)
                )
              })
              .join(' ' + join.value + ' ')
        if (sort.value)
          sql += '\nORDER BY ' + quoteId(sort.value) + ' ' + dir.value
        newDraft(sql + ';')
      }),
    )
    el('modal').classList.add('large')
  }),
)
el('modal').addEventListener('close', () => {
  if (!el('modal').open) {
    task++
    el('modal').classList.remove('large')
  }
})
click('info', () => {
  if (!fileInfo) return
  const { size, pages, pageSize, encoding } = fileInfo
  sheet(
    'Database info',
    make('p', size.toLocaleString() + ' bytes · ' + catalog.length + ' tables'),
    make(
      'p',
      pages.toLocaleString() +
        ' header pages · ' +
        pageSize +
        ' bytes per page · ' +
        (encoding === 1 ? 'UTF-8' : 'Encoding ' + encoding),
    ),
    make(
      'p',
      'Blood bsqlite · read-only memory image · 16 MiB file limit · 128 MiB WASM ceiling',
    ),
    make(
      'p',
      'Local worker · four cached pages · no saved query history after close.',
    ),
    button('Schema map', () => el('map').click()),
    button('Compare snapshot…', compareFile),
  )
})
click('map', () =>
  withGraph((tables) => {
    const board = make('div', '', 'board')
    const search = make('input', '')
    search.placeholder = 'Find a table or column'
    const cards = new Map()
    function focus(name) {
      search.value = ''
      search.oninput()
      const card = cards.get(name)
      if (card) {
        card.scrollIntoView({ block: 'nearest' })
        card.querySelector('button').focus()
      }
    }
    tables.forEach(({ name, cols = [], refs = [], partial, skipped }, i) => {
      const card = make('section', '', 'entity')
      cards.set(name, card)
      card.append(
        button(name, () => {
          closeDialogs()
          select(i)
        }),
      )
      if (skipped || partial)
        card.append(
          make('p', skipped ? 'Metadata unavailable' : 'Partial metadata'),
        )
      for (const [column, type, pk] of cols)
        card.append(
          make('div', (pk ? '◆ ' : '') + column + '  ' + (type || '')),
        )
      for (const [to, from, target] of refs)
        card.append(
          button(from + ' → ' + to + '.' + (target || 'PK'), () => focus(to)),
        )
      board.append(card)
    })
    search.oninput = () => {
      for (const card of cards.values())
        card.hidden = !card.textContent
          .toLowerCase()
          .includes(search.value.toLowerCase())
    }
    sheet(
      'Schema map',
      make(
        'p',
        '◆ Primary key · Follow an arrow to its referenced table, or choose a table to browse.',
      ),
      search,
      board,
    )
    el('modal').classList.add('large')
  }),
)
click('find', () => {
  if (!active) return
  const input = make('input', ''),
    results = make('div', '', 'matches'),
    status = make('p', 'Search text and numbers in ordinary tables.')
  input.placeholder = 'Search across tables'
  input.maxLength = 100
  input.autocomplete = 'off'
  const stop = button('Stop', () => {
    task++
    status.textContent = 'Stopped · partial results'
    stop.hidden = true
  })
  stop.hidden = true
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
      if (ticket !== task || !el('modal').open) return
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
        if (ticket !== task || !el('modal').open) return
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
                closeDialogs()
                states.set(table, { table: name, skip: offset })
                select(table)
              },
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
  sheet(
    'Search all tables',
    input,
    button('Search', run),
    stop,
    status,
    results,
  )
  input.focus()
})
function compareFile() {
  const picker = make('input', '')
  picker.type = 'file'
  picker.onchange = () => {
    const file = picker.files[0]
    picker.value = ''
    if (!file) return
    const url = URL.createObjectURL(
      new Blob([workerSource], { type: 'text/javascript' }),
    )
    const other = (comparison = new Worker(url))
    URL.revokeObjectURL(url)
    const token = crypto.randomUUID()
    let finished = false
    const dispose = () => {
      other.terminate()
      if (comparison === other) comparison = null
      finished = true
      clearTimeout(timeout)
    }
    const failCompare = () => {
      if (finished) return
      dispose()
      if (el('modal').open)
        sheet(
          'Comparison unavailable',
          make('p', 'Choose another supported standalone file, up to 16 MiB.'),
        )
    }
    let timeout = setTimeout(failCompare, 5000)
    picker.disabled = true
    el('modal').addEventListener('close', dispose, { once: true })
    other.onerror = failCompare
    other.onmessage = ({ data: m }) => {
      if (finished || other !== comparison || m.sid !== token) return
      if (m.error) return failCompare()
      if (m.id === 1)
        return other.postMessage({ id: 2, sid: token, v: 1, file })
      clearTimeout(timeout)
      const left = new Map(catalog.map(([k, v]) => [k, v])),
        right = new Map(m.result.rows.map(([k, v]) => [k, v]))
      const entries = []
      for (const name of new Set([...left.keys(), ...right.keys()])) {
        if (left.get(name) === right.get(name)) continue
        const diff = make('details', '')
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
          make('pre', left.get(name) || '—'),
          make('pre', right.get(name) || '—'),
        )
        entries.push(diff)
      }
      const eligible = catalog
        .filter(([k, v, ok]) => ok && right.get(k) === v)
        .map((r) => r[0])
      const fields = []
      if (eligible.length) {
        const table = menu(eligible, 'Compare table records')
        fields.push(
          table,
          button('Compare rows', () => {
            const name = table.value
            const note = make('p', 'Comparing…')
            sheet('Compare rows', note)
            timeout = setTimeout(failCompare, 5000)
            other.onmessage = ({ data: m }) => {
              if (finished || m.sid !== token || m.id !== 3) return
              if (m.error) return failCompare()
              dispose()
              if (m.result.unavailable) {
                note.textContent = m.result.unavailable
                return
              }
              send({ request: { action: 15, table: name } }, (currentPage) => {
                if (!note.isConnected) return
                if (currentPage.unavailable) {
                  note.textContent = currentPage.unavailable
                  return
                }
                diffRows(note, currentPage, m.result)
              })
            }
            other.postMessage({
              id: 3,
              sid: token,
              v: 1,
              request: { action: 15, table: name },
            })
          }),
        )
      }
      sheet(
        'Compare table definitions',
        make(
          'p',
          entries.length +
            ' differences · current snapshot first, selected snapshot second. Record comparison requires identical DDL, one primary key and at most 100 rows per table.',
        ),
        ...fields,
        ...entries,
      )
      el('modal').classList.add('large')
    }
    other.postMessage({ id: 1, v: 1, sid: token, module })
  }
  sheet(
    'Compare snapshot',
    make(
      'p',
      'Compare ordinary table definitions without closing this database.',
    ),
    picker,
  )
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
      make('pre', code),
      button('Download bytes', () => saveBytes('cell.bin', v.data)),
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
function pageFormats() {
  const { cols, rows } = result
  const lines = rows.map((row) =>
    JSON.stringify(
      row.map((v) =>
        v === null
          ? null
          : typeof v === 'bigint'
            ? { integer: String(v) }
            : typeof v === 'string'
              ? { text: v }
              : typeof v === 'number'
                ? { real: String(v) }
                : { base64: safeCell(v).slice(7) },
      ),
    ),
  )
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
    button(ext, () => {
      if (new Blob([text]).size > 1048576) return sheet('Page exceeds 1 MiB')
      saveBytes('page.' + ext, text)
    })
  sheet(
    'Export this page',
    make(
      'p',
      'Current page only, all columns. TSV flattens line breaks. JSON Lines uses a header array then typed rows. Markdown is plain text, review before publishing.',
    ),
    save('tsv', asTSV([cols, ...rows])),
    save('jsonl', [JSON.stringify(cols), ...lines].join('\n')),
    save('md', markdown),
  )
}
click('explore', () => {
  if (!result) return
  const { cols, rows } = result
  const column = menu(cols, 'Profile column'),
    panel = make('div', '')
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
      ),
    )
    for (const { label, count } of [...counts.values()]
      .sort((a, b) => b.count - a.count)
      .slice(0, 12)) {
      const bar = make('meter', '')
      bar.max = rows.length
      bar.value = count
      panel.append(make('label', label.slice(0, 90) + ' · ' + count), bar)
    }
  }
  column.onchange = update
  update()
  sheet(
    'Page distribution',
    make('p', 'Top 12 values on this page. BLOBs grouped by length.'),
    column,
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
  if (!result || !selection)
    return sheet(
      'Select cells first',
      make(
        'p',
        'Click a cell, then Shift-click or use Shift and the arrow keys to select a rectangle. Click a row number to copy a record.',
      ),
    )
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
    const columnName = th.textContent.replace(/[↑↓]/g, '').trim() || 'column'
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
// Highlight a text-only mirror. The native control owns selection and editing.
function highlight() {
  const input = el('query'),
    layer = el('highlight')
  const text = input.value
  const tokens =
    text.match(
      /'(?:[^']|'')*'|"(?:[^"]|"")*"|\b(?:with|select|distinct|as|from|inner|left|join|on|where|and|or|like|in|group|order|by|having|limit|offset|asc|desc|is|not|null|over|partition|count|sum|avg|max|min)\b|\b\d+(?:\.\d+)?\b/gi,
    ) || []
  let offset = 0
  const fragment = document.createDocumentFragment()
  for (const token of tokens) {
    const pos = text.indexOf(token, offset)
    fragment.append(
      text.slice(offset, pos),
      make(
        'span',
        token,
        /^['"]/.test(token)
          ? 'string'
          : /^\d/.test(token)
            ? 'number'
            : 'keyword',
      ),
    )
    offset = pos + token.length
  }
  fragment.append(text.slice(offset) + '\n')
  layer.replaceChildren(fragment)
  layer.scrollTop = input.scrollTop
  layer.scrollLeft = input.scrollLeft
}
el('query').onscroll = () => {
  el('highlight').scrollTop = el('query').scrollTop
  el('highlight').scrollLeft = el('query').scrollLeft
}
function commandMenu() {
  const filter = make('input', ''),
    list = make('div', '', 'matches')
  filter.placeholder = 'Search tables and commands'
  filter.setAttribute('aria-label', 'Search tables and commands')
  filter.autocomplete = 'off'
  const openAction = button('Open database', () => {
    closeDialogs()
    pick()
  })
  openAction.dataset.shortcut = 'Ctrl O'
  openAction.setAttribute('aria-keyshortcuts', 'Control+O Meta+O')
  openAction.title = 'Ctrl / ⌘ O'
  const actions = [openAction]
  if (active) {
    for (const id of [
      'find',
      'info',
      'map',
      'sql',
      'explore',
      'schema',
      'builder',
      'data',
      'structure',
    ]) {
      if (!catalog.length && !['info', 'schema', 'map'].includes(id)) continue
      actions.push(
        button(el(id).textContent, () => {
          closeDialogs()
          el(id).click()
        }),
      )
    }
    actions.push(
      ...catalog.map(([name], i) =>
        button(name, () => {
          closeDialogs()
          select(i)
        }),
      ),
    )
  }
  list.append(...actions)
  filter.oninput = () => {
    for (const b of actions)
      b.hidden = !b.textContent
        .toLowerCase()
        .includes(filter.value.toLowerCase())
  }
  filter.onkeydown = (e) => {
    const b = actions.find((b) => !b.hidden)
    if (e.key === 'ArrowDown') {
      e.preventDefault()
      b?.focus()
    }
    if (e.key === 'Enter') b?.click()
  }
  list.onkeydown = (e) => {
    if (!['ArrowUp', 'ArrowDown'].includes(e.key)) return
    e.preventDefault()
    const visible = actions.filter((b) => !b.hidden)
    const next = visible.indexOf(e.target) + (e.key === 'ArrowUp' ? -1 : 1)
    ;(visible[next] || filter).focus()
  }
  sheet('Commands', filter, list)
  filter.focus()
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
          ' → ' +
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
  el('search').focus()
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
click('mobileFind', () => el('find').click())
click('commands', commandMenu)
el('search').onkeydown = (e) => {
  const first = el('objects').querySelector('button:not([hidden])')
  if (e.key === 'Enter') {
    e.preventDefault()
    first?.click()
  }
  if (e.key === 'ArrowDown') {
    e.preventDefault()
    first?.focus()
  }
  if (e.key === 'Escape' && el('search').value) {
    e.preventDefault()
    el('search').value = ''
    el('search').oninput()
  }
}
function foldEditor(collapsed) {
  el('editor').classList.toggle('folded', collapsed)
  el('fold').textContent = collapsed ? 'Show editor' : 'Hide editor'
  el('fold').setAttribute('aria-expanded', String(!collapsed))
}
click('fold', () => foldEditor(!el('editor').classList.contains('folded')))
function setResultActions(available) {
  el('copy').disabled = el('explore').disabled =
    !available || !result.rows.length
  el('jump').disabled = !available
}
const icons = {
  commands:
    'M8 8H5a3 3 0 1 1 3-3v14a3 3 0 1 1-3-3h14a3 3 0 1 1-3 3V5a3 3 0 1 1 3 3H8',
  browse: 'M3 5h18v14H3z M3 10h18 M9 10v9',
  find: 'M17 10a7 7 0 1 1-14 0 7 7 0 1 1 14 0m-2 5 6 6',
  map: 'M3 3h7v6H3z M14 15h7v6h-7z M6 9v9h8',
  schema: 'M8 4H4v16h4 M16 4h4v16h-4 M10 15l4-6',
  info: 'M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0 M12 11v5m0-9v.5',
  readonly: 'M6 10h12v10H6z M8 10V7a4 4 0 0 1 8 0v3',
  columns: 'M3 4h18v16H3z M9 4v16 M15 4v16',
  explore: 'M4 19v-5 M11 19V4 M18 19V9',
  export: 'M12 3v12m-5-5 5 5 5-5 M4 16v4h16v-4',
  run: 'M6 4v16l13-8z',
  copy: 'M9 9h11v12H9z M5 15H3V3h11v2',
  demo: 'M4 4h6l2 2 2-2h6v15h-6l-2 2-2-2H4z M12 6v15',
}
icons.mobileFind = icons.find
for (const [id, d] of Object.entries(icons)) {
  const ns = 'http://www.w3.org/2000/svg'
  const svg = document.createElementNS(ns, 'svg')
  svg.setAttribute('viewBox', '0 0 24 24')
  svg.setAttribute('aria-hidden', 'true')
  svg.setAttribute('class', 'tool-icon')
  const path = document.createElementNS(ns, 'path')
  path.setAttribute('d', d)
  svg.append(path)
  el(id).prepend(svg)
}
