import { useState } from 'react'
import { useAuth } from '../../core/auth'
import { dateTime, toDate } from '../../core/format'
import { Alert, Empty, Loading } from '../../core/ui'
import { useFetch } from '../../core/useFetch'

const RULES = [
  ['One folder per job', 'Each job gets its own empty folder on the host, created before any of its files are placed there.'],
  ['Every path is checked', 'Paths that use "..", absolute paths and links leading outside the folder are rejected.'],
  ['No other programs', 'A job cannot start shells or other programs, and cannot write outside its folder.'],
  ['Wiped afterwards', 'The folder and everything in it is deleted when the job ends, is stopped or is interrupted.'],
]

export default function WorkspaceSecurity() {
  const { user } = useAuth()
  const [nodeId, setNodeId] = useState('')
  const { data, error, loading } = useFetch(`/workspace/violations${nodeId ? `?node_id=${nodeId}` : ''}`)
  const { data: myNodes } = useFetch(user.is_host ? '/nodes/mine' : null)
  const items = data?.items || []
  const dayAgo = Date.now() - 86400000
  const recent = items.filter((v) => toDate(v.created_at)?.getTime() > dayAgo).length
  const stopped = new Set(items.filter((v) => v.job_stopped).map((v) => v.job_id)).size

  return (
    <>
      <div className="page-head">
        <div><h1>Workspace security</h1>
          <p>Every job runs locked inside its own folder. These are the file accesses the sandbox blocked.</p></div>
        {myNodes?.length > 0 && (
          <div className="actions">
            <select className="select" style={{ width: 'auto' }} value={nodeId} onChange={(e) => setNodeId(e.target.value)}
              aria-label="Filter by node">
              <option value="">All my nodes</option>
              {myNodes.map((n) => <option key={n.id} value={n.id}>{n.gpu_model} (#{n.id})</option>)}
            </select>
          </div>
        )}
      </div>

      <div className="grid cols-4 summary-grid" style={{ marginBottom: 18 }}>
        <div className="kpi"><div className="label">Blocked attempts</div><div className="val">{items.length}</div></div>
        <div className="kpi"><div className="label">Last 24 hours</div><div className="val">{recent}</div></div>
        <div className="kpi"><div className="label">Jobs stopped</div><div className="val">{stopped}</div>
          <div className="delta">after {data?.max_violations ?? 3} blocked attempts</div></div>
        <div className="kpi"><div className="label">Nodes affected</div>
          <div className="val">{new Set(items.map((v) => v.node_id)).size}</div></div>
      </div>

      <div className="grid cols-3">
        <div className="panel span-2">
          <div className="panel-head"><h3>Blocked accesses</h3></div>
          <Alert>{error}</Alert>
          {loading && !data && <Loading />}
          {data && items.length === 0 && (
            <Empty title="No blocked attempts">
              Nothing has tried to leave its workspace. Hosts can try it with the demo agent:
              <div className="mono" style={{ fontSize: 12, marginTop: 8 }}>python agent/demo_sandbox.py --key &lt;your node key&gt;</div>
            </Empty>
          )}
          {items.length > 0 && (
            <div className="table-wrap">
              <table className="table stack-table">
                <thead><tr><th>When</th><th>Node / job</th><th>Tried to</th><th>Why it was blocked</th></tr></thead>
                <tbody>
                  {items.map((v) => (
                    <tr key={v.id}>
                      <td className="muted" data-label="When">{dateTime(v.created_at)}</td>
                      <td className="row-title">
                        <b>{v.node_gpu_model}</b> <span className="faint">#{v.node_id}</span>
                        <div className="help" style={{ margin: 0 }}>
                          {v.job_id ? `Job #${v.job_id}${v.job_name ? ` · ${v.job_name}` : ''}` : 'No job attached'}
                          {!v.as_host && ' · your job'}
                        </div>
                      </td>
                      <td data-label="Tried to"><div><span className="badge">{v.operation}</span><div className="path" style={{ marginTop: 4 }}>{v.attempted_path}</div></div></td>
                      <td data-label="Why it was blocked"><div>
                        <span className="badge err">{v.reason}</span>
                        {v.job_stopped && <div><span className="badge busy" style={{ marginTop: 6 }}>job stopped</span></div>}
                      </div></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>

        <div className="card stack" style={{ alignSelf: 'start' }}>
          <div className="section-title">How isolation works</div>
          <ul className="list-reset stack" style={{ gap: 12, fontSize: 13 }}>
            {RULES.map(([t, d], i) => (
              <li key={t} className="row gap-sm"><span className="badge accent">{i + 1}</span>
                <span><b>{t}.</b> <span className="muted">{d}</span></span></li>
            ))}
          </ul>
          <div className="empty-note">
            {data?.max_violations ?? 3} blocked attempts by the same job stop it. Researchers' files never remain on the host.
          </div>
        </div>
      </div>
    </>
  )
}
