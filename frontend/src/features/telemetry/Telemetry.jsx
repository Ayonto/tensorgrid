import { useEffect, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { toDate } from '../../core/format'
import { Alert, CopyButton, Empty, Loading, StatusBadge, VerificationBadge } from '../../core/ui'
import { useFetch } from '../../core/useFetch'
import LineChart from './LineChart'

const RANGES = [[15, '15 min'], [60, '1 h'], [360, '6 h'], [1440, '24 h']]

function ago(s, now) {
  const d = toDate(s)
  if (!d) return 'never'
  const sec = Math.max(0, Math.round((now - d.getTime()) / 1000))
  if (sec < 60) return `${sec}s ago`
  if (sec < 3600) return `${Math.floor(sec / 60)} min ago`
  if (sec < 86400) return `${Math.floor(sec / 3600)} h ago`
  return d.toLocaleDateString()
}

const level = (pct, warn = 85, err = 101) => (pct >= err ? 'err' : pct >= warn ? 'warn' : 'ok')

function Gauge({ label, value, pct, cls }) {
  return (
    <div className="gauge">
      <div className="between muted">{label} <b>{value}</b></div>
      <div className={`meter ${cls}`}><span style={{ width: `${Math.min(100, Math.max(0, pct))}%` }} /></div>
    </div>
  )
}

function AgentKey({ value }) {
  const [shown, setShown] = useState(false)
  if (!value) return <span className="faint">—</span>
  return (
    <span className="key-box">
      <code>{shown ? value : `${value.slice(0, 8)}••••${value.slice(-4)}`}</code>
      <button className="btn btn-ghost btn-sm" onClick={() => setShown((s) => !s)}>{shown ? 'Hide' : 'Show'}</button>
      <CopyButton text={value} />
    </span>
  )
}

function NodeTile({ node, on, onPick, now }) {
  const t = node.latest
  return (
    <button type="button" className={`node-tile${on ? ' on' : ''}`} onClick={onPick}>
      <div className="between"><b>{node.gpu_model}</b><StatusBadge status={node.status === 'online' ? 'reporting' : node.status} /></div>
      <div className="node-tile-stats">
        <span><small>GPU</small>{t ? `${Math.round(t.gpu_util_pct)}%` : '—'}</span>
        <span><small>Temp</small>{t ? `${Math.round(t.gpu_temp_c)}°C` : '—'}</span>
        <span><small>Report</small>{ago(node.last_report_at, now)}</span>
      </div>
    </button>
  )
}

function Current({ node, now }) {
  const t = node.latest
  const limit = node.temperature_limit_c
  return (
    <div className="panel">
      <div className="panel-head">
        <h3>Current values</h3>
        <div className="actions row gap-sm" style={{ alignItems: 'center' }}>
          {t?.simulated && <span className="badge info">Simulated</span>}
          <StatusBadge status={node.status === 'online' ? 'reporting' : node.status} />
        </div>
      </div>
      <div className="panel-body stack">
        {!t ? (
          <p className="muted" style={{ margin: 0 }}>No report received from this node's worker agent yet.</p>
        ) : (
          <>
            <div className={node.status === 'offline' ? 'stale stack' : 'stack'}>
              <Gauge label="GPU utilisation" value={`${t.gpu_util_pct.toFixed(0)}%`} pct={t.gpu_util_pct} cls={level(t.gpu_util_pct, 90)} />
              <Gauge label="VRAM" value={`${t.vram_used_gb.toFixed(1)} / ${t.vram_total_gb.toFixed(0)} GB`}
                pct={(100 * t.vram_used_gb) / t.vram_total_gb} cls={level((100 * t.vram_used_gb) / t.vram_total_gb, 90)} />
              <Gauge label={limit ? `GPU temperature (limit ${limit}°C)` : 'GPU temperature'} value={`${t.gpu_temp_c.toFixed(0)}°C`}
                pct={limit ? (100 * t.gpu_temp_c) / limit : t.gpu_temp_c}
                cls={limit ? level(t.gpu_temp_c, limit - 8, limit) : level(t.gpu_temp_c, 80, 90)} />
              <Gauge label="CPU" value={`${t.cpu_util_pct.toFixed(0)}%`} pct={t.cpu_util_pct} cls={level(t.cpu_util_pct, 90)} />
              <Gauge label="System RAM" value={`${t.ram_used_gb.toFixed(1)} / ${t.ram_total_gb.toFixed(0)} GB`}
                pct={(100 * t.ram_used_gb) / t.ram_total_gb} cls={level((100 * t.ram_used_gb) / t.ram_total_gb, 90)} />
            </div>
            <div className="divider" style={{ margin: 0 }} />
            <div className="stack" style={{ gap: 6, fontSize: 13 }}>
              <div className="between"><span className="muted">Last report</span><b>{ago(node.last_report_at, now)}</b></div>
              <div className="between"><span className="muted">GPU detected</span><b>{t.gpu_name || '—'}</b></div>
              <div className="between"><span className="muted">CUDA / driver</span>
                <b className="num">{node.cuda_version || '—'} / {node.driver_version || '—'}</b></div>
            </div>
            {t.simulated && (
              <div className="empty-note">No supported GPU was found on this machine, so the GPU values are simulated.</div>
            )}
          </>
        )}
      </div>
    </div>
  )
}

export default function Telemetry() {
  const [params, setParams] = useSearchParams()
  const [minutes, setMinutes] = useState(15)
  const [now, setNow] = useState(Date.now())
  const list = useFetch('/telemetry/nodes')
  const nodes = list.data?.nodes || []
  const selected = nodes.find((n) => n.id === Number(params.get('node'))) || nodes[0]
  const detail = useFetch(selected ? `/telemetry/nodes/${selected.id}?minutes=${minutes}` : null)
  const every = list.data?.report_every_seconds || 10
  const offlineAfter = list.data?.offline_after_seconds || 30

  const { reload: reloadList } = list
  const { reload: reloadDetail } = detail
  useEffect(() => {
    const t = setInterval(() => { reloadList(); reloadDetail() }, every * 1000)
    return () => clearInterval(t)
  }, [every, reloadList, reloadDetail])
  useEffect(() => {
    const t = setInterval(() => setNow(Date.now()), 1000)
    return () => clearInterval(t)
  }, [])

  const fresh = selected && detail.data?.node?.id === selected.id     // detail belongs to the node on screen
  const node = fresh ? detail.data.node : selected
  const history = (fresh ? detail.data.history : []).map((p) => ({ ...p, t: toDate(p.at) }))
  const series = (key) => history.map((p) => ({ t: p.t, v: p[key] }))
  const ramPct = history.map((p) => ({ t: p.t, v: (100 * p.ram_used_gb) / p.ram_total_gb }))
  const to = new Date(now)
  const from = new Date(now - minutes * 60000)
  const chart = { from, to, gapMs: offlineAfter * 1000 }
  const command = node?.agent_api_key ? `python agent.py --prompt-key --api ${window.location.origin}/api` : ''

  return (
    <>
      <div className="page-head">
        <div><h1>Telemetry</h1>
          <p>Live hardware reports from the worker agent on each of your nodes · every {every}s</p></div>
      </div>
      <Alert>{list.error || detail.error}</Alert>
      {list.loading && !list.data && <Loading />}
      {list.data && nodes.length === 0 && (
        <div className="card"><Empty title="No nodes yet">Register a node under My Nodes, then start its worker agent.</Empty></div>
      )}

      {nodes.length > 0 && (
        <>
          <div className="grid cols-4" style={{ marginBottom: 18 }}>
            {nodes.map((n) => (
              <NodeTile key={n.id} node={n} now={now} on={n.id === selected?.id}
                onPick={() => setParams({ node: String(n.id) }, { replace: true })} />
            ))}
          </div>

          <div className="grid cols-3">
            <div className="panel span-2" style={{ alignSelf: 'start' }}>
              <div className="panel-head">
                <h3>{node.gpu_model} <span className="faint">#{node.id}</span> · recent history</h3>
                <div className="actions filterbar">
                  {RANGES.map(([m, label]) => (
                    <button key={m} type="button" className={`chip sm${minutes === m ? ' on' : ''}`} onClick={() => setMinutes(m)}>{label}</button>
                  ))}
                </div>
              </div>
              <div className="panel-body grid cols-2">
                <LineChart title="GPU utilisation" unit="%" yMax={100} points={series('gpu_util_pct')} {...chart} />
                <LineChart title="GPU temperature" unit="°C" yMax={90} limit={node.temperature_limit_c} points={series('gpu_temp_c')} {...chart} />
                <LineChart title="CPU" unit="%" yMax={100} points={series('cpu_util_pct')} {...chart} />
                <LineChart title="System RAM" unit="%" yMax={100} points={ramPct} {...chart} />
              </div>
            </div>

            <div className="stack">
              <Current node={node} now={now} />
              <div className="card stack">
                <div className="section-title" style={{ margin: 0 }}>Worker agent</div>
                <div className="between wrap">
                  <Link className="btn-link" to={`/host/nodes/${node.id}/verification`}>Hardware verification</Link>
                  <VerificationBadge status={node.verification_status} />
                </div>
                <div className="between wrap"><span className="muted" style={{ fontSize: 13 }}>Node key</span><AgentKey value={node.agent_api_key} /></div>
                <div>
                  <div className="help" style={{ margin: '0 0 6px' }}>Run in the extracted agent folder and paste your node key at the prompt.</div>
                  <div className="command"><code>{command}</code><CopyButton text={command} /></div>
                </div>
              </div>
              <div className="card stack" style={{ gap: 10, fontSize: 13 }}>
                <div className="section-title" style={{ margin: 0 }}>Node states</div>
                <div className="row gap-sm"><StatusBadge status="reporting" /><span className="muted">Reporting. Rentals also require verified hardware and an open listing.</span></div>
                <div className="row gap-sm"><StatusBadge status="busy" /><span className="muted">Reporting, with an active rental.</span></div>
                <div className="row gap-sm"><StatusBadge status="throttled" />
                  <span className="muted">GPU at or above {node.temperature_limit_c ? `${node.temperature_limit_c}°C` : 'your temperature limit'}; takes no new jobs.</span></div>
                <div className="row gap-sm"><StatusBadge status="offline" /><span className="muted">No report for {offlineAfter}s.</span></div>
              </div>
            </div>
          </div>
        </>
      )}
    </>
  )
}
