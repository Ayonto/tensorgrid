import { useCallback, useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { api } from '../../core/api'
import { bdt, dateTime, toDate } from '../../core/format'
import { Alert, Confirm, Loading, StatusBadge } from '../../core/ui'
import { RentalSummary, Results, Telemetry } from './StudioPanels'
import { useSnapshot } from '../wallet/useSnapshot'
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
  const reload = useCallback(() => setAttempt(n => n + 1), [])
  return { data, now, error, reload }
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

function Recovery({ id, refund, refreshStudio }) {
  const { data, error, reload } = useSnapshot(['/jobs/' + id + '/recovery'], 30000)
  const info = data?.[0]
  useEffect(() => {
    // A late upload also changes the downloadable files in the finished job.
    if (info?.checkpoint_id) refreshStudio()
  }, [info?.checkpoint_id, refreshStudio])
  const [problem, setProblem] = useState('')
  const [pending, setPending] = useState(false)
  const navigate = useNavigate()
  async function resume(rental) {
    if (pending || error || !info?.checkpoint_id) return
    setPending(true)
    setProblem('')
    try {
      const params = new URLSearchParams({ rental_id: rental, checkpoint_id: info.checkpoint_id })
      const child = await api('/jobs/' + id + '/resume?' + params, { method: 'POST' })
      navigate('/jobs/' + child.id)
    } catch (e) {
      setProblem(e.message)
      setPending(false)
      reload()
    }
  }
  return <section className="panel studio-recovery">
    <div className="panel-head">
      <h3>Session recovery</h3>
      <button className="btn btn-sm btn-outline" disabled={pending} onClick={() => { setProblem(''); reload() }}>Refresh</button>
    </div>
    <div className="panel-body" aria-live="polite">
      {refund > 0 && <p><strong>{bdt(refund)} refunded</strong> to your <Link className="btn-link" to="/wallet">wallet</Link> for unused rental time.</p>}
      <Alert>{error || problem}</Alert>
      {!info && !error && <p>Checking Google Drive for checkpoints…</p>}
      {info?.replacement_id && <div className="between wrap">
        <Link className="btn-link" to={'/jobs/' + info.replacement_id}>Replacement job #{info.replacement_id}</Link>
        <StatusBadge status={info.status} />
      </div>}
      {info?.checkpoint === null && <p>No usable checkpoint was found in Google Drive. This page checks again if the worker reconnects and finishes uploading.</p>}
      {info?.checkpoint && <>
        <div className="between wrap"><b>Latest checkpoint in Google Drive</b><small>{dateTime(info.saved_at)}</small></div>
        <code>{info.checkpoint}</code>
        <p>Your script must load <code>TG_RESUME_CHECKPOINT</code> and support this checkpoint format.
          Otherwise training may restart from the beginning. Your selected rental continues billing at its locked rate.</p>
        {info.rentals.map(r => <div className="between wrap recovery-option" key={r.id}>
          <div><b>{r.gpu_model} · Rental #{r.id}</b><br />
            <small>{bdt(r.locked_rate)}/hr · Ends {dateTime(r.ends_at)}</small></div>
          <button className="btn btn-primary" disabled={pending || !!error}
            onClick={() => resume(r.id)}>Resume on this node</button>
        </div>)}
        {!info.rentals.length && <Link className="btn-link" to="/marketplace">Rent another compatible node to resume</Link>}
      </>}
    </div>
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
  const confirmLabel = action === 'delete' ? 'Delete draft' : action === 'remove' ? 'Cancel job' : 'Stop job'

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
      } else if (kind === 'remove') {
        await api('/jobs/queues/' + rental.id + '/jobs/' + id, { method: 'DELETE' })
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
          {rental && (live || draft || job.status === 'interrupted') &&
            <Link className="btn btn-outline" to={'/jobs/queue?rental_id=' + rental.id}>View queue</Link>}
          {draft && <>
            <button className="btn btn-outline" disabled={busy} onClick={() => setAction('delete')}>Delete draft</button>
            <button className="btn btn-primary" disabled={busy} onClick={() => act('launch')}>Launch job</button>
          </>}
          {live && <>
            <button className="btn btn-outline" disabled={busy || !canExtend} onClick={() => { setHours('1'); setAction('extend') }}>Extend rental</button>
            <button className="btn btn-danger" disabled={busy || job.stop_requested} onClick={() => setAction(job.status === 'queued' ? 'remove' : 'stop')}>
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
      {job.status === 'interrupted' && (job.started_at
        ? <Recovery key={id} id={id} refund={rental?.refund} refreshStudio={reload} />
        : <Alert kind="warn">The rental ended before this job could start.</Alert>)}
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
      {['delete', 'stop', 'remove'].includes(action) && <Confirm title={confirmLabel + '?'} confirmLabel={confirmLabel}
        danger busy={busy} onCancel={() => setAction(null)} onConfirm={() => act(action)}>
        <p>{draft ? 'This removes the saved run specification.' : action === 'remove'
          ? 'This removes the job from the queue. Your rental stays active.'
          : 'The worker will save available outputs and checkpoints to Drive. Your rental stays active.'}</p>
      </Confirm>}
    </div>
  )
}

export default function JobDetail() {
  const { jobId } = useParams()
  return <Job key={jobId} id={jobId} />
}
