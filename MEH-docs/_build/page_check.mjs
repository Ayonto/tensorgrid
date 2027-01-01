// Opens one page in the installed Chrome (DevTools protocol, no packages) and runs a check.
// node page_check.mjs '<json>'   json: { port, base, path, user, texts, js, mock, shot, width }
import { writeFileSync } from 'node:fs'
const a = JSON.parse(process.argv[2])
const made = await (await fetch(`http://127.0.0.1:${a.port}/json/new?about:blank`, { method: 'PUT' })).json()
const ws = new WebSocket(made.webSocketDebuggerUrl)
await new Promise((ok, no) => { ws.onopen = ok; ws.onerror = no })
let id = 0
const waiting = new Map(), errors = []
ws.onmessage = ({ data }) => {
  const m = JSON.parse(data)
  if (m.id) { waiting.get(m.id)?.(m); waiting.delete(m.id) }
  if (m.method === 'Runtime.exceptionThrown') errors.push(m.params.exceptionDetails.exception?.description || m.params.exceptionDetails.text)
  if (m.method === 'Runtime.consoleAPICalled' && m.params.type === 'error') errors.push(m.params.args.map((x) => x.value ?? x.description).join(' '))
}
const send = (method, params = {}) => new Promise((ok) => { waiting.set(++id, ok); ws.send(JSON.stringify({ id, method, params })) })
const run = async (expression) => {
  const r = (await send('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true })).result
  if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description || r.exceptionDetails.text)
  return r.result.value
}
const load = async (url) => { await send('Page.navigate', { url }); await new Promise((r) => setTimeout(r, 300)) }
const HELPERS = `
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  const text = () => document.body.textContent;
  const until = async (fn, ms = 12000) => { const end = Date.now() + ms; while (Date.now() < end) { try { if (await fn()) return true } catch {} await sleep(100) } throw new Error('Timed out: ' + fn) };
  const set = (el, v) => { const P = el.tagName === 'SELECT' ? HTMLSelectElement : el.tagName === 'TEXTAREA' ? HTMLTextAreaElement : HTMLInputElement;
    Object.getOwnPropertyDescriptor(P.prototype, 'value').set.call(el, v); el.dispatchEvent(new Event(el.tagName === 'SELECT' ? 'change' : 'input', { bubbles: true })) };
  const find = (s) => { const el = document.querySelector(s); if (!el) throw new Error('Not on the page: ' + s); return el };
  const type = async (s, v) => { await until(() => document.querySelector(s)); set(find(s), v); await sleep(120) };
  const pick = type;
  const click = (label) => { const el = [...document.querySelectorAll('button, a')].find((b) => b.textContent.trim() === label && !b.disabled); if (!el) throw new Error('No button: ' + label); el.click() };`
let fail = null
try {
  for (const d of ['Page', 'Runtime']) await send(d + '.enable')
  await send('Emulation.setDeviceMetricsOverride', { width: a.width || 1400, height: 950, deviceScaleFactor: 1, mobile: false })
  if (a.mock) {
    const [path, json] = a.mock.split(' => ')
    await send('Page.addScriptToEvaluateOnNewDocument', { source: `const real = window.fetch; window.fetch = (u, o) => String(u).endsWith(${JSON.stringify(path)}) ? Promise.resolve(new Response(${JSON.stringify(json)}, { status: 200 })) : real(u, o)` })
  }
  if (a.user) {
    await load(a.base + '/api/health')      // same address, but no app that could clear the new token
    await run(`(async () => { ${HELPERS} const r = await fetch('/api/auth/dev-login', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ user_id: ${a.user} }) }); localStorage.clear(); localStorage.tg_token = (await r.json()).token })()`)
  }
  await load(a.base + a.path)
  for (const t of a.texts || []) await run(`(async () => { ${HELPERS} await until(() => text().toLowerCase().includes(${JSON.stringify(t.toLowerCase())})) })()`)
  if (a.js && (await run(`(async () => { ${HELPERS} ${a.js} })()`)) !== true) fail = 'The browser check did not return true.'
} catch (e) { fail = e.message }
if (a.shot) writeFileSync(a.shot, Buffer.from((await send('Page.captureScreenshot')).result.data, 'base64'))
const body = fail ? await run('location.href + " :: " + document.body.innerText.slice(0, 1500)').catch(() => '') : ''
await fetch(`http://127.0.0.1:${a.port}/json/close/${made.id}`)
ws.close()
console.log(JSON.stringify({ ok: !fail && !errors.length, fail, errors: errors.slice(0, 5), body }))
