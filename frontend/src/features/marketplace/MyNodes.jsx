import { useState } from 'react'
import { Link, useLocation } from 'react-router-dom'
import { api } from '../../core/api'
import { bdt } from '../../core/format'
import { Alert, Confirm, CopyButton, Empty, Loading, NodeStatus } from '../../core/ui'
import { useFetch } from '../../core/useFetch'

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
  const { data: nodes, error, loading, reload } = useFetch('/nodes/mine')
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
      <div className="page-head">
        <div><h1>My Nodes</h1><p>Machines you have listed on the marketplace</p></div>
        <div className="actions"><Link className="btn btn-primary" to="/host/nodes/new">+ Register node</Link></div>
      </div>
      <Alert kind="ok" onClose={() => setMsg(null)}>{msg}</Alert>
      <Alert onClose={() => setErr(null)}>{err || error}</Alert>

      <div className="grid cols-4" style={{ marginBottom: 18 }}>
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
        {loading && !nodes && <Loading />}
        {nodes && list.length === 0 && (
          <Empty title="No nodes yet">Register your machine so researchers can rent it.</Empty>
        )}
        {list.length > 0 && (
          <div className="table-wrap">
            <table className="table">
              <thead><tr><th>Node</th><th>CPU / GPU</th><th>Rate</th><th>Status</th><th>Worker agent key</th><th /></tr></thead>
              <tbody>
                {list.map((n) => (
                  <tr key={n.id}>
                    <td className="t-main"><Link to={`/marketplace/${n.id}`}>{n.gpu_model}</Link></td>
                    <td className="muted">{n.cpu_model} · {n.vram_gb}GB</td>
                    <td><Link className="btn-link num" to={'/host/rentals?node=' + n.id}>{bdt(n.hourly_rate)}/hr</Link>
                      <div className="help">{n.auto_accept ? 'Auto-accept' : 'Manual approval'}</div>
                    </td>
                    <td>
                      <NodeStatus node={n} />
                      {!n.accept_new_rentals && <div className="help" style={{ margin: '4px 0 0' }}>Not taking rentals</div>}
                    </td>
                    <td><AgentKey value={n.agent_api_key} /></td>
                    <td style={{ textAlign: 'right', whiteSpace: 'nowrap' }}>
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
