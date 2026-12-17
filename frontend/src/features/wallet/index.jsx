import { useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { api } from '../../core/api'
import { useAuth } from '../../core/auth'
import { bdt, dateTime } from '../../core/format'
import { Alert, Confirm, Loading } from '../../core/ui'
import { Activity, Transactions } from './Activity'
import AddFunds from './AddFunds'
import { HoldActions, Remaining, useEscrow } from './Escrow'
import { useSnapshot } from './useSnapshot'
import './wallet.css'

function PaymentStatus({ payments, reload }) {
  const [params, setParams] = useSearchParams()
  const [notice, setNotice] = useState('')
  const [checking, setChecking] = useState('')
  const returned = payments.find(p => p.tran_id === params.get('payment'))
  const pending = payments.filter(p => p.status === 'pending')
  const verified = returned?.status === 'verified'
  const check = async id => {
    setChecking(id)
    try {
      const { status } = await api('/wallet/payments/' + id + '/check', { method: 'POST' })
      setNotice(status === 'verified' ? 'Payment verified. Credit added.' :
        status === 'pending' ? 'Still waiting for verification.' : 'Payment was unsuccessful.')
    } catch (e) { setNotice(e.message) }
    finally { setChecking(''); reload() }
  }
  return <>
    {params.has('checkout') && <Alert kind={verified ? 'ok' : 'warn'} onClose={() => setParams({}, { replace: true })}>
      {verified ? bdt(returned.amount) + ' test credit verified and added.' :
        returned?.status === 'cancelled' || params.get('checkout') === 'cancel' ? 'Checkout cancelled. No credit confirmed.' :
        returned?.status === 'failed' ? 'Payment was declined. No credit was added.' :
          'Payment has not been verified. Check its status before trying again.'}
    </Alert>}
    <Alert kind="info" onClose={() => setNotice('')}>{notice}</Alert>
    {pending.map(p => <div key={p.tran_id} className="card between wrap wallet-pending">
      <div><b>{bdt(p.amount)} awaiting verification</b> · {dateTime(p.created_at)}<small className="muted">{p.tran_id}</small></div>
      <button className="btn btn-outline btn-sm" disabled={!!checking} onClick={() => check(p.tran_id)}>
        {checking === p.tran_id ? 'Checking…' : 'Check payment'}</button>
    </div>)}
  </>
}

function Withdraw({ available, onDone }) {
  const [amount, setAmount] = useState('')
  const [requestId] = useState(() => crypto.randomUUID())
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const submit = async () => {
    setBusy(true)
    try {
      await api('/wallet/withdraw', { method: 'POST', body: { amount, request_id: requestId } })
      onDone('Test withdrawal of ' + bdt(amount) + ' recorded.')
    } catch (e) { setBusy(false); setError(e.message) }
  }
  return <Confirm title="Withdraw earnings" confirmLabel="Confirm test withdrawal" onCancel={() => !busy && onDone()}
    disabled={!/^\d+(\.\d{1,2})?$/.test(amount) || Number(amount) <= 0 || Number(amount) > available}
    busy={busy} onConfirm={submit}>
    <p>This reduces your sandbox balance. No real money will be sent.</p>
    <div className="field"><label htmlFor="withdraw">Amount in BDT · {bdt(available)} available</label>
      <input className="input" type="number" id="withdraw" value={amount} min="0.01" step="0.01" max={available}
        disabled={busy} onChange={e => setAmount(e.target.value)} /></div>
    <Alert>{error}</Alert>
  </Confirm>
}

function Wallet({ host = false }) {
  const { user } = useAuth()
  const { holds, error: holdError } = useEscrow()
  const { data, error, reload } = useSnapshot(['/wallet', '/wallet/transactions', '/wallet/payments'])
  const [withdraw, setWithdraw] = useState(false)
  const [notice, setNotice] = useState('')
  const history = host ? '/host/wallet/transactions' : '/wallet/transactions'
  const problem = error && <Alert>{error} <button className="btn-link" onClick={reload}>Retry</button></Alert>
  if (!data) return problem || <Loading label="Opening wallet…" />
  const [summary, entries, payments] = data
  const available = summary.available_earnings
  return <div className="finance">
    <div className="page-head">
      <div><h1>{host ? 'Earnings & wallet' : 'Wallet'}</h1><p>Shared balance for renting compute and receiving host earnings</p></div>
      <div className="actions">
        <Link className="btn btn-outline" to={history}>Transaction history</Link>
        <Link className="btn btn-primary" to="/wallet/add-funds">+ Add funds</Link>
      </div>
    </div>
    {problem}
    <Alert>{holdError}</Alert>
    <Alert kind="ok" onClose={() => setNotice('')}>{notice}</Alert>
    <PaymentStatus payments={payments} reload={reload} />
    <div className="finance-grid wallet-overview">
      <section className="card pad-lg hero-gradient wallet-balance">
        <div className="balance-label">Available balance</div>
        <div className="balance-amount">{bdt(summary.balance)}</div>
        <dl className="balance-metrics">
          <div><dt>Held in escrow</dt><dd className="num">{bdt(summary.reserved)}</dd></div>
          <div><dt>Spent this month</dt><dd className="num">{bdt(summary.spent_this_month)}</dd></div>
          <div><dt>Host earnings</dt><dd className="num">{bdt(summary.host_earnings)}</dd></div>
        </dl>
      </section>
      <aside className="card quick-actions">
        <h2 className="section-title">Quick actions</h2>
        <Link className="btn btn-primary btn-block" to="/wallet/add-funds">Add funds</Link>
        {user.is_host ? <button className="btn btn-outline btn-block" onClick={() => setWithdraw(true)}
          disabled={!available} title={!available ? 'No available host earnings' : undefined}>Withdraw earnings</button>
          : <Link className="btn btn-outline btn-block" to="/rentals">My rentals</Link>}
        <div className="divider" />
        <div className="empty-note">{holds.length
          ? <Link to="/rentals">{holds.length} escrow {holds.length === 1 ? 'hold on ' : 'holds · '}
              <b>{holds.length === 1 ? holds[0].gpu : bdt(summary.reserved) + ' reserved'}</b></Link>
          : 'No active escrow holds'}</div>
      </aside>
    </div>
    {!!holds.length && <section className="panel wallet-panel">
      <div className="panel-head"><h3>Open escrow</h3><Link to="/rentals" className="btn btn-ghost btn-sm actions">My rentals</Link></div>
      {holds.map(h => <div className="wallet-hold" key={h.id}>
        <div><strong>{h.gpu} · #{h.id}</strong><small className="muted">{h.hours} h at {bdt(h.rate)}/hr locked</small></div>
        <div><strong>{bdt(h.held)} held</strong>
          <small className="muted">{h.status === 'requested' ? 'Awaiting approval' : h.minutes + ' min · ' + bdt(h.estimate) + ' estimated'}</small></div>
        <Remaining hold={h} />
        <HoldActions hold={h} />
      </div>)}
    </section>}
    <section className="panel wallet-panel">
      <div className="panel-head"><h3>Recent activity</h3><Link className="btn btn-ghost btn-sm actions" to={history}>View all</Link></div>
      <Activity entries={entries.slice(0, 5)} recent />
    </section>
    <p className="help">shurjoPay Sandbox · Test payments only. No real money is transferred.</p>
    {withdraw && <Withdraw available={available} onDone={msg => {
      setWithdraw(false)
      if (msg) { setNotice(msg); reload() }
    }} />}
  </div>
}

export const routes = [
  { path: '/wallet', element: <Wallet />, capability: 'researcher', nav: { label: 'Wallet', order: 40 } },
  { path: '/wallet/add-funds', element: <AddFunds />, capability: 'researcher' },
  { path: '/wallet/transactions', element: <Transactions base="/wallet" />, capability: 'researcher' },
  { path: '/host/wallet', element: <Wallet host />, capability: 'host', nav: { label: 'Earnings', order: 30 } },
  { path: '/host/wallet/transactions', element: <Transactions base="/host/wallet" />, capability: 'host' },
]
