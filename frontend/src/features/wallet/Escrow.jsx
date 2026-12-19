import { createContext, useCallback, useContext, useEffect, useRef, useState } from 'react'
import { Link, useLocation } from 'react-router-dom'
import { api } from '../../core/api'
import { bdt, dateTime, toDate } from '../../core/format'
import { Alert, Confirm } from '../../core/ui'

const Escrow = createContext(null)
export const useEscrow = () => useContext(Escrow)

export function EscrowProvider({ children }) {
  const [snapshot, setSnapshot] = useState(null)
  const [error, setError] = useState('')
  const [attempt, setAttempt] = useState(0)
  const [now, setNow] = useState(0)
  const { pathname } = useLocation()
  const [action, setAction] = useState(null)
  const [notice, setNotice] = useState(null)
  useEffect(() => { setNotice(null); setAction(null) }, [pathname])
  const reload = useCallback(() => setAttempt(n => n + 1), [])
  useEffect(() => {
    let closed = false, timer, clock
    async function load() {
      try {
        const data = await api('/wallet/holds')
        if (closed) return
        clearInterval(clock)
        const start = performance.now()
        const tick = () => setNow(toDate(data.server_time).getTime() + performance.now() - start)
        tick()
        if (data.holds.length) clock = setInterval(tick, 1000)
        setError('')
        setSnapshot(data)
      } catch (e) {
        if (!closed) setError(e.message)
      }
      if (!closed) timer = setTimeout(load, 15000)
    }
    load()
    window.addEventListener('tg:escrow', reload)
    window.addEventListener('focus', reload)
    return () => {
      closed = true
      clearTimeout(timer)
      clearInterval(clock)
      window.removeEventListener('tg:escrow', reload)
      window.removeEventListener('focus', reload)
    }
  }, [reload, attempt])

  const holds = (snapshot?.holds || []).map(h => ({
    ...h, seconds: h.ends_at ? Math.max(0, Math.ceil((toDate(h.ends_at) - now) / 1000)) : null,
  }))
  const ending = holds.filter(h => h.seconds > 0 && h.seconds <= 300)
  const open = (hold, kind) => {
    setNotice(null)
    setAction({ ...hold, kind, requestId: crypto.randomUUID() })
  }
  return <Escrow.Provider value={{ holds, reload, error, open }}>
    {ending.map(hold => (
      <Alert key={hold.id} kind="warn">Five minutes or less remaining on {hold.gpu} #{hold.id}.{' '}
        <button className="btn-link" onClick={() => open(hold, 'extend')}>Review and extend</button>
      </Alert>
    ))}
    {notice && <Alert kind={notice.kind} onClose={() => setNotice(null)}>{notice.text}</Alert>}
    {children}
    {action && <EscrowDialog action={action} current={holds.find(h => h.id === action.id)}
      close={() => setAction(null)} onNotice={setNotice} />}
  </Escrow.Provider>
}

export const validHours = hours => /^[1-9]\d*$/.test(hours) && Number(hours) <= 35000000

export function Hours({ hours, setHours, busy, presets = false }) {
  const input = useRef(null)
  const options = [1, 3, 6, 12, 24]
  return <div className="field hour-picker">
    <label htmlFor="rental-hours">{presets ? 'How many hours to rent?' : 'Extra hours'}</label>
    {presets && <div className="filterbar hour-options">
      {options.map(n => <button type="button" key={n} aria-pressed={Number(hours) === n} disabled={busy}
        className={'chip' + (Number(hours) === n ? ' on' : '')} onClick={() => setHours(String(n))}>{n} h</button>)}
      <button type="button" className={'chip' + (options.includes(Number(hours)) ? '' : ' on')} disabled={busy}
        onClick={() => { input.current.focus(); input.current.select() }}>Custom</button>
    </div>}
    <div className="filterbar">
      <div className="stepper">
        <button type="button" aria-label="Decrease hours" disabled={busy || !(Number(hours) > 1)}
          onClick={() => setHours(String(Math.ceil(Number(hours)) - 1))}>−</button>
        <input id="rental-hours" ref={input} value={hours} type="number" min="1" max="35000000" step="1"
          disabled={busy} onChange={e => setHours(e.target.value)} />
        <button type="button" aria-label="Increase hours" disabled={busy || Number(hours) >= 35000000}
          onClick={() => setHours(String(Math.max(1, Math.floor(Number(hours)) + 1)))}>+</button>
        <span className="unit">hours</span>
      </div>
      {validHours(hours) ? <span className="help">Whole hours only</span> :
        <span className="err">Enter a positive whole number of hours.</span>}
    </div>
  </div>
}

function EscrowDialog({ action, current, close, onNotice }) {
  const [hours, setHours] = useState('1')
  const [busy, setBusy] = useState(false)
  const extending = action.kind === 'extend'
  const cancelling = action.kind === 'cancel'
  const submit = async () => {
    setBusy(true)
    try {
      const bill = await api('/rentals/' + action.id + '/' + action.kind, {
        method: 'POST', body: extending
          ? { hours: Number(hours), expected_hours: action.hours, request_id: action.requestId } : {},
      })
      const text = extending ? 'Rental extended until ' + dateTime(bill.ends_at) + '.' :
        'Rental #' + bill.id + ' ended. ' + bdt(bill.actual_cost) + ' charged for ' + bill.used_minutes +
        ' min. ' + bdt(bill.max_cost - bill.actual_cost) + ' returned to your wallet.'
      onNotice({ kind: 'ok', text })
    } catch (e) { onNotice({ kind: 'err', text: e.message }) }
    finally {
      close()
      window.dispatchEvent(new Event('tg:escrow'))
    }
  }
  return <Confirm title={extending ? 'Extend rental' : cancelling ? 'Cancel request?' : 'End rental?'}
    confirmLabel={extending ? 'Confirm extension' : cancelling ? 'Cancel request' : 'End rental'}
    busy={busy} disabled={!current || (extending && (!validHours(hours) || !current.seconds))}
    onCancel={() => !busy && close()} onConfirm={submit}>
    {extending ? <>
      <p>{action.gpu} stays at {bdt(action.rate)}/hr. Extra time starts after the current booking.</p>
      <Hours {...{ hours, setHours, busy }} />
      {validHours(hours) && <div className="between"><span>Additional escrow</span>
        <b className="num">{bdt(action.rate * Number(hours))}</b></div>}
    </> : <p>{cancelling ? 'All held funds will return to your wallet.' :
      'This stops access to the node and interrupts running jobs. We bill full minutes through the last valid report and refund unused escrow.'}</p>}
    {!current && <Alert>This rental has ended.</Alert>}
  </Confirm>
}

export function Remaining({ hold }) {
  const s = hold.seconds
  if (s === null) return null
  const clock = [Math.floor(s / 3600), Math.floor(s % 3600 / 60), s % 60].map(n => String(n).padStart(2, '0')).join(':')
  return <small className={s <= 300 ? 'time-warning' : 'muted'} title={'Ends ' + dateTime(hold.ends_at)}>
    {!s ? 'Settling…' : clock + ' left' + (s <= 300 ? ' · Ending soon' : '')}
  </small>
}

export function HoldActions({ hold, showQueue = false }) {
  const { open } = useEscrow()
  if (hold.status === 'requested') return <button className="btn btn-ghost btn-sm"
    onClick={() => open(hold, 'cancel')}>Cancel</button>
  return <div className="hold-actions">
    <button className="btn btn-ghost btn-sm" disabled={!hold.seconds} onClick={() => open(hold, 'complete')}>End rental</button>
    <button className="btn btn-outline btn-sm" disabled={!hold.seconds} onClick={() => open(hold, 'extend')}>Extend</button>
    {showQueue && hold.seconds > 0 && <Link className="btn btn-outline btn-sm" to={'/jobs/queue?rental_id=' + hold.id}>Queue</Link>}
    {hold.seconds > 0 && <Link className="btn btn-primary btn-sm" to={'/jobs/new?rental_id=' + hold.id}>Run a job</Link>}
  </div>
}
