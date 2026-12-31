import { useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api } from '../../core/api'
import { dateTime } from '../../core/format'
import { Alert, Loading, VerificationBadge } from '../../core/ui'
import { useSnapshot } from '../wallet/useSnapshot'
import WorkerSetup from './WorkerSetup'
import './verification.css'

const fields = [
  ['gpu_model', 'GPU model'], ['vram_gb', 'Total VRAM'], ['cpu_model', 'CPU model'],
  ['cpu_cores', 'Physical cores'], ['system_ram_gb', 'System RAM'],
  ['work_path', 'Training folder'], ['free_disk_gb', 'Free disk'], ['python_versions', 'Python versions'],
]
const reasons = {
  edited: 'Listing edited', requested: 'Recheck requested', report: 'Worker report',
  incomplete: 'Incomplete report', simulated: 'Simulated report',
}
function format(key, value) {
  if (value == null || value === '') return '—'
  if (Array.isArray(value)) return value.join(', ')
  if (key === 'free_disk_gb') return value + ' GB'
  return key.endsWith('_gb') ? value + ' GiB' : value
}

function Comparison({ registered, check }) {
  return <table className="table hw-table">
    <thead><tr><th>Resource</th><th>Registered</th><th>Detected</th><th>Result</th></tr></thead>
    <tbody>{fields.map(([key, label]) => {
      const reading = check?.detected?.[key]
      const mismatch = check?.mismatched_fields.includes(key)
      const pending = !check || check.status === 'pending'
      const state = pending ? 'Waiting' : mismatch ? 'Mismatch' : !registered[key] ? 'Unlisted' : 'Match'
      return <tr key={key} className={mismatch ? 'hw-different' : ''}>
        <th scope="row">{label}</th>
        <td data-label="Registered">{format(key, registered[key])}</td>
        <td data-label="Detected">{format(key, reading)}</td>
        <td><span className={'badge ' + (state === 'Match' ? 'ok' : state === 'Mismatch' ? 'err' : 'off')}>{state}</span></td>
      </tr>
    })}</tbody>
  </table>
}

function description(check, registered) {
  if (check?.status === 'verified') return 'The advertised resources match the worker report. Rentals also require a live, available node.'
  if (check?.status === 'mismatch' && (!registered.work_path || !registered.free_disk_gb)) {
    return 'New rentals are blocked. Choose Edit specifications, then set the training folder and the free disk you offer.'
  }
  if (check?.status === 'mismatch') return 'New rentals are blocked. Correct the highlighted specifications or reconnect the right machine.'
  if (check?.reason === 'simulated') return 'Simulated reports cannot verify a node. Run the agent without --simulate on a supported GPU.'
  if (check?.reason === 'incomplete') return 'The worker did not report every resource. Download the latest agent and check the missing readings.'
  return 'New rentals are paused until the worker sends a complete live report. This page refreshes automatically.'
}

function HardwareCheck({ nodeId }) {
  const [offset, setOffset] = useState(0)
  const [busy, setBusy] = useState(false)
  const [problem, setProblem] = useState('')
  const base = '/nodes/' + nodeId + '/verification'
  const { data, error, reload } = useSnapshot([base + '?offset=' + offset], 7000)
  const verify = async () => {
    setBusy(true)
    setProblem('')
    try {
      await api(base, { method: 'POST' })
      setOffset(0)
      reload()
    } catch (e) { setProblem(e.message) }
    finally { setBusy(false) }
  }
  const warning = (problem || error) && <Alert>{problem || error}{' '}
    <button type="button" className="btn-link" onClick={() => { setProblem(''); reload() }}>Retry</button></Alert>
  if (!data) return warning || <Loading />
  const [{ registered, current, history, more, status }] = data
  const edit = '/host/nodes/' + nodeId + '/edit'
  return <div className="hw-page">
    <div className="breadcrumb"><Link to="/host/nodes"><b>My Nodes</b></Link> / Node #{nodeId} / Hardware verification</div>
    <div className="page-head">
      <div><h1>Hardware verification</h1><p>{registered.gpu_model} · Node #{nodeId}</p></div>
      <div className="actions">
        <Link className="btn btn-outline" to={edit} state={{ fromCheck: true }}>Edit specifications</Link>
        <button className="btn btn-primary" disabled={busy || current?.reason === 'requested'} onClick={verify}>
          {busy ? 'Requesting…' : current?.reason === 'requested' ? 'Waiting for report' : 'Re-verify'}
        </button>
      </div>
    </div>
    {warning}
    <div className="hw-layout">
      <div className="hw-main">
        <section className="panel">
          <div className="panel-body hw-summary" aria-live="polite">
            <div className="between wrap">
              <VerificationBadge status={status} />
              <span className="muted">{current ? reasons[current.reason] + ' · ' + dateTime(current.checked_at) : 'No reports yet'}</span>
            </div>
            <p>{description(current, registered)}</p>
            {status === 'mismatch' && <Link className="btn-link" to={edit}
              state={{ fromCheck: true, correction: current.detected, fields: current.mismatched_fields }}>
              Review detected values in editor
            </Link>}
          </div>
          <Comparison registered={registered} check={current} />
          <div className="hw-foot">Free disk is measured on the drive that holds the training folder and must be at least the registered amount. The worker must support every advertised Python version.</div>
        </section>
        <section className="panel hw-history">
          <div className="panel-head"><h3>Verification history</h3></div>
          {!history.length && <div className="panel-body muted">The first worker report will appear here.</div>}
          {history.map(check => <details key={check.id}>
            <summary><span>{dateTime(check.checked_at)}</span>
              <span className="muted">{check.mismatched_fields.length ?
                fields.filter(([key]) => check.mismatched_fields.includes(key)).map(([, label]) => label).join(', ') :
                reasons[check.reason]}</span>
              <VerificationBadge status={check.status} />
            </summary>
            <Comparison registered={check.registered} check={check} />
          </details>)}
          {(more || offset > 0) && <div className="panel-body between">
            <button className="btn btn-outline btn-sm" disabled={!offset} onClick={() => setOffset(offset - 10)}>Newer</button>
            <button className="btn btn-outline btn-sm" disabled={!more} onClick={() => setOffset(offset + 10)}>Older</button>
          </div>}
        </section>
      </div>
      <WorkerSetup nodeId={nodeId} />
    </div>
  </div>
}

export default function HardwareVerification() {
  const { nodeId } = useParams()
  return <HardwareCheck key={nodeId} nodeId={nodeId} />
}
