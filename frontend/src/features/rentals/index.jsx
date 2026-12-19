import { useState } from 'react'
import { Link, useLocation, useSearchParams } from 'react-router-dom'
import { bdt, dateTime } from '../../core/format'
import { Alert, Empty, Loading, StatusBadge } from '../../core/ui'
import { useSnapshot } from '../wallet/useSnapshot'
import { HoldActions, Remaining, useEscrow } from '../wallet/Escrow'
import Booking from './Booking'
import HostRentals from './HostRentals'

function Usage({ rental, hold }) {
  if (rental.status === 'requested' || (rental.status === 'active' && !hold)) return '—'
  const minutes = hold?.minutes ?? rental.used_minutes
  const elapsed = minutes >= 60 ? Math.floor(minutes / 60) + 'h ' + minutes % 60 + 'm' : minutes + 'm'
  return <>
    <span className="num">{elapsed} · {bdt(hold?.estimate ?? rental.actual_cost)}</span>
    {hold && <small className="muted">Estimated</small>}
  </>
}

function MyRentals() {
  const [filter, setFilter] = useState('all')
  const [params, setParams] = useSearchParams()
  const selected = params.get('rental')
  const [booking, setBooking] = useState(useLocation().state?.booking)
  const { holds, error: holdError } = useEscrow()
  const { data, error, reload } = useSnapshot(['/rentals', '/jobs'], 10000)
  const [rentals, jobs] = data || [[], []]
  const confirmed = booking && rentals.some(r =>
    r.id === booking.id && r.status === booking.status && r.hours === booking.hours)
  const rows = rentals.filter(r => selected ? String(r.id) === selected : filter === 'all' || r.status === filter)
  const filters = ['all', 'requested', 'active', 'completed', 'interrupted', 'cancelled']
  return <div className="finance">
    <div className="page-head">
      <div><h1>My rentals</h1><p>Reservations you've requested or used</p></div>
      <div className="actions"><Link className="btn btn-outline btn-sm" to="/marketplace">Browse GPUs</Link></div>
    </div>
    {!selected && confirmed && <Alert kind="ok" onClose={() => setBooking(null)}>{booking.message}</Alert>}
    <Alert>{holdError}</Alert>
    {error && <Alert>{error} <button className="btn-link" onClick={reload}>Retry</button></Alert>}
    <div className="filterbar finance-filters" role="group" aria-label="Rental status">
      {selected && <button className="chip sm on" onClick={() => { setParams({}); setFilter('all') }}
        aria-label="Show all rentals">Rental #{selected} ×</button>}
      {filters.map(status => <button key={status} className={'chip sm' + (!selected && filter === status ? ' on' : '')}
        aria-pressed={!selected && status === filter} onClick={() => { if (selected) setParams({}); setFilter(status) }}>
        {status[0].toUpperCase() + status.slice(1)}
      </button>)}
    </div>
    <section className="panel">
      {!data && !error && <Loading />}
      {data && !rows.length && (rentals.length
        ? <Empty title="No matching rentals">Choose a different status to see other reservations.</Empty>
        : <Empty title="No rentals yet">Choose an available GPU in the marketplace to reserve time.</Empty>)}
      {!!rows.length && <table className="table stack-table finance-table rentals-table">
        <thead><tr><th>Node / Host</th><th>Hours</th><th>Rate (locked)</th><th>Status</th><th>Used · cost</th><th aria-label="Actions" /></tr></thead>
        <tbody>{rows.map(r => {
          const hold = holds.find(h => h.id === r.id && h.status === r.status)
          const job = jobs.find(j => j.rental_id === r.id && j.status !== 'draft')
          const open = ['active', 'requested'].includes(r.status)
          return <tr key={r.id}>
            <td className="finance-main">
              <span className="t-main">{r.node_gpu_model} <small className="muted">#{r.id}</small></span>
              <small className="muted" title={dateTime(r.created_at)}>{r.host_name}</small>
            </td>
            <td className="num" data-label="Hours"><div><span>{r.hours} h</span>
              {open && <small className="muted">{bdt(r.max_cost)} held</small>}</div></td>
            <td className="num" data-label="Rate (locked)">{bdt(r.locked_rate)}/hr</td>
            <td data-label="Status"><div><StatusBadge status={r.status} />{hold && <Remaining hold={hold} />}</div></td>
            <td data-label="Used · cost"><div><Usage rental={r} hold={hold} /></div></td>
            <td className="right-align row-actions">
              {hold ? <HoldActions hold={hold} showQueue /> : open ? <small className="muted">Updating…</small> :
                job ? <Link className="btn btn-ghost btn-sm" to={'/jobs/' + job.id}>Results</Link> :
                <Link className="btn btn-ghost btn-sm" to={'/wallet/transactions?rental=' + r.id}>View billing</Link>}
            </td>
          </tr>
        })}</tbody>
      </table>}
    </section>
  </div>
}

export const routes = [
  { path: '/rentals/new/:nodeId', element: <Booking />, capability: 'researcher' },
  { path: '/rentals', element: <MyRentals />, capability: 'researcher', nav: { label: 'Rentals', order: 20 } },
  { path: '/host/rentals', element: <HostRentals />, capability: 'host', nav: { label: 'Pricing & Rentals', order: 20 } },
]
