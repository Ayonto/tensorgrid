import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { useAuth } from '../../core/auth'
import { bdt, initials } from '../../core/format'
import { Alert, Empty, Loading, NodeStatus, Switch, VerificationBadge } from '../../core/ui'
import { useSnapshot } from '../wallet/useSnapshot'
import EstimateResources from './EstimateResources'

const VRAM_STEPS = [8, 16, 24, 48]
const SORTS = [
  ['price_asc', 'Price: low to high'],
  ['price_desc', 'Price: high to low'],
  ['vram_desc', 'VRAM: high to low'],
  ['vram_asc', 'VRAM: low to high'],
]
const DEFAULTS = { q: '', minVram: null, maxPrice: '', onlineOnly: false, sort: 'price_asc' }

export function Reputation({ node }) {
  if (node.host_reliability == null) return <span className="faint">New host</span>
  return <span title={`${node.host_sessions} sessions across this host's nodes`}>★ {node.host_reliability}% reliable</span>
}

function GpuCard({ node, mine }) {
  const available = node.rental_available && !mine
  return (
    <div className={`gpu-card${node.status === 'offline' ? ' is-off' : ''}`}>
      <div className="gpu-top">
        <span className="gpu-name">{node.gpu_model}</span>
        <NodeStatus node={node} />
      </div>
      <div className="gpu-stats">
        <div className="s"><span className="sv hi">{node.vram_gb}<small>GB</small></span><span className="sl">VRAM</span></div>
        <div className="s"><span className="sv">{node.system_ram_gb}<small>GB</small></span><span className="sl">RAM</span></div>
        <div className="s"><span className="sv">{node.cpu_cores}</span><span className="sl">Cores</span></div>
      </div>
      <div className="gpu-meta">
        {node.cpu_model}
        <VerificationBadge status={node.verification_status} />
        {mine && <span className="badge accent">Your node</span>}
        {node.status === 'online' && !node.accept_new_rentals && <span className="badge">Not taking rentals</span>}
        {available && <span className="badge accent">{node.auto_accept ? 'Instant rental' : 'Host approval'}</span>}
        {node.verification_status === 'verified' && node.status === 'online' && node.accept_new_rentals && !node.rental_available &&
          <span className="badge busy">Awaiting live GPU report</span>}
      </div>
      <div className="gpu-foot">
        <span className="gpu-host">
          <span className="avatar avatar-sm">{initials(node.host_name)}</span>
          <span>{node.host_name}<br /><small><Reputation node={node} /></small></span>
        </span>
        <span className="gpu-price">{bdt(node.hourly_rate)}<span className="u"> /hr</span></span>
      </div>
      <Link to={`/marketplace/${node.id}`} className={`btn btn-block ${available ? 'btn-primary' : 'btn-outline'}`}>
        View details
      </Link>
    </div>
  )
}

export default function Marketplace() {
  const { user } = useAuth()
  const [f, setF] = useState(DEFAULTS)
  const [q, setQ] = useState('')             // debounced copy of f.q
  const [estimating, setEstimating] = useState(false)
  useEffect(() => {
    const t = setTimeout(() => setQ(f.q.trim()), 300)
    return () => clearTimeout(t)
  }, [f.q])

  const params = new URLSearchParams({ sort: f.sort })
  if (q) params.set('q', q)
  if (f.minVram) params.set('min_vram', f.minVram)
  if (Number(f.maxPrice) > 0) params.set('max_price', f.maxPrice)
  if (f.onlineOnly) params.set('online_only', 'true')
  const { data, error } = useSnapshot([`/nodes?${params}`])
  const listings = data?.[0]
  const set = (k) => (v) => setF((s) => ({ ...s, [k]: v }))
  const ready = listings?.filter(n => n.rental_available && n.host_id !== user.id)
  const nodes = f.onlineOnly ? ready : listings
  const available = ready?.length ?? 0

  return (
    <>
      <div className="page-head">
        <div>
          <h1>Marketplace</h1>
          <p>{nodes ? `${available} of ${nodes.length} nodes available now` : 'Finding nodes…'} · prices in BDT per hour</p>
        </div>
        <div className="actions">
          <select className="select" style={{ width: 'auto' }} value={f.sort} onChange={(e) => set('sort')(e.target.value)}
            aria-label="Sort nodes">
            {SORTS.map(([v, l]) => <option key={v} value={v}>{l}</option>)}
          </select>
        </div>
      </div>
      <div className="sidebar-layout">
        <aside className="card stack" style={{ alignSelf: 'start' }}>
          <div>
            <div className="section-title">Search</div>
            <label className="search">
              <input type="search" aria-label="Search GPU models" placeholder="GPU model…" value={f.q} onChange={(e) => set('q')(e.target.value)} />
            </label>
          </div>
          <div>
            <div className="section-title">Min VRAM</div>
            <div className="filterbar">
              {VRAM_STEPS.map((v) => (
                <button key={v} type="button" className={`chip sm${f.minVram === v ? ' on' : ''}`}
                  onClick={() => set('minVram')(f.minVram === v ? null : v)}>{v} GB</button>
              ))}
              {f.minVram && !VRAM_STEPS.includes(f.minVram) && (
                <button type="button" className="chip sm on" title="From your resource estimate"
                  onClick={() => set('minVram')(null)}>{f.minVram} GB</button>
              )}
            </div>
          </div>
          <div>
            <div className="section-title">Max price / hr</div>
            <div className="input-group"><span className="prefix">৳</span>
              <input type="number" min="1" placeholder="Any" value={f.maxPrice}
                onChange={(e) => set('maxPrice')(e.target.value)} aria-label="Maximum price per hour" />
            </div>
          </div>
          <div>
            <div className="section-title">Availability</div>
            <div className="between" style={{ fontSize: 13 }}>
              <span>Available now only</span>
              <Switch on={f.onlineOnly} onChange={set('onlineOnly')} label="Available now only" />
            </div>
          </div>
          <div className="divider" style={{ margin: 0 }} />
          <div>
            <div className="section-title">Plan your run</div>
            <button className="btn btn-outline btn-sm btn-block" onClick={() => setEstimating(true)}>Estimate resources</button>
            <p className="help">Advisory VRAM / RAM estimate to help you set the Min VRAM filter.</p>
          </div>
          <div className="divider" style={{ margin: 0 }} />
          <button className="btn btn-ghost btn-sm" onClick={() => setF(DEFAULTS)}>Reset filters</button>
        </aside>

        <div>
          <Alert>{error}</Alert>
          {!error && !nodes && <Loading label="Loading nodes…" />}
          {nodes && nodes.length === 0 && (
            <div className="card"><Empty title="No nodes match these filters">Try a lower VRAM or a higher price limit.</Empty></div>
          )}
          {nodes && nodes.length > 0 && (
            <div className="grid cols-3">
              {nodes.map((n) => <GpuCard key={n.id} node={n} mine={n.host_id === user.id} />)}
            </div>
          )}
        </div>
      </div>
      {estimating && (
        <EstimateResources onClose={() => setEstimating(false)}
          onApply={(gb) => { set('minVram')(gb); setEstimating(false) }} />
      )}
    </>
  )
}
