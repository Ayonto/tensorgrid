import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { api } from '../../core/api'
import { bdt, dateTime, toDate } from '../../core/format'
import { Alert, Confirm, Loading, StatusBadge } from '../../core/ui'
import { RentalSummary, Results, Telemetry } from './StudioPanels'
import Terminal from './Terminal'
import './studio.css'

const isLive = job => job?.status === 'running' || job?.status === 'queued'

// Keep the last snapshot visible through transient failures. A new action
// invalidates any in-flight poll so it cannot overwrite the action's result.
function useStudio(id, busy) {
  const [data, setData] = useState(null)
  const [now, setNow] = useState(null)
  const [error, setError] = useState(null)
  const [attempt, setAttempt] = useState(0)
  useEffect(() => {
    if (busy) return
    let closed = false
    let timer
    let clock
    async function refresh() {
      try {
        const snapshot = await api('/jobs/' + id + '/studio')
        if (closed) return
        clearInterval(clock)
        setData(snapshot)
        setError(null)
        const start = performance.now()
        const tick = () => setNow(toDate(snapshot.server_time).getTime() + performance.now() - start)
        tick()
        if (isLive(snapshot.job)) {
          clock = setInterval(tick, 1000)
          timer = setTimeout(refresh, 2000)
        }
      } catch (e) {
        if (closed) return
        setError(e.message)
        if (e.status && e.status < 500) setData(null)
        else timer = setTimeout(refresh, 4000)
      }
    }
    refresh()
    return () => { closed = true; clearTimeout(timer); clearInterval(clock) }
  }, [id, busy, attempt])
  return { data, now, error, reload: () => setAttempt(n => n + 1) }
}

function RunSpec({ job }) {
  return (
    <details className="panel studio-spec" open={job.status === 'draft'}>
      <summary>Run specification</summary>
      <dl>
        <dt>Python</dt><dd>{job.python_version}</dd>
        <dt>Dependencies</dt><dd>{job.dependency_file || 'None'}</dd>
        <dt>Outputs</dt><dd>{job.output_dir}</dd>
        <dt>Checkpoints</dt><dd>{job.checkpoint_dir}</dd>
      </dl>
      {job.workspace_id && <Link className="btn-link" to={'/workspaces?ws=' + job.workspace_id}>Open workspace</Link>}
    </details>
  )
}

function Recovery({ id }) {
  const [info, setInfo] = useState(null)
  const [error, setError] = useState(null)
  const [pending, setPending] = useState(false)
  const navigate = useNavigate()
  useEffect(() => {
    let active = true
    api('/jobs/' + id + '/recovery')
      .then(result => { if (active) setInfo(result) })
      .catch(e => { if (active) setError(e.message) })
    return () => { active = false }
  }, [id])
  async function resume(rental) {
    setPending(true)
    try {
      const params = new URLSearchParams({ rental_id: rental, checkpoint_id: info.checkpoint_id })
      const child = await api('/jobs/' + id + '/resume?' + params, { method: 'POST' })
      navigate('/jobs/' + child.id)
    } catch (e) {
      setError(e.message)
      setPending(false)
    }
  }
  return <section className="panel">
    <h3>Session recovery</h3>
    {error && <Alert>{error}</Alert>}
    {!info && !error && <p>Checking Google Drive for checkpoints...</p>}
    {info?.replacement_id && <Link to={'/jobs/' + info.replacement_id}>
      Replacement job #{info.replacement_id} ({info.status})
    </Link>}
    {info?.checkpoint === null && <p>No saved checkpoint is available in Google Drive.</p>}
    {info?.checkpoint && <>
      <p>Latest saved checkpoint <code>{info.checkpoint}</code></p>
      <p>Recovery depends on a valid checkpoint and a training script that loads
        <code> TG_RESUME_CHECKPOINT</code>. Otherwise training may start over.
        Your selected rental continues billing at its current rate.</p>
      {info.rentals.map(r => <button key={r.id} className="btn btn-primary" disabled={pending}
        onClick={() => resume(r.id)}>Resume on {r.gpu_model} (rental #{r.id})</button>)}
      {!info.rentals.length && <Link to="/marketplace">Rent another compatible node to resume</Link>}
    </>}
  </section>
}

function Job({ id }) {
  const [busy, setBusy] = useState(false)
  const [problem, setProblem] = useState(null)
  const [notice, setNotice] = useState(null)
  const [action, setAction] = useState(null)
  const [hours, setHours] = useState('1')
  const navigate = useNavigate()
  const { data, error, now, reload } = useStudio(id, busy)
  const refreshError = error && <Alert>{error} <button className="btn-link" onClick={reload}>Retry</button></Alert>
  if (!data) return refreshError || <Loading />
  const { job, rental, files } = data
  const draft = job.status === 'draft'
  const live = isLive(job)
  const remaining = rental?.ends_at ? (rental.status === 'active'
    ? Math.max(0, Math.ceil((toDate(rental.ends_at) - now) / 1000)) : 0) : null
  const canExtend = live && remaining > 0 && !job.stop_requested && !error
  const validHours = /^[1-9]\d*$/.test(hours) && Number.isSafeInteger(Number(hours))
  const stopLabel = job.status === 'queued' ? 'Cancel job' : 'Stop job'
  const confirmLabel = action === 'delete' ? 'Delete draft' : stopLabel

  const act = async (kind) => {
    setBusy(true)
    setProblem(null)
    setNotice(null)
    try {
      if (kind === 'extend') {
        const updated = await api('/rentals/' + rental.id + '/extend', {
          method: 'POST', body: { hours: Number(hours), expected_hours: rental.hours, request_id: crypto.randomUUID() },
        })
        window.dispatchEvent(new Event('tg:escrow'))
        setNotice('Rental extended until ' + dateTime(updated.ends_at) + '.')
      } else if (kind === 'delete') {
        await api('/jobs/' + id, { method: 'DELETE' })
        navigate('/jobs', { replace: true })
      } else {
        await api('/jobs/' + id + '/' + kind, { method: 'POST' })
      }
    } catch (e) {
      setProblem(e.message)
    } finally {
      setAction(null)
      setBusy(false)
      reload()
    }
  }

  const results = <Results files={files} job={job} live={live} />
  return (
    <div className="studio">
      <div className="breadcrumb"><Link className="btn-link" to="/jobs">My Jobs</Link> / #{job.id} / {draft ? 'Draft' : live ? 'Training studio' : 'Results'}</div>
      <div className="page-head">
        <div><h1 className="job-name">{job.name} <StatusBadge status={job.status} /></h1>
          <p>{[job.node_gpu_model, job.rental_id && 'Rental #' + job.rental_id, dateTime(job.created_at)].filter(Boolean).join(' · ')}</p>
        </div>
        <div className="actions">
          {draft && <>
            <button className="btn btn-outline" disabled={busy} onClick={() => setAction('delete')}>Delete draft</button>
            <button className="btn btn-primary" disabled={busy} onClick={() => act('launch')}>Launch job</button>
          </>}
          {live && <>
            <button className="btn btn-outline" disabled={busy || !canExtend} onClick={() => { setHours('1'); setAction('extend') }}>Extend rental</button>
            <button className="btn btn-danger" disabled={busy || job.stop_requested} onClick={() => setAction('stop')}>
              {job.stop_requested ? 'Stopping…' : stopLabel}
            </button>
          </>}
        </div>
      </div>
      {refreshError}
      <Alert onClose={() => setProblem(null)}>{problem}</Alert>
      <Alert kind="ok" onClose={() => setNotice(null)}>{notice}</Alert>
      <Alert kind="info">{job.stop_requested && 'Waiting for the worker to stop and sync available files.'}</Alert>
      <Alert kind="warn">{live && !job.stop_requested && remaining === 0 &&
        'Rental ended. Waiting for final job status and any available results.'}</Alert>
      <Alert kind={job.status === 'failed' ? 'err' : 'info'}>{job.message}</Alert>
      <div className="studio-command"><span className="badge accent">Run</span>
        <code>{job.entry_command} {job.arguments}</code><small>Python {job.python_version}</small>
      </div>
      {job.status === 'interrupted' && <Recovery key={id} id={id} />}
      {draft ? <RunSpec job={job} /> : <>
        <RentalSummary data={data} now={now} remaining={remaining} live={live} />
        <div className="jobs-grid">
          <div className="stack">
            {!live && results}
            <Terminal id={id} live={live} connected={!error} />
            {live && results}
          </div>
          <div className="stack">
            {(live || data.telemetry) && <Telemetry data={data} now={now} live={live} />}
            <RunSpec job={job} />
          </div>
        </div>
      </>}
      {action === 'extend' && <Confirm title="Extend rental" confirmLabel="Confirm extension"
        busy={busy} disabled={!canExtend || !validHours} onCancel={() => setAction(null)} onConfirm={() => act('extend')}>
        <p>Additional time uses the locked rate of {bdt(rental.locked_rate)}/hr. The extra amount will be reserved from your wallet.</p>
        <div className="field"><label htmlFor="extra-hours">Extra hours</label>
          <input className="input" type="number" min="1" step="1" id="extra-hours" value={hours}
            disabled={busy} onChange={e => setHours(e.target.value)} /></div>
        {!canExtend ? <Alert>This rental can no longer be extended from this job.</Alert> : validHours ?
          <div className="between"><span>Additional escrow</span><b>{bdt(Number(hours) * rental.locked_rate)}</b></div>
          : <Alert>Enter a positive whole number of hours.</Alert>}
      </Confirm>}
      {(action === 'delete' || action === 'stop') && <Confirm title={confirmLabel + '?'} confirmLabel={confirmLabel}
        danger busy={busy} onCancel={() => setAction(null)} onConfirm={() => act(action)}>
        <p>{draft ? 'This removes the saved run specification.' : 'The worker will save available outputs and checkpoints to Drive. Your rental stays active.'}</p>
      </Confirm>}
    </div>
  )
}

export default function JobDetail() {
  const { jobId } = useParams()
  return <Job key={jobId} id={jobId} />
}
