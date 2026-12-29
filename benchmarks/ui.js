// Injected into the test page only. A double animation frame bounds presentation.
window.work = async (action) => {
  const $ = (s) => document.querySelector(s)
  const click = (s) => $(s).click()
  const frame = () => new Promise(requestAnimationFrame)
  const start = performance.now()
  const wait = async (fn) => {
    while (!fn()) {
      if (performance.now() - start > 6000) throw Error(action + ' timeout')
      await frame()
    }
  }
  switch (action) {
    case 'switch':
      click('#objects button:not(.active)')
      await wait(() => $('tbody tr'))
      break
    case 'selectOrders':
      Array.from(document.querySelectorAll('#objects button'))
        .find((x) => x.innerText === 'orders')
        .click()
      await wait(() => $('tbody tr'))
      break
    case 'inspect':
      $('tbody td:nth-child(2)').dispatchEvent(
        new MouseEvent('dblclick', { bubbles: true }),
      )
      if (!$('#record').open) throw Error('not opened')
      break
    case 'related':
      click('#record div button:last-child')
      await wait(() => $('#related').open)
      break
    case 'lookup':
    case 'scan':
      click('#filter')
      $('#field').value = action === 'lookup' ? 'id' : 'note'
      $('#op').selectedIndex = action === 'lookup' ? 0 : 6
      $('#value').value = action === 'lookup' ? '1042' : 'no hit'
      click('#apply')
      await wait(() =>
        action === 'lookup'
          ? $('tbody tr:only-child td:nth-child(2)')?.textContent === '1042'
          : $('#grid p'),
      )
      break
    case 'clear':
      click('#clear')
      await wait(() => $('tbody tr'))
      break
    case 'sort':
      click('thead th:nth-child(6) button')
      await wait(() => $('tbody tr'))
      break
    case 'join':
      click('#run')
      await wait(() => $('tbody tr'))
      break
    case 'palette':
      window.dispatchEvent(
        new KeyboardEvent('keydown', { ctrlKey: true, key: 'k' }),
      )
      break
    case 'theme':
      click('#chrome button')
      break
    case 'column':
      click('#columns')
      click('.choice input')
      $('#modal').close()
      break
    case 'search':
      $('#search').value = 'ord'
      $('#search').dispatchEvent(new Event('input'))
      break
    case 'data':
      click('#data')
      await wait(() => $('tbody tr'))
      break
    case 'sql':
      click('#sql')
      break
    default:
      throw Error('unknown action')
  }
  const dom = performance.now() - start
  await frame()
  await frame()
  return { dom, paint: performance.now() - start }
}
window.scrollTrial = async ([ms, rapid]) => {
  const pane = document.querySelector('#grid')
  const width = pane.scrollWidth - pane.clientWidth,
    height = pane.scrollHeight - pane.clientHeight
  if (width <= 0 || height <= 0) throw Error('no overflow')
  const frames = []
  let last = await new Promise(requestAnimationFrame)
  const start = last
  while (last - start < ms) {
    const next = await new Promise(requestAnimationFrame)
    const phase = (next - start) / (rapid ? 90 : 900)
    pane.scrollTop = (height * (1 - Math.cos(phase))) / 2
    pane.scrollLeft = (width * (1 - Math.cos(phase * 1.5))) / 2
    frames.push(next - last)
    last = next
  }
  return {
    width,
    height,
    frames,
    fps: (1000 * frames.length) / (last - start),
    duration: last - start,
    nodes: document.querySelectorAll('*').length,
    rows: pane.querySelectorAll('tbody tr').length,
    cells: pane.querySelectorAll('td').length,
  }
}
