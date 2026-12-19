import { useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { api } from '../../core/api'
import { bdt, dateTime, timeAgo } from '../../core/format'
import { Alert, Confirm, Empty, Loading, NodeStatus, Switch } from '../../core/ui'
import { useSnapshot } from '../wallet/useSnapshot'

function PriceEditor({ node, onUpdate }) {
  const [rate, setRate] = useState(String(node.hourly_rate))
  const [auto, setAuto] = useState(node.auto_accept)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const valid = /^\d+(\.\d{1,2})?$/.test(rate) && Number(rate) > 0 && Number(rate) <= 100000
  const save = async e => {
    e.preventDefault()
    if (!valid || busy) return
    setBusy(true)
    setError('')
    try {
      await api('/rentals/host/nodes/' + node.id + '/pricing', {
        method: 'PUT', body: { hourly_rate: rate, auto_accept: auto },
      })
      onUpdate('Price and approval settings saved for ' + node.gpu_model + '.')
    } catch (e) { setError(e.message) }
    finally { setBusy(false) }
  }
  return <form className="card stack finance-summary" onSubmit={save}>
    <h2 className="section-title">Hourly price</h2>
    <div className="field">
      <label htmlFor="node-rate">Rate for new rentals</label>
      <div className="input-group">
        <span className="prefix">৳</span>
        <input id="node-rate" type="number" inputMode="decimal" min="0.01" max="100000" step="0.01" required
          value={rate} onChange={e => setRate(e.target.value)} disabled={busy} />
      </div>
      {!valid && <div className="err">Enter a rate from ৳0.01 to ৳100,000.</div>}
    </div>
    <div className="between approval"><span>Auto-accept when free</span>
      <Switch label="Auto-accept when free" disabled={busy} on={auto} onChange={setAuto} />
    </div>
    <p className="help">{auto ? 'Researchers can start immediately when this node is available.'
      : 'You approve each request before billing starts.'}</p>
    <Alert>{error}</Alert>
    <button className="btn btn-primary btn-block" type="submit" disabled={!valid || busy}>{busy ? 'Saving…' : 'Update price'}</button>
    <div className="empty-note">New prices apply to future rentals only. Existing requests and active sessions keep their locked rates.</div>
    {!node.accept_new_rentals && <div className="help">This node is closed to new rentals.{' '}
      <Link className="btn-link" to={'/host/nodes/' + node.id + '/edit'}>Edit availability</Link></div>}
  </form>
}

function Sessions({ node, requests, active, onUpdate }) {
  const [action, setAction] = useState(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const unavailable = !node.rental_available || active.length > 0
  const respond = async () => {
    setBusy(true)
    setError('')
    try {
      const result = await api('/rentals/' + action.rental.id + '/' + action.kind, { method: 'POST' })
      window.dispatchEvent(new Event('tg:escrow'))
      onUpdate(result.status === 'active' ? 'Rental #' + result.id + ' is active at ' + bdt(result.locked_rate) + '/hr.' :
        'Request declined. ' + bdt(result.max_cost) + ' returned to the researcher.')
    } catch (e) { setError(e.message); onUpdate('') }
    finally { setBusy(false); setAction(null) }
  }
  const accept = action?.kind === 'approve'
  return <div>
    <Alert onClose={() => setError('')}>{error}</Alert>
    <section className="panel host-sessions">
      <div className="panel-head"><h3>Rental requests</h3><span className={'actions badge ' + (requests.length ? 'busy' : 'off')}>{requests.length} pending</span></div>
      {requests.length ? <table className="table stack-table finance-table">
        <thead><tr><th>Researcher</th><th>Hours</th><th>Rate</th><th aria-label="Actions" /></tr></thead>
        <tbody>{requests.map(r => <tr key={r.id}>
          <td className="finance-main"><span className="t-main">{r.renter_name}</span><small className="muted">#{r.id} · {timeAgo(r.created_at)}</small></td>
          <td data-label="Hours" className="num">{r.hours} h</td>
          <td data-label="Rate" className="num">{bdt(r.locked_rate)}/hr</td>
          <td className="right-align row-actions"><div className="hold-actions">
            <button className="btn btn-ghost btn-sm" onClick={() => setAction({ rental: r, kind: 'decline' })}>Decline</button>
            <button className="btn btn-primary btn-sm" disabled={unavailable}
              onClick={() => setAction({ rental: r, kind: 'approve' })}>Accept</button>
          </div></td>
        </tr>)}</tbody>
      </table> : <div className="panel-body muted">No pending requests for this node.</div>}
      {unavailable && !!requests.length && <div className="panel-body muted">{node.verification_status !== 'verified'
        ? <Link className="btn-link" to={'/host/nodes/' + node.id + '/verification'}>Verify this node before approval</Link>
        : node.status === 'online' && node.accept_new_rentals
        ? 'A recent live GPU report is required before approval.' : 'You can accept a request when the node is available.'}</div>}
      <div className="panel-head"><h3>Active sessions</h3><span className="badge accent actions">Rate locked</span></div>
      {active.length ? <>
        <table className="table stack-table finance-table">
          <thead><tr><th>Researcher</th><th>Started</th><th>Locked rate</th><th>Est. earnings</th><th>Status</th></tr></thead>
          <tbody>{active.map(r => <tr key={r.id}>
            <td className="finance-main"><span className="t-main">{r.renter_name}</span>
              <small className="muted">#{r.id} · {r.hours} h · {bdt(r.max_cost)} held</small></td>
            <td className="muted" title={dateTime(r.started_at)} data-label="Started">{timeAgo(r.started_at)}</td>
            <td className="num" data-label="Locked rate">{bdt(r.locked_rate)}/hr</td>
            <td className="num" data-label="Est. earnings">{bdt(r.estimated_cost)}</td>
            <td data-label="Status"><span className="badge ok"><span className="dot" />Running</span></td>
          </tr>)}</tbody>
        </table>
        <div className="panel-body"><div className="empty-note">{active[0].locked_rate !== node.hourly_rate
          ? active[0].renter_name + ' keeps the locked rate of ' + bdt(active[0].locked_rate) + '/hr. New rentals cost ' + bdt(node.hourly_rate) + '/hr.'
          : 'Earnings are estimated from confirmed minutes and credited when the rental ends.'}</div></div>
      </> : <div className="panel-body muted">No active sessions on this node.</div>}
    </section>
    {action && <Confirm title={accept ? 'Accept this rental?' : 'Decline this request?'}
      confirmLabel={accept ? 'Accept rental' : 'Decline request'} busy={busy} disabled={accept && unavailable}
      onConfirm={respond} onCancel={() => !busy && setAction(null)}>
      <p>{action.rental.renter_name} requested {action.rental.hours} h at {bdt(action.rental.locked_rate)}/hr.
        {' '}{bdt(action.rental.max_cost)} is held in escrow.</p>
      <p>{accept ? 'The rental starts immediately.' : bdt(action.rental.max_cost) + ' will return to the researcher’s wallet.'}</p>
    </Confirm>}
  </div>
}

export default function HostRentals() {
  const [params, setParams] = useSearchParams()
  const { data, error, reload } = useSnapshot(['/nodes/mine?include_keys=false', '/rentals/host/requests', '/rentals/host/active'], 10000)
  const [notice, setNotice] = useState('')
  const [nodes, requests, active] = data || [[], [], []]
  const node = nodes.find(n => String(n.id) === params.get('node')) || nodes[0]
  const update = message => { setNotice(message); reload() }
  return <div className="finance">
    <div className="page-head">
      <div><h1>Pricing &amp; rentals</h1><p>{node && node.gpu_model + ' · '}Set your hourly rate and manage requests</p></div>
      {node && <div className="actions node-choice">
        <NodeStatus node={node} />
        {nodes.length > 1 && <select className="select" aria-label="Select node" value={node.id}
          onChange={e => { setParams({ node: e.target.value }); setNotice('') }}>
          {nodes.map(n => {
            const count = requests.filter(r => r.node_id === n.id).length
            const running = active.some(r => r.node_id === n.id)
            return <option key={n.id} value={n.id}>{n.gpu_model} · #{n.id}{!!count && ' · ' + count + ' pending'}{running && ' · active'}</option>
          })}
        </select>}
      </div>}
    </div>
    <Alert kind="ok" onClose={() => setNotice('')}>{notice}</Alert>
    {error && <Alert>{error} <button className="btn-link" onClick={reload}>Retry</button></Alert>}
    {!data && !error && <Loading />}
    {data && !node && <div className="panel"><Empty title="No nodes yet">
      <Link className="btn-link" to="/host/nodes/new">Register a node</Link> to set prices and receive requests.
    </Empty></div>}
    {node && <div className="finance-grid price-layout">
      <PriceEditor key={[node.id, node.hourly_rate, node.auto_accept].join('-')} node={node} onUpdate={update} />
      <Sessions key={node.id} node={node} requests={requests.filter(r => r.node_id === node.id)}
        active={active.filter(r => r.node_id === node.id)} onUpdate={update} />
    </div>}
  </div>
}
