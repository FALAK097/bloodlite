const ICON_NS = 'http://www.w3.org/2000/svg'
const el = (id) => document.getElementById(id)
const make = (tag, text, cls = '') =>
  Object.assign(document.createElement(tag), {
    textContent: text,
    className: cls,
  })
function icon(name, cls = '') {
  const svg = document.createElementNS(ICON_NS, 'svg')
  svg.setAttribute('class', 'icon' + (cls ? ' ' + cls : ''))
  svg.setAttribute('viewBox', '0 0 24 24')
  svg.setAttribute('aria-hidden', 'true')
  svg.setAttribute('focusable', 'false')
  const use = document.createElementNS(ICON_NS, 'use')
  use.setAttribute('href', '#i-' + name)
  svg.append(use)
  return svg
}
function setLabel(btn, text) {
  const span = btn.querySelector('.btn-label')
  if (span) {
    span.textContent = text
    return
  }
  for (const node of btn.childNodes) {
    if (node.nodeType === 3 && node.nodeValue.trim()) {
      node.nodeValue = text
      return
    }
  }
  const node = document.createTextNode(text)
  const ic = btn.querySelector('.icon')
  if (ic) ic.after(node)
  else btn.prepend(node)
}
function setIcon(btn, name) {
  const use = btn.querySelector('.icon use')
  if (use) use.setAttribute('href', '#i-' + name)
}
const button = (text, onclick, iconName, cls = '') => {
  const b = make('button', '', cls)
  b.type = 'button'
  if (iconName) b.append(icon(iconName))
  b.append(document.createTextNode(text))
  b.onclick = onclick
  return b
}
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
const closeDialogs = () => {
  closeSelectMenu()
  document.querySelectorAll('dialog[open]').forEach((d) => d.close())
}
function sheet(title, ...nodes) {
  const d = el('modal')
  d.classList.remove('large', 'palette')
  d.querySelector('h2').textContent = title
  el('content').replaceChildren(...nodes)
  enhanceSelects(el('content'))
  syncSelects(el('content'))
  if (!d.open) d.showModal()
}
for (const b of document.querySelectorAll('.close'))
  b.onclick = () => b.closest('dialog').close()
// Clicking the backdrop outside any open modal closes it. Coordinates are
// checked against the dialog box so pointer events on inner padding/content
// never dismiss the sheet accidentally; nested dialogs close topmost first.
document.addEventListener('click', (e) => {
  const dialog = e.target
  if (!(dialog instanceof HTMLDialogElement) || !dialog.open) return
  const r = dialog.getBoundingClientRect()
  if (
    e.clientX < r.left ||
    e.clientX > r.right ||
    e.clientY < r.top ||
    e.clientY > r.bottom
  )
    dialog.close()
})

// Custom accessible dropdowns. Native selects stay in sync for compatibility.
let openSelect = null
const selectRegistry = new Map()
function syncSelect(select) {
  const reg = selectRegistry.get(select)
  if (!reg) return
  const opt = select.options[select.selectedIndex]
  const text = opt ? opt.textContent : ''
  reg.valueEl.textContent = text
  reg.trigger.title = text
  reg.trigger.disabled = select.disabled
  if (openSelect?.select === select) closeSelectMenu()
}
function syncSelects(root = document) {
  if (root.matches?.('select[data-enhanced]')) syncSelect(root)
  root.querySelectorAll?.('select[data-enhanced]').forEach(syncSelect)
}
function enhanceSelect(select) {
  if (select.dataset.enhanced) return
  select.dataset.enhanced = '1'
  const wrap = make('span', '', 'select-wrap')
  if (select.id) wrap.dataset.for = select.id
  const trigger = make('button', '', 'select-trigger')
  trigger.type = 'button'
  trigger.setAttribute('aria-haspopup', 'listbox')
  trigger.setAttribute('aria-expanded', 'false')
  const aria = select.getAttribute('aria-label')
  if (aria) trigger.setAttribute('aria-label', aria)
  const valueEl = make('span', '', 'select-value')
  trigger.append(valueEl, icon('down', 'select-chevron'))
  select.classList.add('select-native')
  select.tabIndex = -1
  select.setAttribute('aria-hidden', 'true')
  select.parentNode.insertBefore(wrap, select)
  wrap.append(select, trigger)
  trigger.addEventListener('click', (e) => {
    e.preventDefault()
    e.stopPropagation()
    if (select.disabled) return
    if (openSelect?.select === select) closeSelectMenu(true)
    else openSelectMenu(select)
  })
  trigger.addEventListener('keydown', (e) => {
    if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
      e.preventDefault()
      openSelectMenu(select, e.key === 'ArrowUp' ? -1 : 1)
    } else if (e.key === 'Escape' && openSelect?.select === select) {
      e.preventDefault()
      e.stopPropagation()
      closeSelectMenu(true)
    }
  })
  const label = wrap.closest('label')
  if (label)
    label.addEventListener('click', (e) => {
      if (e.target.closest('select, .select-wrap')) return
      e.preventDefault()
      trigger.focus()
    })
  select.addEventListener('change', () => syncSelect(select))
  select.addEventListener('input', () => syncSelect(select))
  new MutationObserver(() => syncSelect(select)).observe(select, {
    childList: true,
    subtree: true,
    characterData: true,
    attributes: true,
    attributeFilter: ['disabled'],
  })
  selectRegistry.set(select, { wrap, trigger, valueEl })
  syncSelect(select)
}
function enhanceSelects(root = document) {
  if (root.matches?.('select:not([data-enhanced])')) enhanceSelect(root)
  root.querySelectorAll?.('select:not([data-enhanced])').forEach(enhanceSelect)
}
function closeSelectMenu(restoreFocus = false) {
  if (!openSelect) return
  const { reg, menu } = openSelect
  openSelect = null
  menu.remove()
  reg.trigger.setAttribute('aria-expanded', 'false')
  reg.trigger.classList.remove('open')
  if (restoreFocus && reg.trigger.isConnected) reg.trigger.focus()
}
function openSelectMenu(select, focusDir = 0) {
  if (openSelect) closeSelectMenu(false)
  const reg = selectRegistry.get(select)
  if (!reg) return
  syncSelect(select)
  const menu = make('div', '', 'select-menu')
  menu.setAttribute('role', 'listbox')
  if (select.getAttribute('aria-label'))
    menu.setAttribute('aria-label', select.getAttribute('aria-label'))
  const options = Array.from(select.options)
  const selectedIdx = select.selectedIndex
  let active = selectedIdx >= 0 ? selectedIdx : 0
  options.forEach((opt, i) => {
    const item = make('button', '', 'select-option')
    item.type = 'button'
    item.setAttribute('role', 'option')
    item.setAttribute('aria-selected', String(i === selectedIdx))
    item.dataset.index = i
    item.tabIndex = -1
    item.disabled = opt.disabled
    if (i === selectedIdx) item.classList.add('selected')
    const check = make('span', '', 'select-check')
    check.append(icon('tick'))
    item.append(check, make('span', opt.textContent, 'select-option-label'))
    item.addEventListener('mouseenter', () => setActive(i, false))
    item.addEventListener('mousemove', () => setActive(i, false))
    item.addEventListener('click', (e) => {
      e.preventDefault()
      e.stopPropagation()
      choose(i)
    })
    menu.append(item)
  })
  function items() {
    return Array.from(menu.children)
  }
  function setActive(i, focus = true) {
    const els = items()
    if (!els.length) return
    let next = Math.max(0, Math.min(els.length - 1, i))
    let guard = 0
    while (els[next].disabled && guard++ < els.length)
      next = (next + (focusDir < 0 ? -1 : 1) + els.length) % els.length
    active = next
    els.forEach((el, j) => el.classList.toggle('active', j === active))
    if (focus) els[active].focus({ preventScroll: true })
    els[active].scrollIntoView({ block: 'nearest' })
  }
  function choose(i) {
    const opt = select.options[i]
    if (!opt || opt.disabled) return
    select.selectedIndex = i
    closeSelectMenu(true)
    select.dispatchEvent(new Event('input', { bubbles: true }))
    select.dispatchEvent(new Event('change', { bubbles: true }))
  }
  menu.addEventListener('keydown', (e) => {
    if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
      e.preventDefault()
      e.stopPropagation()
      focusDir = e.key === 'ArrowDown' ? 1 : -1
      setActive(active + focusDir)
    } else if (e.key === 'Home' || e.key === 'End') {
      e.preventDefault()
      focusDir = e.key === 'Home' ? 1 : -1
      setActive(e.key === 'Home' ? 0 : items().length - 1)
    } else if (e.key === 'Escape') {
      e.preventDefault()
      e.stopPropagation()
      closeSelectMenu(true)
    } else if (e.key === 'Tab') {
      closeSelectMenu(false)
    }
  })
  const ownerDialog = select.closest('dialog')
  ;(ownerDialog?.open ? ownerDialog : document.body).append(menu)
  const rect = reg.trigger.getBoundingClientRect()
  const maxWidth = Math.max(120, innerWidth - 16)
  const width = Math.min(Math.max(rect.width, 176), maxWidth)
  menu.style.width = width + 'px'
  const height = Math.min(menu.scrollHeight, 300)
  const spaceBelow = innerHeight - rect.bottom - 8
  const top =
    spaceBelow >= Math.min(height, 160) || spaceBelow >= rect.top
      ? rect.bottom + 4
      : Math.max(8, rect.top - height - 4)
  const left = Math.max(8, Math.min(rect.left, innerWidth - width - 8))
  menu.style.top = Math.max(8, Math.min(top, innerHeight - 40)) + 'px'
  menu.style.left = left + 'px'
  reg.trigger.setAttribute('aria-expanded', 'true')
  reg.trigger.classList.add('open')
  openSelect = { select, reg, menu }
  const start =
    selectedIdx >= 0
      ? selectedIdx
      : focusDir < 0
        ? options.length - 1
        : 0
  setActive(start)
  if (!menu.contains(document.activeElement)) reg.trigger.focus()
}
document.addEventListener(
  'pointerdown',
  (e) => {
    if (!openSelect) return
    if (openSelect.menu.contains(e.target) || openSelect.reg.trigger.contains(e.target))
      return
    closeSelectMenu(false)
  },
  true,
)
window.addEventListener('resize', () => closeSelectMenu(false))
window.addEventListener(
  'scroll',
  (e) => {
    if (openSelect && !openSelect.menu.contains(e.target)) closeSelectMenu(false)
  },
  true,
)
new MutationObserver((records) => {
  let scan = false
  const sync = new Set()
  for (const r of records) {
    if (r.type === 'attributes') {
      if (r.target.matches?.('select[data-enhanced]')) sync.add(r.target)
      continue
    }
    if (r.target.matches?.('select')) sync.add(r.target)
    for (const n of r.addedNodes) {
      if (n.nodeType !== 1) continue
      if (n.matches?.('select') || n.querySelector?.('select')) scan = true
    }
  }
  if (scan) enhanceSelects(document)
  for (const s of sync) syncSelect(s)
}).observe(document.documentElement, {
  childList: true,
  subtree: true,
  attributes: true,
  attributeFilter: ['disabled'],
})

// Full-page workspace views replace the content area while preserving the grid.
let page = null
let pendingResultAction = null
function openPage(view) {
  if (page?.onClose) page.onClose()
  closeSelectMenu()
  closeDialogs()
  if (view.returnFocus === undefined)
    view.returnFocus = active ? el('commands') : el('open')
  page = view
  el('app').classList.add('page-open')
  el('pageView').hidden = false
  el('pageTitle').textContent = view.title
  el('pageIcon').replaceChildren(icon(view.icon || 'grid', 'icon-lg'))
  el('pageActions').replaceChildren(...(view.actions || []))
  const content = el('pageContent')
  content.className = 'page-content' + (view.cls ? ' ' + view.cls : '')
  content.replaceChildren()
  view.build?.(content)
  enhanceSelects(content)
  syncSelects(content)
  if (typeof view.focus === 'function') view.focus()
  else if (view.focus) view.focus.focus()
  else if (!el('pageView').contains(document.activeElement)) el('pageBack').focus()
}
function closePage(restoreFocus = true) {
  if (!page) return
  const view = page
  page = null
  closeSelectMenu()
  view.onClose?.()
  el('pageView').hidden = true
  el('app').classList.remove('page-open')
  el('pageContent').replaceChildren()
  el('pageActions').replaceChildren()
  el('pageIcon').replaceChildren()
  if (restoreFocus && view.returnFocus?.isConnected) view.returnFocus.focus()
}
function backPage() {
  if (!page) return
  if (page.back) page.back()
  else closePage()
}
click('pageBack', () => backPage())

let decoratingChrome = false
function decorateChrome() {
  if (decoratingChrome) return
  const root = el('chrome')
  if (!root?.firstElementChild) return
  decoratingChrome = true
  try {
    for (const btn of root.querySelectorAll('button')) {
      if (btn.classList.contains('help')) {
        if (!btn.querySelector('.icon')) btn.prepend(icon('help'))
        if (!btn.classList.contains('chrome-icon-btn'))
          btn.classList.add('chrome-icon-btn', 'icon-only')
        continue
      }
      const label = btn.textContent.trim().toLowerCase()
      const kind = label.includes('dark')
        ? 'moon'
        : label.includes('light')
          ? 'sun'
          : 'monitor'
      let svg = btn.querySelector('.icon')
      if (!svg) {
        btn.prepend(icon(kind))
        if (!btn.classList.contains('chrome-icon-btn'))
          btn.classList.add('chrome-icon-btn')
      } else {
        const use = svg.querySelector('use')
        if (use && use.getAttribute('href') !== '#i-' + kind)
          use.setAttribute('href', '#i-' + kind)
      }
    }
    const themeRoot = el('chrome')?.firstElementChild
    if (themeRoot?.classList.contains('light')) writeStoredTheme('light')
    else if (themeRoot?.classList.contains('dark')) writeStoredTheme('dark')
    else if (themeRoot?.classList.contains('auto')) writeStoredTheme('auto')
  } finally {
    decoratingChrome = false
  }
}
const LOCAL_DB = 'bloodlite-local'
const LOCAL_STORE = 'kv'
const SNAPSHOT_KEY = 'snapshot'
const THEME_KEY = 'bloodlite.theme'
const WORKSPACE_KEY = 'bloodlite.workspace'
function readStoredTheme() {
  try {
    const value = localStorage.getItem(THEME_KEY)
    return ['auto', 'dark', 'light'].includes(value) ? value : 'dark'
  } catch { return 'auto' }
}
function writeStoredTheme(value) {
  try { localStorage.setItem(THEME_KEY, value) } catch {}
}
function themeCount(value) { return value === 'dark' ? 1 : value === 'light' ? 2 : 0 }
function readStoredWorkspace() {
  try {
    const value = JSON.parse(localStorage.getItem(WORKSPACE_KEY) || 'null')
    return value && typeof value === 'object' ? value : null
  } catch { return null }
}
let uiSaveTimer = null
function saveUiNow() {
  clearTimeout(uiSaveTimer); uiSaveTimer = null
  try {
    if (typeof snapshotWorkspace !== 'function') return
    const value = snapshotWorkspace()
    if (value) localStorage.setItem(WORKSPACE_KEY, JSON.stringify(value))
  } catch {}
}
function scheduleSaveUi() {
  clearTimeout(uiSaveTimer)
  uiSaveTimer = setTimeout(saveUiNow, 180)
}
function localDb() {
  return new Promise((resolve, reject) => {
    if (!('indexedDB' in window)) return reject(Error('indexedDB'))
    const request = indexedDB.open(LOCAL_DB, 1)
    request.onupgradeneeded = () => {
      if (!request.result.objectStoreNames.contains(LOCAL_STORE))
        request.result.createObjectStore(LOCAL_STORE)
    }
    request.onsuccess = () => resolve(request.result)
    request.onerror = () => reject(request.error)
  })
}
async function saveSnapshot(file, demo) {
  try {
    const db = await localDb()
    await new Promise((resolve, reject) => {
      const tx = db.transaction(LOCAL_STORE, 'readwrite')
      tx.objectStore(LOCAL_STORE).put(
        demo
          ? { demo: true, name: file.name, size: file.size }
          : { demo: false, file, name: file.name, size: file.size, type: file.type, lastModified: file.lastModified },
        SNAPSHOT_KEY,
      )
      tx.oncomplete = resolve
      tx.onerror = () => reject(tx.error)
      tx.onabort = () => reject(tx.error)
    })
    db.close()
  } catch {}
}
async function loadSnapshot() {
  try {
    const db = await localDb()
    const record = await new Promise((resolve, reject) => {
      const tx = db.transaction(LOCAL_STORE, 'readonly')
      const request = tx.objectStore(LOCAL_STORE).get(SNAPSHOT_KEY)
      request.onsuccess = () => resolve(request.result || null)
      request.onerror = () => reject(request.error)
    })
    db.close()
    if (!record) return null
    if (record.demo) return { demo: true }
    if (!(record.file instanceof Blob)) return null
    const file = record.file instanceof File ? record.file : new File([record.file], record.name || 'database.sqlite', { type: record.type || 'application/octet-stream', lastModified: record.lastModified || Date.now() })
    return { demo: false, file }
  } catch { return null }
}
async function clearPersistedSession() {
  clearTimeout(uiSaveTimer); uiSaveTimer = null
  try { localStorage.removeItem(WORKSPACE_KEY) } catch {}
  try {
    const db = await localDb()
    await new Promise((resolve) => {
      const tx = db.transaction(LOCAL_STORE, 'readwrite')
      tx.objectStore(LOCAL_STORE).delete(SNAPSHOT_KEY)
      tx.oncomplete = tx.onerror = tx.onabort = resolve
    })
    db.close()
  } catch {}
}
async function mountChrome() {
  const { instance } = await WebAssembly.instantiate(bytes(chromeBytes), {})
  const w = instance.exports
  w.__wasm_call_ctors?.()
  const p = w.blood_alloc(8192, 16)
  const initial = new TextEncoder().encode(String(themeCount(readStoredTheme())))
  new Uint8Array(w.memory.buffer, p, initial.length).set(initial)
  const h = w.bw_open(p, initial.length)
  const apply = (n) => host.apply(new Uint8Array(w.memory.buffer, p, n))
  const host = createHost(el('chrome'), (slot) =>
    apply(w.bw_event(h, slot, p, 0, p, 8192)),
  )
  apply(w.bw_mount(h, p, 8192))
  decorateChrome()
  new MutationObserver(() => {
    if (!decoratingChrome) decorateChrome()
  }).observe(el('chrome'), { childList: true, subtree: true, attributes: true })
}
let sessionFiles = [],
  currentFile = null,
  demoFile = null,
  sidebarCollapsed = false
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
  columnCache = new Map(),
  current,
  states = new Map(),
  result,
  source,
  tab
function reset(keepSession = false) {
  if (!keepSession) {
    sessionFiles = []
    currentFile = null
  }
  closeDrawer()
  closePage(false)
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
  columnCache.clear()
  states.clear()
  current = result = source = tab = null
  pendingResultAction = null
  closeDialogs()
  el('modal').classList.remove('large', 'palette')
  for (const id of [
    'file',
    'grid',
    'objects',
    'content',
    'ddl',
    'status',
    'title',
    'field',
    'pageContent',
    'pageActions',
    'pageIcon',
  ])
    el(id).replaceChildren()
  for (const id of ['record', 'related'])
    el(id).querySelector('.pane-body').replaceChildren()
  el('recordTitle').textContent = 'Row details'
  el('relatedTitle').textContent = 'Related record'
  el('count').title = el('count').textContent = ''
  setLabel(el('filter'), 'Filter')
  el('filter').classList.remove('active')
  el('filter').title = ''
  el('picker').value = el('value').value = ''
  show('activity', false)
  show('app', false)
  show('file', false)
  show('commands')
  show('sidebarToggle', false)
  show('noTables', false)
  el('mobileTitle').textContent = ''
  show('start')
}
function fail(message) {
  clearPersistedSession()
  reset()
  if (!ready)
    return sheet(
      'This browser could not start the local engine.',
      button('Retry loading app', () => location.reload(), 'refresh'),
    )
  sheet(
    'Viewer stopped',
    make('p', message),
    button('Choose another file', pick, 'folder'),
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
          '-2': 'This file is larger than the supported local snapshot limit.',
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
function load(file, demo = false, options = {}) {
  if (!ready || !file || opening) return
  if (document.querySelector('dialog[open]')) return
  if (active && !confirm('Close database and discard this session?')) return
  // Only the boot probe can be handed off. A worker that has received a
  // file is always disposed, including during a pending or failed open.
  const reuse = pristine
  if (reuse) closeDialogs()
  else reset(true)
  pristine = false
  opening = true
  isDemo = demo
  const restoreState = options.restoreState || null
  const openFile = () =>
    send({ file, demo }, ({ rows, ...meta }) => {
      opening = false
      catalog = rows
      fileInfo = { ...meta, size: file.size }
      rememberSessionFile(file, demo)
      saveSnapshot(file, demo)
      active = true
      show('start', false)
      show('app')
      show('file')
      show('commands')
      show('sidebarToggle')
      setLabel(el('file'), file.name)
      el('count').title = file.size.toLocaleString() + ' bytes'
      el('count').textContent = rows.length
      rows.forEach(([name], index) => {
        const b = button(name, () => select(index), 'grid', 'object-btn')
        b.dir = 'auto'
        el('objects').append(b)
      })
      if (rows.length) {
        const restored =
          restoreState &&
          typeof restoreWorkspaceState === 'function' &&
          restoreWorkspaceState(restoreState)
        if (!restored) select(0)
      } else {
        for (const id of ['jump', 'copy', 'explore']) show(id, false)
        show('tools', false)
        show('editor', false)
        show('tabs', false)
        show('ddl', false)
        show('prev', false)
        show('next', false)
        const empty = make('div', '', 'empty-state')
        const art = make('div', '', 'empty-art')
        art.append(icon('grid', 'icon-xl'))
        empty.append(
          art,
          make('h3', 'No supported tables'),
          make('p', 'No supported tables in this database'),
          button('Open another file', pick, 'folder', 'secondary'),
        )
        el('grid').append(empty)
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
async function getDemoFile() {
  if (!demoFile) {
    const stream = new Blob([bytes(sample)])
      .stream()
      .pipeThrough(new DecompressionStream('gzip'))
    const image = await new Response(stream).arrayBuffer()
    demoFile = new File([image], 'Bookshop.db')
  }
  return demoFile
}
click('demo', async () => {
  if (!ready || opening) return
  el('demo').disabled = true
  try {
    load(await getDemoFile(), true)
  } catch {
    sheet(
      'Demo unavailable',
      make('p', 'This browser could not unpack the local demo database.'),
    )
  } finally {
    el('demo').disabled = false
  }
})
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
function sessionKey(file) {
  return [file.name, file.size, file.lastModified].join(':')
}
function rememberSessionFile(file, demo) {
  const entry = {
    file,
    demo,
    name: file.name,
    size: file.size,
    lastModified: file.lastModified,
  }
  sessionFiles = [
    entry,
    ...sessionFiles.filter((x) => sessionKey(x.file) !== sessionKey(file)),
  ].slice(0, 8)
  currentFile = entry
}
function switchDatabase(entry) {
  if (!entry || !entry.file) return
  closeDialogs()
  if (
    active &&
    currentFile &&
    sessionKey(currentFile.file) === sessionKey(entry.file)
  )
    return
  load(entry.file, entry.demo)
}
function toggleSidebar(force) {
  sidebarCollapsed = typeof force === 'boolean' ? force : !sidebarCollapsed
  el('app').classList.toggle('sidebar-collapsed', sidebarCollapsed)
  const btn = el('sidebarToggle')
  if (btn) {
    btn.setAttribute('aria-expanded', String(!sidebarCollapsed))
    btn.setAttribute('aria-label', sidebarCollapsed ? 'Expand sidebar' : 'Collapse sidebar')
    btn.title = sidebarCollapsed ? 'Expand sidebar' : 'Collapse sidebar'
    const use = btn.querySelector('use')
    if (use) use.setAttribute('href', sidebarCollapsed ? '#i-right' : '#i-sidebar')
  }
  if (typeof scheduleSaveUi === 'function') scheduleSaveUi()
}
function hasSessionWork() {
  return (
    busy ||
    drafts.some((d) => String(d ?? '').trim()) ||
    historyList.length > 0
  )
}
function requestClose() {
  const close = () => {
    clearPersistedSession()
    reset()
  }
  if (!active) return close()
  if (!hasSessionWork()) return close()
  const actions = make('div', '', 'sheet-actions')
  const keep = button(
    'Keep open',
    () => {
      closeDialogs()
      el('file').focus()
    },
    'left',
    'primary',
  )
  actions.append(
    keep,
    button(
      'Close database',
      () => {
        closeDialogs()
        clearPersistedSession()
        reset()
      },
      'trash',
      'danger-ghost',
    ),
  )
  sheet(
    'Close database?',
    make('p', 'Close database and discard this session?'),
    actions,
  )
  keep.focus()
}
function fileMenu() {
  const summary = make('div', '', 'sheet-summary')
  const iconWrap = make('span', '', 'summary-icon')
  iconWrap.append(icon('database', 'icon-lg'))
  summary.append(iconWrap, make('div', ''))
  const text = summary.lastChild
  text.append(
    make('strong', el('file').textContent.trim() || 'Database'),
    make(
      'span',
      el('count').title +
        ' · ' +
        catalog.length +
        ' ordinary tables · read-only',
    ),
  )
  const nodes = [summary]
  if (sessionFiles.length > 1) {
    const list = make('div', '', 'db-switcher')
    list.append(make('div', 'Session databases', 'section-label'))
    for (const entry of sessionFiles) {
      const isCurrent =
        currentFile && sessionKey(currentFile.file) === sessionKey(entry.file)
      const row = button(
        entry.name,
        () => {
          if (isCurrent) closeDialogs()
          else switchDatabase(entry)
        },
        'database',
        'db-switch-row' + (isCurrent ? ' current' : ''),
      )
      row.disabled = false
      row.dataset.current = String(isCurrent)
      row.title = entry.name + ' · ' + entry.size.toLocaleString() + ' bytes'
      row.append(
        make(
          'span',
          isCurrent
            ? 'Current'
            : Math.max(1, Math.round(entry.size / 1024)).toLocaleString() +
                ' KiB',
          'db-switch-meta',
        ),
      )
      list.append(row)
    }
    nodes.push(list)
  }
  const actions = make('div', '', 'sheet-actions')
  actions.append(
    button('Open another database…', pick, 'folder', 'primary'),
    button('Close database', requestClose, 'close', 'danger-ghost'),
  )
  nodes.push(actions)
  sheet('Databases', ...nodes)
}
click('file', fileMenu)
function help() {
  const rows = [
    ['Open database', 'folder', 'Ctrl / ⌘ O'],
    ['Command palette', 'command', 'Ctrl / ⌘ K'],
    ['Run query', 'play', 'Ctrl / ⌘ Enter'],
    ['Filter from a cell', 'filter', '/'],
    ['Move between cells', 'grid', 'Arrow keys'],
    ['Inspect row', 'row', 'Enter'],
    ['Indent / outdent SQL lines', 'code', 'Tab / Shift Tab'],
    ['Close panel or page', 'left', 'Esc'],
    ['Keyboard help', 'help', '?'],
  ]
  const list = make('div', '', 'help-list')
  for (const [label, ic, key] of rows) {
    const row = make('div', '', 'help-row')
    const icWrap = make('span', '', 'help-icon')
    icWrap.append(icon(ic))
    row.append(icWrap, make('span', label, 'help-label'), make('kbd', key))
    list.append(row)
  }
  const note = make('p', '', 'form-note')
  note.append(
    icon('database'),
    document.createTextNode('Everything runs locally in a worker. Files stay read-only and nothing is uploaded.'),
  )
  sheet('Keyboard help', list, note)
}
el('chrome').onclick = (e) => {
  if (e.target.closest('.help')) help()
}
function select(index) {
  if (page) closePage(false)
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
    el('status').textContent = 'This viewer supports simple tables only.'
    return
  }
  if (tab === 'structure') {
    send({ request: { table, structure: true } }, ({ info, refs }) => {
      columnCache.set(
        table,
        info.rows.map((r) => r[1]).filter((x) => typeof x === 'string'),
      )
      const wrap = make('div', '', 'structure-view')
      const head = make('div', '', 'section-heading')
      head.append(icon('layout'), make('h3', 'Columns'))
      wrap.append(head, metaTable(info))
      if (refs.rows.length) {
        const fk = make('div', '', 'section-heading')
        fk.append(icon('link'), make('h3', 'Foreign keys'))
        wrap.append(fk, metaTable(refs))
      }
      el('grid').append(wrap)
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
    if (q.table && r.cols?.length) columnCache.set(q.table, r.cols.slice())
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
    setLabel(
      el('filter'),
      q.op
        ? q.field + ' ' + el('op').options[q.op - 1].text + ' ' + q.value
        : 'Filter',
    )
    el('filter').classList.toggle('active', !!q.op)
    el('filter').title = q.op
      ? q.field + ' ' + el('op').options[q.op - 1].text + ' ' + q.value
      : 'Filter rows'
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
    const pending = pendingResultAction
    pendingResultAction = null
    pending?.()
    if (typeof scheduleSaveUi === 'function') scheduleSaveUi()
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
  if (!result) return
  el('field').replaceChildren(...result.cols.map((c) => new Option(c, c)))
  el('field').value = source.field || result.cols[0]
  el('op').selectedIndex = (source.op || 1) - 1
  el('value').value = source.value || ''
  el('op').onchange()
  enhanceSelects(el('filters'))
  syncSelects(el('filters'))
  el('filters').showModal()
  if (el('inputLabel').hidden)
    selectRegistry.get(el('field'))?.trigger.focus()
  else el('value').focus()
})
el('op').onchange = () => {
  show('inputLabel', ![4, 5].includes(el('op').selectedIndex))
  if (el('inputLabel').hidden && document.activeElement === el('value'))
    selectRegistry.get(el('op'))?.trigger.focus()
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
    th.dataset.name = name
    const dir = source.sort === name ? source.dir : 0
    if (tab === 'data') {
      const sortButton = make('button', '', 'sort-btn')
      sortButton.append(make('span', name, 'col-name'))
      if (dir) sortButton.append(icon(dir === 1 ? 'arrow-up' : 'arrow-down', 'sort-ind'))
      sortButton.onclick = () => change({ sort: name, dir: (dir + 1) % 3 })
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
    const art = make('div', '', 'empty-art')
    art.append(
      icon(
        source.op ? 'search' : source.sql ? 'terminal' : 'grid',
        'icon-xl',
      ),
    )
    empty.append(
      art,
      make(
        'h3',
        source.op
          ? 'No matching rows'
          : source.sql
            ? 'Query returned no rows'
            : 'This table has no rows',
      ),
      make(
        'p',
        source.op
          ? 'Try clearing or adjusting the current filter.'
          : source.sql
            ? 'The query ran successfully and returned an empty result.'
            : 'No records are stored in this table.',
      ),
    )
    if (source.op)
      empty.append(
        button(
          'Clear filters',
          () => change({ op: 0, field: '', value: '' }),
          'filter-off',
          'secondary',
        ),
      )
    else if (!source.sql && tab === 'data' && catalog[current]?.[2])
      empty.append(
        button('View structure', () => switchTab('structure'), 'layout', 'secondary'),
      )
    el('grid').append(empty)
  }
}
click('columns', () => {
  const state = states.get(current)
  const layout = state.layout
  const list = make('div', '', 'choice-list')
  for (const [i, name] of result.cols.entries()) {
    const line = make('div', '', 'choice')
    const control = make('span', '', 'check-control')
    const box = make('input', '')
    box.type = 'checkbox'
    box.className = 'choice-input'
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
    const visual = make('span', '', 'check-box')
    visual.append(icon('tick'))
    control.append(box, visual)
    line.append(
      control,
      make('span', name, 'choice-label'),
      button(
        layout.pin === i ? 'Unpin' : 'Pin',
        () => {
          layout.pin = layout.pin === i ? -1 : i
          layout.hidden.delete(i)
          closeDialogs()
          render()
        },
        'pointer',
        'ghost pin-btn',
      ),
    )
    list.append(line)
  }
  const toolbar = make('div', '', 'sheet-toolbar')
  toolbar.append(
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
      'layout',
      'secondary',
    ),
    button(
      'Reset layout',
      () => {
        delete state.layout
        closeDialogs()
        render()
      },
      'refresh',
      'ghost',
    ),
  )
  sheet('Visible columns', toolbar, list)
})
function fields(dialog, cols, row) {
  const pane = el(dialog).querySelector('.pane-body')
  pane.replaceChildren()
  row.forEach((v, j) => {
    const type =
      v === null
        ? 'NULL'
        : { bigint: 'INTEGER', string: 'TEXT', number: 'REAL', object: 'BLOB' }[
            typeof v
          ]
    const field = make('div', '', 'record-field')
    field.append(
      make('label', cols[j] + ' · ' + type),
      make('pre', display(v)),
    )
    enrichValue(field, v)
    if (type !== 'NULL')
      field.append(
        button(
          'Copy exact value',
          async (e) => {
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
              setLabel(b, 'Copied')
            } catch {
              setLabel(b, 'Copy blocked · select the text above')
            }
          },
          'copy',
          'secondary copy-value',
        ),
      )
    pane.append(field)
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
      button(
        'View related record · ' + link.field + ' to ' + link.table,
        () => {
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
                (source.table || 'Result') + ' · ' + link.table
              if (r.rows.length === 1) fields('related', r.cols, r.rows[0])
              else sheet('Referenced record unavailable')
            },
          )
        },
        'link',
      ),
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
  const summary = make('div', '', 'sheet-summary')
  const iconWrap = make('span', '', 'summary-icon')
  iconWrap.append(icon('export', 'icon-lg'))
  const text = make('div', '')
  text.append(
    make(
      'strong',
      (result.more || source.skip
        ? 'All matching rows'
        : result.rows.length + ' rows') +
        ' · current order',
    ),
    make('span', result.cols.join(', ')),
  )
  summary.append(iconWrap, text)
  const selected = selectedRowRange()
  const actions = make('div', '', 'sheet-actions column')
  actions.append(
    button('Typed JSON', () => download(1), 'doccode', 'primary'),
    button('CSV', () => download(2), 'file', 'secondary'),
    button('Page formats…', pageFormats, 'grid', 'ghost'),
  )
  const selectedActions = make('div', '', 'sheet-actions column')
  for (const [label, format, ic] of [
    ['Selected rows · CSV', 'csv', 'export'],
    ['Selected rows · TSV', 'tsv', 'grid'],
    ['Selected rows · Typed JSON', 'json', 'doccode'],
    ['Selected rows · JSON Lines', 'jsonl', 'file'],
  ]) {
    const action = button(
      label,
      () => {
        el('modal').close()
        exportSelectedRows(format)
      },
      ic,
      'secondary',
    )
    action.disabled = !selected
    selectedActions.append(action)
  }
  sheet(
    'Export ' + (source.table || 'Bookshop join'),
    summary,
    make(
      'p',
      'Export includes hidden columns in schema order. Complete results only. Limit of 5,000 rows and 1 MiB. Typed JSON tags integers, REALs, text, BLOBs (base64) and NULL explicitly; CSV shows BLOBs as base64: prefixes.',
      'form-note',
    ),
    make(
      'p',
      'CSV uses blank fields for NULL and quoted empty strings. Protective prefixes change some text, including non-ASCII starts. Spreadsheet behavior varies. Use typed JSON for exact values.',
      'form-note',
    ),
    make(
      'p',
      selected
        ? 'Selected rows · ' +
            selected.rows.length +
            ' row' +
            (selected.rows.length === 1 ? '' : 's') +
            ' · all columns in schema order. CSV and TSV protect formula-like text, quote empty strings and keep NULL blank; typed formats keep exact value types.'
        : 'Select cells or use Shift+click / Shift+Arrow keys to enable selected-row exports.',
      'form-note',
    ),
    actions,
    selectedActions,
  )
})
window.onkeydown = (e) => {
  if (document.querySelector('dialog[open]')) return
  const key = e.key.toLowerCase()
  if (page && e.key === 'Escape') {
    e.preventDefault()
    backPage()
    return
  }
  if (e.key === '/' && e.target.matches('td') && tab === 'data') {
    e.preventDefault()
    el('filter').click()
    el('op').selectedIndex = 6
    syncSelects(el('filters'))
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
window.onpagehide = () => {
  saveUiNow()
  reset(false)
}
window.addEventListener('beforeunload', saveUiNow)
document.addEventListener('input', scheduleSaveUi, true)
document.addEventListener('change', scheduleSaveUi, true)
document.addEventListener('click', scheduleSaveUi, true)
if (el('sidebarToggle')) click('sidebarToggle', () => toggleSidebar())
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
      setLabel(el('open'), 'Starting the local viewer…')
    }, 300)
    const [compiled] = await Promise.all([compileEngine(), mountChrome()])
    module = compiled
    if (WebAssembly.Module.imports(module).length) throw Error()
    startWorker(async () => {
      clearTimeout(pending)
      pristine = true
      ready = true
      setLabel(el('open'), 'Open database')
      el('open').disabled = el('demo').disabled = false
      const snap = await loadSnapshot()
      if (!snap) return
      const ui = readStoredWorkspace()
      try {
        if (snap.demo) load(await getDemoFile(), true, { restoreState: ui })
        else if (snap.file) load(snap.file, false, { restoreState: ui })
      } catch {
        clearPersistedSession()
      }
    })
  } catch {
    sheet(
      'This browser could not start the local engine.',
      button('Retry loading app', () => location.reload(), 'refresh'),
    )
  }
}
enhanceSelects(document)
syncSelects(document)
boot()
