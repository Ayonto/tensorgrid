import { useState } from 'react'
import { Link, useLocation } from 'react-router-dom'
import { api } from '../../core/api'
import { bdt } from '../../core/format'
import { Alert, Confirm, CopyButton, Empty, Loading, NodeStatus, VerificationBadge } from '../../core/ui'
import { DownloadAgent } from './WorkerSetup'
import { useSnapshot } from '../wallet/useSnapshot'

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

export default function MyNodes() {
  const { data, error, reload } = useSnapshot(['/nodes/mine'])
  const nodes = data?.[0]
  const [removing, setRemoving] = useState(null)
  const [busy, setBusy] = useState(false)
  const [msg, setMsg] = useState(useLocation().state?.message || null)
  const [err, setErr] = useState(null)

  const remove = async () => {
    setBusy(true)
    setErr(null)
    try {
      await api(`/nodes/${removing.id}`, { method: 'DELETE' })
      setMsg(`${removing.gpu_model} was removed from the marketplace.`)
      reload()
    } catch (e) {
      setErr(e.message)
    } finally {
      setBusy(false)
      setRemoving(null)
    }
  }

  const list = nodes || []
  const sessions = list.reduce((a, n) => a + n.sessions_count, 0)
  const interrupted = list.reduce((a, n) => a + n.interrupted_count, 0)

  return (
    <>
      <div className="page-head node-list-head">
        <div><h1>My Nodes</h1><p>Open a verification status to connect the worker or compare specifications.</p></div>
        <div className="actions"><DownloadAgent /><Link className="btn btn-primary" to="/host/nodes/new">+ Register node</Link></div>
      </div>
      <Alert kind="ok" onClose={() => setMsg(null)}>{msg}</Alert>
      <Alert onClose={() => setErr(null)}>{err || error}</Alert>

      <div className="grid cols-4 summary-grid" style={{ marginBottom: 18 }}>
        <div className="kpi"><div className="label">Listed nodes</div><div className="val">{list.length}</div></div>
        <div className="kpi"><div className="label">Available now</div>
          <div className="val">{list.filter(n => n.rental_available).length}</div></div>
        <div className="kpi"><div className="label">Busy (rented)</div>
          <div className="val">{list.filter((n) => n.status === 'busy').length}</div></div>
        <div className="kpi"><div className="label">Reliability</div>
          <div className="val">{sessions ? `${Math.round((100 * (sessions - interrupted)) / sessions)}%` : '—'}</div>
          <div className="delta">{sessions} sessions</div></div>
      </div>

      <div className="panel">
        {!error && !nodes && <Loading />}
        {nodes && list.length === 0 && (
          <Empty title="No nodes yet">Register your machine so researchers can rent it.</Empty>
        )}
        {list.length > 0 && (
          <div className="table-wrap">
            <table className="table stack-table node-table">
              <thead><tr><th>Node</th><th>Verification</th><th>Rate</th><th>Status</th><th>Worker agent key</th><th /></tr></thead>
              <tbody>
                {list.map((n) => (
                  <tr key={n.id}>
                    <td className="row-title"><Link className="t-main" to={`/marketplace/${n.id}`}>{n.gpu_model} · #{n.id}</Link>
                      <div className="help">{n.cpu_model} · {n.vram_gb} GiB</div></td>
                    <td data-label="Verification"><Link className="hw-status-link" to={`/host/nodes/${n.id}/verification`}>
                      <VerificationBadge status={n.verification_status} />
                    </Link></td>
                    <td data-label="Rate"><div><Link className="btn-link num" to={'/host/rentals?node=' + n.id}>{bdt(n.hourly_rate)}/hr</Link>
                      <div className="help">{n.auto_accept ? 'Auto-accept' : 'Manual approval'}</div>
                    </div></td>
                    <td data-label="Status"><div>
                      <NodeStatus node={n} />
                      {!n.accept_new_rentals && <div className="help" style={{ margin: '4px 0 0' }}>Not taking rentals</div>}
                    </div></td>
                    <td className="key-cell" data-label="Worker agent key"><AgentKey value={n.agent_api_key} /></td>
                    <td className="row-actions">
                      <Link className="btn btn-ghost btn-sm" to={`/host/nodes/${n.id}/edit`}>Edit</Link>
                      <button className="btn btn-ghost btn-sm" onClick={() => setRemoving(n)}>Remove</button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
      <p className="help">Nodes show <b>Offline</b> until the worker agent sends its first status report with the key above.</p>

      {removing && (
        <Confirm title={`Remove ${removing.gpu_model}?`} confirmLabel="Remove node" danger busy={busy}
          onConfirm={remove} onCancel={() => setRemoving(null)}>
          <p>It disappears from the marketplace and its worker-agent key stops working. Nodes with requested or
            active rentals can't be removed until those finish.</p>
        </Confirm>
      )}
    </>
  )
}
