import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { api } from '../../core/api'
import { useAuth } from '../../core/auth'
import { bdt } from '../../core/format'
import { Alert, Loading } from '../../core/ui'
import { Hours, validHours } from '../wallet/Escrow'
import { useSnapshot } from '../wallet/useSnapshot'

export default function Booking() {
  const { nodeId } = useParams()
  const { user } = useAuth()
  const navigate = useNavigate()
  const { data, error, reload } = useSnapshot(['/nodes/' + nodeId, '/wallet'], 15000)
  const [offer, setOffer] = useState(null)
  const [node, wallet] = data || []
  useEffect(() => {
    if (node && node.id !== offer?.id) setOffer(node)
  }, [node, offer])
  const [hours, setHours] = useState('3')
  const [start, setStart] = useState('now')
  const [job, setJob] = useState('later')
  const [busy, setBusy] = useState(false)
  const [problem, setProblem] = useState('')
  const retry = error && <Alert>{error} <button className="btn-link" onClick={reload}>Retry</button></Alert>
  if (!data) return retry || <Loading />
  const changed = offer?.id === node.id &&
    (offer.hourly_rate !== node.hourly_rate || offer.auto_accept !== node.auto_accept)
  const available = node.rental_available && node.host_id !== user.id
  const immediate = node.auto_accept && start === 'now'
  const valid = validHours(hours)
  const cost = Math.round(node.hourly_rate * 100) * Number(hours)
  const missing = cost - Math.round(wallet.balance * 100)
  const total = valid ? bdt(cost / 100) : '—'

  const book = async () => {
    if (busy || changed || !available || !valid || missing > 0 || error) return
    setProblem('')
    setBusy(true)
    try {
      const rental = await api('/rentals', { method: 'POST', body: {
        node_id: node.id, hours: Number(hours), start_mode: immediate ? 'now' : 'scheduled',
        expected_rate: node.hourly_rate, expected_auto_accept: node.auto_accept, request_id: crypto.randomUUID(),
      } })
      window.dispatchEvent(new Event('tg:escrow'))
      if (rental.status === 'active' && job === 'new') {
        navigate('/jobs/new?rental_id=' + rental.id)
        return
      }
      const result = rental.status === 'active' ? 'rental started.' : 'request sent for host approval.'
      navigate('/rentals', { state: { booking: {
        id: rental.id, status: rental.status, hours: rental.hours,
        message: node.gpu_model + ' ' + result + ' ' + total + ' reserved in escrow.',
      } } })
    } catch (e) {
      setProblem(e.message)
      reload()
    } finally { setBusy(false) }
  }

  return <div className="finance">
    <div className="breadcrumb"><Link to="/marketplace"><b>Marketplace</b></Link> / <Link to={'/marketplace/' + nodeId}>
      <b>{node.gpu_model}</b></Link> / Rent</div>
    <div className="page-head">
      <div><h1>Rent {node.gpu_model}</h1>
        <p>Hosted by {node.host_name} · {node.vram_gb} GB VRAM · {node.system_ram_gb} GB RAM · {node.cpu_cores} cores</p>
      </div>
    </div>
    {retry}
    {changed ? <Alert kind="warn">The host updated this offer. The previous terms were {bdt(offer.hourly_rate)}/hr
      with {offer.auto_accept ? 'automatic' : 'manual'} approval. Review the updated summary before booking.</Alert>
      : <Alert onClose={() => setProblem('')}>{problem}</Alert>}
    <div className="finance-grid">
      <div className="stack">
        <section className="card">
          <div className="between wrap">
            <div><h2 className="section-title">Host's fixed rate</h2>
              <div className="price booking-price">{bdt(node.hourly_rate)}<span className="u">/hr</span></div>
            </div>
            <span className={'badge ' + (available ? 'ok' : 'off')}><span className="dot" />{available ? 'Available now' : 'Unavailable'}</span>
          </div>
          <div className="divider" />
          <Hours {...{ hours, setHours, busy }} presets />
        </section>
        <section className="card">
          <h2 className="section-title">Rental setup</h2>
          <div className="grid cols-2">
            <div className="field"><label htmlFor="start">Start</label>
              <select className="select" id="start" value={immediate ? 'now' : 'scheduled'}
                onChange={e => setStart(e.target.value)} disabled={!node.auto_accept || busy}>
                {node.auto_accept && <option value="now">Now</option>}
                <option value="scheduled">After host approval</option>
              </select>
            </div>
            <div className="field"><label htmlFor="job">Training job</label>
              <select className="select" id="job" disabled={busy || !immediate} value={immediate ? job : 'later'}
                onChange={e => setJob(e.target.value)}>
                <option value="later">{immediate ? 'Choose later in My rentals' : 'Choose once the rental is active'}</option>
                <option value="new">Create a new job after booking</option>
              </select>
            </div>
          </div>
        </section>
        <div className="empty-note booking-note">
          <span className="badge accent">Price lock</span>
          <span>Your rate stays at <b>{bdt(node.hourly_rate)}/hr</b> for this rental and any extensions, even if the host changes the price.</span>
        </div>
      </div>
      <aside className="card stack finance-summary">
        <h2 className="section-title">Rental summary</h2>
        <div className="between"><span className="muted">Rate (locked)</span><b className="num">{bdt(node.hourly_rate)}/hr</b></div>
        <div className="between"><span className="muted">Hours</span><b className="num">{valid ? hours + ' h' : '—'}</b></div>
        <div className="between"><span className="muted">Max cost</span><b className="num">{total}</b></div>
        <div className="divider" />
        <div className="between total" aria-live="polite"><span>Escrow to reserve</span><b className="num">{total}</b></div>
        <div className="between"><span className="muted">Wallet</span><b className="num">{bdt(wallet.balance)}</b></div>
        <p className="help">Billing starts when the rental activates. You pay per minute, including setup time. Unused escrow returns to your wallet.</p>
        {!available ? <Alert kind="warn">{node.host_id === user.id ? 'You cannot rent your own node.' :
          node.verification_status !== 'verified' ? 'This node needs hardware verification before booking.' :
          node.status === 'online' && node.accept_new_rentals ? 'Waiting for a recent live GPU report.' : 'This node is unavailable.'}{' '}
          <Link to="/marketplace" className="btn-link">Browse GPUs</Link></Alert>
          : valid && missing > 0 ? <Alert kind="warn">You need {bdt(missing / 100)} more. <Link to="/wallet/add-funds" className="btn-link">Add funds</Link></Alert>
          : null}
        {changed ? <button className="btn btn-outline btn-block" disabled={!available || busy || !!error}
          onClick={() => { setOffer(node); setProblem('') }}>Use updated terms</button>
          : <button className="btn btn-primary btn-block" disabled={!available || !valid || missing > 0 || busy || !!error}
            onClick={book}>{busy ? 'Reserving…' : immediate ? 'Rent now' : 'Request rental'}</button>}
        <p className="help center-note">{immediate ? 'The host accepts this rental automatically.' :
          'The host must approve your request. Declined requests are refunded in full.'}</p>
      </aside>
    </div>
  </div>
}
