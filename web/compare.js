const $ = id => document.getElementById(id)
const EXPLAIN = {
  words: 'Ordered by how many words they share, with rare words counting more.',
  meaning: 'Ordered by how close their overall meaning is, even when the words differ.',
  cause: 'An AI compares each one on what actually happened and under what conditions. Equal scores keep the order from “Same meaning”.',
}
let found = null, lens = 'meaning', picked = null, shown = false, run = 0, asked = null

async function call(path, body) {
  let reply
  try {
    reply = await fetch(path, body && { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) })
  } catch { throw new Error('Samecause has stopped. Start it again, then reload this page.') }
  const data = await reply.json()
  if (!reply.ok) throw new Error(data.error)
  return data
}

function make(tag, name, text) {
  const e = document.createElement(tag)
  if (name) e.className = name
  if (text !== undefined) e.textContent = text
  return e
}

const press = (buttons, on) => buttons.forEach(b => b.setAttribute('aria-pressed', on(b)))
const order = () => !found ? [] : lens === 'cause' ? found.judged?.order ?? [] : found[lens]

function drawPair() {
  const pair = $('pair'), other = found?.candidates[picked]
  $('leftTitle').textContent = found?.report.title ?? ''
  $('rightTitle').textContent = other?.title ?? ''
  const s = lens === 'cause' && found?.judged?.scores[picked]
  const total = s ? s[0] + s[1] : null
  // 6 of 6 almost covers; 0 leaves a clear gap
  pair.style.setProperty('--apart', total === null ? .5 : .55 - total * .083)
  $('closeness').textContent = pair.dataset.state === 'working' ? 'Comparing ten complaints. This can take a minute.'
    : !other ? '' : total === null ? 'Choose "Same cause" to compare them.' : `The AI scores this pair ${total} out of 6.`
}

function dots(label, n) {
  const row = make('span', 'dots')
  row.append(make('span', 'sr', `${label}: ${n} of 3.`))
  for (let i = 0; i < 3; i++) row.append(make('i', i < n ? 'on' : ''))
  row.title = `${label}: ${n} of 3`
  return row
}

function drawList() {
  const list = $('list'), before = new Map([...list.children].map(e => [e.dataset.n, e.getBoundingClientRect().top]))
  list.replaceChildren(...order().map((n, i) => {
    const row = make('li'), b = make('button'), title = make('span', 'title', found.candidates[n].title)
    row.dataset.n = n; b.type = 'button'
    b.setAttribute('aria-pressed', n === picked)
    if (shown && found.answers?.includes(n)) { row.className = 'true'; title.append(make('small', '', 'Confirmed by a person')) }
    b.append(make('span', 'place', i + 1), title)
    const s = lens === 'cause' && found.judged.scores[n]
    if (s) { const m = make('span', 'marks'); m.append(dots('What happened', s[0]), dots('Conditions', s[1])); b.append(m) }
    b.onclick = () => { picked = n; drawList(); drawPair() }
    row.append(b)
    return row
  }))
  if (!matchMedia('(prefers-reduced-motion: reduce)').matches) for (const e of list.children) {
    const moved = before.get(e.dataset.n) - e.getBoundingClientRect().top
    if (moved) e.animate([{ transform: `translateY(${moved}px)` }, { transform: 'none' }], { duration: 450, easing: 'cubic-bezier(.3,1,.4,1)' })
  }
  press(document.querySelectorAll('[data-lens]'), b => b.dataset.lens === lens)
  $('explain').textContent = EXPLAIN[lens]
  $('reveal').hidden = !found?.answers || shown || !order().length
  $('answer').textContent = ''
  if (shown) {
    const at = order().findIndex(n => found.answers.includes(n))
    $('answer').textContent = at < 0 ? 'The confirmed match is not in this list.' : `The confirmed match is number ${at + 1} here.`
  }
}

function draw() {
  const r = found?.report, box = $('report'), j = found?.judged
  box.hidden = !r
  if (r) {
    box.querySelector('h3').textContent = r.title
    box.querySelector('.body').textContent = r.body
    const link = box.querySelector('a'); link.hidden = r.number < 0
    link.href = `https://github.com/microsoft/vscode/issues/${r.number}`
  }
  $('reading').hidden = !(j && lens === 'cause')
  if (j) { $('happened').textContent = j.happened; $('conditions').textContent = j.conditions }
  drawList(); drawPair()
}

async function search(request) {
  const mine = ++run
  asked = request; found = null; shown = false; lens = 'meaning'; picked = null
  $('pair').dataset.state = 'idle'; draw(); $('status').textContent = 'Searching…'
  try {
    const data = await call('/api/search', request)
    if (mine !== run) return
    found = data; picked = found.meaning[0]; $('status').textContent = ''
  } catch (e) { if (mine === run) $('status').textContent = e.message }
  if (mine === run) draw()
}

async function useLens(next) {
  if (!found) return
  lens = next
  if (next === 'cause' && !found.judged && $('pair').dataset.state !== 'working') {
    const mine = run
    $('pair').dataset.state = 'working'; $('status').textContent = ''; draw()
    try {
      const judged = await call('/api/lenses', asked)
      if (mine === run) { found.judged = judged }
    } catch (e) { if (mine === run) $('status').textContent = e.message }
    if (mine !== run) return
    $('pair').dataset.state = 'idle'
  }
  const best = order()[0]
  if (best) picked = best
  draw()
}

function bar(v) {
  const e = make('div', 'bar', ''), i = make('i')
  i.style.setProperty('--v', v); e.append(make('span', '', `${Math.round(v * 100)}%`), i)
  return e
}

function source(own) {
  $('ownBox').hidden = !own; $('realBox').hidden = own
  press([$('useReal'), $('useOwn')], b => (b.id === 'useOwn') === own)
  if (own) $('own').focus(); else search({ query: +$('picker').value })
}

$('useReal').onclick = () => source(false)
$('useOwn').onclick = () => source(true)
$('picker').onchange = () => search({ query: +$('picker').value })
$('ownBox').onsubmit = e => { e.preventDefault(); search({ text: $('own').value }) }
$('reveal').onclick = () => { shown = true; draw() }
document.querySelectorAll('[data-lens]').forEach(b => b.onclick = () => useLens(b.dataset.lens))

call('/api/overview').then(o => {
  $('pool').textContent = o.reports.toLocaleString('en')
  $('picker').append(...o.cases.map(c => { const e = make('option', '', c.title); e.value = c.number; return e }))
  $('table').append(...o.table.map(r => {
    const tr = make('tr'), th = make('th', '', r.label); th.scope = 'row'
    const w = make('td'), m = make('td'); w.append(bar(r.words)); m.append(bar(r.meaning))
    tr.append(th, make('td', '', r.count), w, m); return tr
  }))
  if (o.first) for (const [k, label] of [['B', 'Same meaning'], ['D', 'AI judge, no lenses'], ['E', 'AI judge, two lenses']]) {
    const row = make('div', 'row'); row.append(make('span', '', label), bar(o.first[k])); $('first').append(row)
  } else $('first').textContent = 'The test of the two lenses has not finished yet.'
  const start = o.cases.find(c => c.number === 114274) ?? o.cases[0]
  $('picker').value = start.number
  search({ query: start.number })
}).catch(e => { $('status').textContent = e.message })
