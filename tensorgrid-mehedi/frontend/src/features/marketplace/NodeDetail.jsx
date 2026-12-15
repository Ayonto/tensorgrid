import { Link, useParams } from 'react-router-dom'
import { useAuth } from '../../core/auth'
import { bdt, monthYear } from '../../core/format'
import { Alert, Loading, StatusBadge } from '../../core/ui'
import { useFetch } from '../../core/useFetch'
import { Reputation } from './Marketplace'

const Spec = ({ k, v }) => <div className="spec"><span className="k">{k}</span><span className="v">{v ?? '—'}</span></div>

export default function NodeDetail() {
  const { nodeId } = useParams()
  const { user } = useAuth()
  const { data: node, error, loading } = useFetch(`/nodes/${nodeId}`)
  if (loading) return <Loading />
  if (error) return <><div className="breadcrumb"><Link to="/marketplace"><b>Marketplace</b></Link></div><Alert>{error}</Alert></>

  const mine = node.host_id === user.id
  const available = node.status === 'online' && node.accept_new_rentals
  const sessions = node.sessions_count
  const uptime = sessions ? Math.round((100 * (sessions - node.interrupted_count)) / sessions) : null

  return (
    <>
      <div className="breadcrumb"><Link to="/marketplace"><b>Marketplace</b></Link> / {node.gpu_model}</div>
      <div className="page-head">
        <div>
          <h1>{node.gpu_model} · {node.vram_gb} GB</h1>
          <p className="row gap-sm wrap" style={{ alignItems: 'center' }}>
            <span>Hosted by {node.host_name}</span>·<StatusBadge status={node.status} />·<Reputation node={node} />
          </p>
        </div>
        <div className="actions">
          {mine && <Link className="btn btn-outline" to={`/host/nodes/${node.id}/edit`}>Edit your node</Link>}
        </div>
      </div>

      <div className="grid cols-3">
        <div className="span-2 stack">
          <div className="card">
            <div className="section-title">Hardware specifications</div>
            <div className="grid cols-3">
              <Spec k="GPU" v={node.gpu_model} />
              <Spec k="VRAM" v={`${node.vram_gb} GB`} />
              <Spec k="CPU" v={node.cpu_model} />
            </div>
            <div className="divider" />
            <div className="grid cols-3">
              <Spec k="CPU cores" v={node.cpu_cores} />
              <Spec k="System RAM" v={`${node.system_ram_gb} GB`} />
              <Spec k="Storage" v={node.storage} />
            </div>
          </div>

          <div className="card">
            <div className="section-title">Software &amp; execution</div>
            <ul className="list-reset stack" style={{ gap: 10 }}>
              <li className="row gap-sm" style={{ alignItems: 'center' }}>
                <span className="badge accent">python</span>
                <span>Available: <b>{node.python_versions.join(' · ')}</b> — you pick one at job submission;
                  dependencies are installed from your <span className="mono" style={{ fontSize: 12 }}>requirements.txt</span></span>
              </li>
              <li className="row gap-sm" style={{ alignItems: 'center' }}>
                <span className="badge info">drive</span><span>Checkpoints &amp; outputs sync to your Google Drive</span>
              </li>
              <li className="row gap-sm" style={{ alignItems: 'center' }}>
                <span className="badge">sandbox</span>
                <span>Your code runs in an isolated folder — no access to the host's other files (Feature 3)</span>
              </li>
            </ul>
            <p className="help" style={{ marginTop: 12 }}>
              Python versions are set by the host.{' '}
              {node.cuda_version ? `CUDA ${node.cuda_version} reported by the worker agent.` : 'CUDA & driver are reported once the worker agent connects.'}
            </p>
          </div>
        </div>

        <div className="stack">
          <div className="card stack">
            <div className="section-title">Pricing</div>
            <div className="price" style={{ fontSize: 30 }}>{bdt(node.hourly_rate)}<span className="u">/hr</span></div>
            <div className="empty-note">Example: a 3-hour rental reserves ≈ {bdt(node.hourly_rate * 3)} in escrow</div>
            <div className="divider" style={{ margin: 0 }} />
            <button className="btn btn-primary btn-block btn-lg" disabled title="Renting arrives with Feature 11 (Module 3)">
              {available ? 'Rent this GPU' : 'Not available right now'}
            </button>
            <p className="help" style={{ textAlign: 'center', margin: 0 }}>
              Renting (whole hours, locked rate) opens with Feature 11 in Module 3.
            </p>
          </div>
          <div className="card stack">
            <div className="section-title">Node reputation</div>
            <div className="between"><span className="muted">Uptime score</span><b className="num">{uptime == null ? 'New' : `${uptime}%`}</b></div>
            {uptime != null && <div className={`meter ${uptime >= 90 ? 'ok' : 'warn'}`}><span style={{ width: `${uptime}%` }} /></div>}
            <div className="between"><span className="muted">Sessions on this node</span><b className="num">{sessions}</b></div>
            <div className="between"><span className="muted">Interrupted</span><b className="num">{node.interrupted_count}</b></div>
            <div className="between"><span className="muted">Listed since</span><b className="num">{monthYear(node.created_at)}</b></div>
          </div>
        </div>
      </div>
    </>
  )
}
