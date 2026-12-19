import { useEffect, useRef, useState } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'
import { api } from '../../core/api'
import { bdt, dateTime, timeAgo } from '../../core/format'
import { Alert, Loading } from '../../core/ui'
import { useSnapshot } from '../wallet/useSnapshot'
import './rentalUpdates.css'

function title(item) {
  if (item.event === 'queue_ended') return 'Rental ended with jobs waiting'
  if (item.event === 'requested') return item.for_host ? 'New rental request' : 'Awaiting host approval'
  if (item.event === 'confirmed') return 'Rental confirmed'
  return item.event === 'declined' ? 'Request declined' : 'Request cancelled'
}

export default function RentalUpdates() {
  const { data, error } = useSnapshot(['/rentals/notices'], 15000)
  const [open, setOpen] = useState(false)
  const [problem, setProblem] = useState('')
  const [busy, setBusy] = useState(false)
  const ref = useRef(null)
  const toggle = useRef(null)
  const navigate = useNavigate()
  const location = useLocation()
  const items = data?.[0] || []
  const unread = items.filter(item => !item.read).length
  const newest = data && Math.max(0, ...items.map(item => item.id))
  const previous = useRef()
  const refresh = () => window.dispatchEvent(new Event('tg:escrow'))

  useEffect(() => { setOpen(false) }, [location])
  useEffect(() => {
    // An approval may arrive while the researcher is still viewing a pending request.
    const changed = previous.current != null && newest > previous.current
    previous.current = newest
    if (changed) refresh()
  }, [newest])
  useEffect(() => {
    if (!open) return
    const outside = e => { if (!ref.current?.contains(e.target)) setOpen(false) }
    const escape = e => {
      if (e.key === 'Escape') { setOpen(false); toggle.current?.focus() }
    }
    document.addEventListener('pointerdown', outside)
    document.addEventListener('keydown', escape)
    return () => {
      document.removeEventListener('pointerdown', outside)
      document.removeEventListener('keydown', escape)
    }
  }, [open])

  const visit = async item => {
    if (busy) return
    setProblem('')
    setBusy(true)
    try {
      if (!item.read) {
        await api('/rentals/notices/' + item.id + '/read', { method: 'POST' })
      }
      // Pull the latest status before opening a rental in a tab that may have been idle.
      refresh()
      navigate(item.event === 'queue_ended' ? '/jobs/queue?rental_id=' + item.rental_id :
        item.for_host ? '/host/rentals?node=' + item.node_id : '/rentals?rental=' + item.rental_id)
    } catch (e) { setProblem(e.message) }
    finally { setBusy(false) }
  }

  return <div ref={ref} className="rental-updates">
    <button type="button" className="updates-toggle" ref={toggle} aria-label="Rental updates" aria-expanded={open}
      title="Rental updates" onClick={() => { if (!open) refresh(); setOpen(!open) }}>
      <svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8"
        strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
        <path d="M18 8a6 6 0 0 0-12 0c0 6-2.5 7-2.5 9h17C20.5 15 18 14 18 8ZM10 20a2.3 2.3 0 0 0 4 0" />
      </svg>
      {unread > 0 && <span className="updates-count" aria-hidden="true">{unread >= 20 ? '20+' : unread}</span>}
    </button>
    <span className="updates-live" role="status">{unread > 0 && unread + ' unread rental updates'}</span>
    {open && <section className="updates-popup" aria-label="Rental updates">
      <div className="panel-head"><h3>Rental updates</h3><button className="btn-link actions" onClick={refresh}>Refresh</button></div>
      {(error || problem) && <Alert>{problem || error}</Alert>}
      {!data && !error && <Loading />}
      {data && !items.length && <div className="panel-body muted">Requests and booking confirmations will appear here.</div>}
      {items.map(item => <button key={item.id} className={'update-item' + (item.read ? '' : ' unread')}
        disabled={busy} onClick={() => visit(item)}>
        <span className="between"><strong>{title(item)}</strong>
          <small title={dateTime(item.created_at)}>{timeAgo(item.created_at)}</small>
        </span>
        <span>{item.gpu_model} · Rental #{item.rental_id} · {item.for_host ? 'Host' : 'Researcher'}</span>
        {item.event === 'queue_ended'
          ? <small>{item.unstarted_count} {item.unstarted_count === 1 ? 'job' : 'jobs'} did not start. View queue</small>
          : <small>{item.hours} h × {bdt(item.locked_rate)}/hr · {bdt(item.amount)} {
            ['declined', 'cancelled'].includes(item.event) ? 'returned' : 'reserved at booking'}</small>}
      </button>)}
    </section>}
  </div>
}
