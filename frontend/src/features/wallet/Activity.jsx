import { useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { bdt, dateTime, toDate } from '../../core/format'
import { Alert, Empty, Loading } from '../../core/ui'
import { useSnapshot } from './useSnapshot'

const types = {
  topup: ['Top-up', 'accent'], escrow: ['Escrow', 'info'], charge: ['Charge', 'busy'],
  earning: ['Earning', 'accent'], refund: ['Refund', 'ok'], payout: ['Withdrawal', 'off'],
  reversal: ['Reversal', 'err'],
}

function recentDate(value) {
  const date = toDate(value)
  const today = new Date()
  const yesterday = new Date()
  yesterday.setDate(today.getDate() - 1)
  if (date.toDateString() === today.toDateString()) return 'Today ' +
    date.toLocaleTimeString('en-GB', { hour: '2-digit', minute: '2-digit' })
  if (date.toDateString() === yesterday.toDateString()) return 'Yesterday'
  return date.toLocaleDateString('en-GB', { day: 'numeric', month: 'short', year: 'numeric' })
}

export function Activity({ entries, recent = false }) {
  if (!entries.length) return <Empty title={recent ? 'No activity yet' : 'No transactions to show'}>
    {recent ? 'Top-ups, reservations, charges and refunds will appear here.' : 'Try a different filter or search term.'}
  </Empty>
  return <table className="table stack-table finance-table activity-table">
    <thead><tr>
      <th>Date</th><th>{recent ? 'Description' : 'Reference'}</th><th>Type</th>
      <th className="right-align">Amount</th>{!recent && <th>Status</th>}<th className="right-align">Balance</th>
    </tr></thead>
    <tbody>{entries.map(t => {
      const [type, color] = types[t.type] || [t.type, 'off']
      return <tr key={t.id}>
        <td data-label="Date" className="muted" title={dateTime(t.created_at)}>
          {recent ? recentDate(t.created_at) : dateTime(t.created_at)}
        </td>
        <td className="finance-main">
          <span className="t-main">{t.reference || type}</span>
          {!recent && t.gateway_ref && <small className="muted">{t.gateway_ref}</small>}
        </td>
        <td data-label="Type"><span className={'badge ' + color}>{type}</span></td>
        <td className={'right-align num' + (t.amount > 0 ? ' credit' : '')} data-label="Amount">
          {t.amount > 0 ? '+' : t.amount < 0 ? '−' : ''}{bdt(Math.abs(t.amount))}
        </td>
        {!recent && <td data-label="Status"><span className={'badge ' + (t.status === 'held' ? '' : 'ok')}>{t.status}</span></td>}
        <td className="right-align num" data-label="Balance">{bdt(t.balance_after)}</td>
      </tr>
    })}</tbody>
  </table>
}

function exportCsv(rows) {
  const header = ['Date (UTC)', 'Reference', 'Type', 'Amount (BDT)', 'Status', 'Available balance (BDT)', 'Order ID']
  const escape = value => {
    const safe = typeof value === 'string' && /^[\s]*[=+@-]/.test(value) ? "'" + value : value
    return '"' + String(safe ?? '').replaceAll('"', '""') + '"'
  }
  const data = [header, ...rows.map(t => [toDate(t.created_at).toISOString(), t.reference, t.type, t.amount,
    t.status, t.balance_after, t.gateway_ref])]
  const csv = data.map(row => row.map(escape).join(',')).join('\r\n')
  const url = URL.createObjectURL(new Blob(['\uFEFF', csv], { type: 'text/csv;charset=utf-8' }))
  const a = document.createElement('a')
  a.href = url
  a.download = 'tensorgrid-transactions.csv'
  a.click()
  setTimeout(() => URL.revokeObjectURL(url), 1000)
}

export function Transactions({ base }) {
  const [params, setParams] = useSearchParams()
  const rental = params.get('rental')
  const { data, error, reload } = useSnapshot(['/wallet/transactions'])
  const [type, setType] = useState('')
  const [query, setQuery] = useState('')
  const [limit, setLimit] = useState(25)
  const ledger = data?.[0] || []
  // Ledger events are immutable. A charge or refund closes all holds for that rental.
  const closed = new Set(ledger.filter(t => t.rental_id && ['charge', 'refund'].includes(t.type)).map(t => t.rental_id))
  const entries = ledger.map(t => t.type === 'escrow' && closed.has(t.rental_id) ? { ...t, status: 'released' } : t)
  const term = query.trim().toLowerCase()
  const rows = entries.filter(t => (!rental || String(t.rental_id) === rental) && (!type || t.type === type) && (!term ||
    [t.reference, t.gateway_ref, t.created_at.slice(0, 10), dateTime(t.created_at), t.status]
      .some(text => text?.toLowerCase().includes(term))))
  const filters = Object.entries(types).filter(([key]) =>
    !['payout', 'reversal'].includes(key) || entries.some(t => t.type === key))

  return <div className="finance">
    <div className="breadcrumb"><Link to={base}><b>Wallet</b></Link> / Transactions</div>
    <div className="page-head">
      <div><h1>Transactions</h1><p>Complete record of top-ups, escrow, charges, earnings and refunds</p></div>
      <div className="actions"><button className="btn btn-outline btn-sm" disabled={!rows.length}
        onClick={() => exportCsv(rows)}>Export CSV</button></div>
    </div>
    <div className="filterbar finance-filters" role="group" aria-label="Transaction type">
      {rental && <button className="chip sm on" onClick={() => setParams({})} aria-label="Clear rental filter">Rental #{rental} ×</button>}
      {[[ '', ['All'] ], ...filters].map(([key, [name]]) =>
        <button key={key} className={'chip sm' + (type === key ? ' on' : '')}
          aria-pressed={type === key} onClick={() => { setType(key); setLimit(25) }}>{name}</button>)}
      <label className="search">
        <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true">
          <circle cx="10.5" cy="10.5" r="7" /><path d="m16 16 5 5" />
        </svg>
        <input type="search" placeholder="Filter by reference or date…" aria-label="Filter by reference or date"
          value={query} onChange={e => { setQuery(e.target.value); setLimit(25) }} />
      </label>
    </div>
    {error && <Alert>{error} <button className="btn-link" onClick={reload}>Retry</button></Alert>}
    {data ? <div className="panel">
      <Activity entries={rows.slice(0, limit)} />
      {limit < rows.length && <div className="panel-body"><button className="btn btn-outline btn-sm"
        onClick={() => setLimit(n => n + 25)}>Show more</button></div>}
    </div> : !error && <Loading />}
    {rows.some(t => t.type === 'charge') && <p className="help">Compute charges come out of escrow. The balance column shows available credit after each entry.</p>}
  </div>
}
