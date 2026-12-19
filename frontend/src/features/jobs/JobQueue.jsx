import { useEffect, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { api } from '../../core/api'
import { dateTime, toDate } from '../../core/format'
import { Alert, Confirm, Empty, Loading, StatusBadge } from '../../core/ui'
import { useSnapshot } from '../wallet/useSnapshot'
import { duration } from './MyJobs'

function QueueHeader({ description = 'Jobs run one at a time on the selected rental.', children }) {
  return <div className="page-head">
    <div><h1>Training job queue</h1><p>{description}</p></div>
    {children && <div className="actions jobs-actions">{children}</div>}
  </div>
}

function Move({ up, name, disabled, onClick }) {
  const label = 'Move ' + name + (up ? ' up' : ' down')
  return <button className="btn btn-outline btn-sm queue-move" type="button" disabled={disabled} onClick={onClick} title={label} aria-label={label}>
    <svg width="16" height="16" viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d={up ? 'M4 10L10 4L16 10M10 4V16' : 'M4 10L10 16L16 10M10 16V4'} />
    </svg>
  </button>
}

function QueuePanel({ id, rentals, selectRental }) {
  const path = '/jobs/queues/' + id
  const { data, error, reload } = useSnapshot([path], 4000)
  const [updated, setUpdated] = useState(null)
  const [removing, setRemoving] = useState(null)
  const [busy, setBusy] = useState(false)
  const [problem, setProblem] = useState('')
  const [elapsed, setElapsed] = useState(0)
  const queue = updated && (!data || updated.server_time > data[0].server_time) ? updated : data?.[0]

  useEffect(() => {
    if (!queue?.active) return
    const start = performance.now()
    setElapsed(0)
    const tick = setInterval(() => setElapsed(performance.now() - start), 1000)
    return () => clearInterval(tick)
  }, [queue])

  async function change(method, suffix, body) {
    if (busy) return
    setProblem('')
    setBusy(true)
    try {
      const fresh = await api(path + suffix, { method, body })
      setUpdated(fresh)
    } catch (e) { setProblem(e.message) }
    finally {
      setBusy(false)
      setRemoving(null)
      reload()
    }
  }
  function move(index, delta) {
    const order = queue.pending.map(job => job.id)
    const next = [...order]
    next.splice(index + delta, 0, ...next.splice(index, 1))
    change('PUT', '/order', { expected_order: order, job_ids: next })
  }
  const settings = body => change('PATCH', '', body)
  const failure = error && <Alert>{error} <button className="btn-link" onClick={reload}>Retry</button></Alert>
  if (!queue) return <><QueueHeader />{failure || <Loading />}</>
  const seconds = Math.max(0, Math.ceil((toDate(queue.ends_at) - toDate(queue.server_time) - elapsed) / 1000))
  const open = queue.active && seconds > 0
  const blocked = busy || !!error || !open
  const running = queue.running
  const rows = open ? queue.pending : [...queue.unstarted, ...queue.pending]
  const low = seconds < queue.min_remaining_minutes * 60
  const minimums = [...new Set([0, 1, 5, 10, 15, 30, 60, 120, queue.min_remaining_minutes])].sort((a, b) => a - b)
  const addJob = '/jobs/new?from=queue&rental_id=' + id
  const viewRental = '/rentals?rental=' + id
  const status = !open ? 'Queue closed' : queue.paused ? 'Paused' :
    low ? 'Time limit' : queue.worker_problem ? 'Waiting for worker' : 'Auto-start on'
  const awaiting = queue.rental_status === 'requested'
  return <>
    {open ? <QueueHeader>
      <button className="btn btn-outline" disabled={blocked}
        onClick={() => settings({ paused: !queue.paused })}>{queue.paused ? 'Resume queue' : 'Pause queue'}</button>
      <Link className="btn btn-primary" to={addJob}>+ Add job</Link>
    </QueueHeader> : <QueueHeader description={'Rental #' + id + ' · ' + queue.gpu_model}>
      <Link className="btn btn-outline" to={viewRental}>View rental</Link>
      {rentals.some(r => String(r.id) !== id) && <Link className="btn btn-primary" to="/jobs/queue">Active queues</Link>}
    </QueueHeader>}
    {failure}
    <Alert onClose={() => setProblem('')}>{problem}</Alert>
    {open && <section className="card job-choice">
      <div className="grid queue-settings">
        <div>
          <label htmlFor="queue-rental">Rental</label>
          <select className="select" id="queue-rental" value={id} disabled={busy} onChange={e => selectRental(e.target.value)}>
            {!rentals.some(r => String(r.id) === id) && <option value={id}>#{id} · {queue.gpu_model}</option>}
            {rentals.map(r => <option key={r.id} value={r.id}>#{r.id} · {r.gpu_model} · {r.host_name}</option>)}
          </select>
          <div className="help">
            {duration(seconds)} left · <Link className="btn-link" to={viewRental}>View rental</Link>
          </div>
        </div>
        <div>
          <label htmlFor="queue-failure">When a job fails</label>
          <select id="queue-failure" className="select" disabled={blocked} value={queue.pause_on_failure ? 'pause' : 'continue'}
            onChange={e => settings({ pause_on_failure: e.target.value === 'pause' })}>
            <option value="continue">Continue to next job</option><option value="pause">Pause queue</option>
          </select>
          <div className="help">Rental time and billing continue while paused.</div>
        </div>
        <div>
          <label htmlFor="queue-minimum">Minimum time to start a job</label>
          <select id="queue-minimum" className="select" disabled={blocked} value={queue.min_remaining_minutes}
            onChange={e => settings({ min_remaining_minutes: Number(e.target.value) })}>
            {minimums.map(m => <option value={m} key={m}>{m ? m + ' min remaining' : 'Any time remaining'}</option>)}
          </select>
          <div className="help">Training stops when the rental ends.</div>
        </div>
      </div>
    </section>}
    {!open && rows.length > 0 && <Alert kind="warn">Rental #{id} ended before these jobs could start.</Alert>}
    {open && queue.paused && (queue.paused_by_job_id || running) && <Alert kind="warn">
      {queue.paused_by_job_id ? <>Paused after <Link className="btn-link" to={'/jobs/' + queue.paused_by_job_id}>job #{queue.paused_by_job_id}</Link> failed. </> : 'Queue paused. '}
      {running ? 'The current job will keep running.' : 'Resume the queue to start the next job.'}
    </Alert>}
    {open && low && <Alert kind="warn">Less than {queue.min_remaining_minutes} min remain.
      {' '}<Link className="btn-link" to={viewRental}>Extend the rental</Link> or lower the start limit.</Alert>}
    {open && <Alert kind="warn">{queue.worker_problem}</Alert>}
    <section className="panel table-wrap">
      <div className="panel-head">
        <h3>{!open && rows.length ? 'Did not start' : 'Execution order'}</h3>
        <span className={'actions badge ' + (!open ? 'off' : queue.paused || low || queue.worker_problem ? 'busy' : 'accent')} role="status">
          {awaiting ? 'Awaiting approval' : status}
        </span>
      </div>
      {awaiting ? <Empty title="Waiting for the host">You can add jobs when the rental starts.</Empty> :
        !running && !rows.length ? <Empty title={open ? 'No jobs waiting' : 'No jobs left in the queue'}>
        {open ? <Link className="btn-link" to={addJob}>Add a training job</Link> :
          <Link className="btn-link" to="/jobs">View job history</Link>}
      </Empty> : <table className="table stack-table jobs-table" aria-label={open ? 'Queue order' : 'Unstarted jobs'}>
        <thead><tr><th>Position</th><th>Job</th><th>Status</th><th>Submitted</th>{open && <th aria-label="Actions" />}</tr></thead>
        <tbody>
          {running && <tr className="queue-running">
            <td className="muted" data-label="Position">Now</td>
            <td className="t-main"><Link to={'/jobs/' + running.id}>{running.name}</Link></td>
            <td data-label="Status"><StatusBadge status={running.status} /></td>
            <td className="muted" data-label="Submitted">{dateTime(running.submitted_at)}</td>
            {open && <td><Link className="btn btn-outline btn-sm" to={'/jobs/' + running.id}>Open studio</Link></td>}
          </tr>}
          {rows.map((job, i) => <tr className="queue-pending" key={job.id}>
            <td className="num" data-label="Position">{job.position || i + 1}</td>
            <td className="t-main"><Link to={'/jobs/' + job.id}>{job.name}</Link></td>
            <td data-label="Status"><StatusBadge status={open ? job.status : 'interrupted'} /></td>
            <td className="muted" data-label="Submitted">{dateTime(job.submitted_at)}</td>
            {open && <td><div className="queue-actions">
              <Move up name={job.name} disabled={blocked || i === 0} onClick={() => move(i, -1)} />
              <Move name={job.name} disabled={blocked || i === rows.length - 1} onClick={() => move(i, 1)} />
              <button className="btn btn-ghost btn-sm" aria-label={'Remove ' + job.name} disabled={blocked}
                onClick={() => setRemoving(job)}>Remove</button>
            </div></td>}
          </tr>)}
        </tbody>
      </table>}
    </section>
    {removing && <Confirm title="Remove from queue?" confirmLabel="Remove job" danger busy={busy} disabled={blocked}
      onCancel={() => setRemoving(null)} onConfirm={() => change('DELETE', '/jobs/' + removing.id)}>
      <p>{removing.name} will stay in your job history as stopped. This does not end your rental.</p>
    </Confirm>}
  </>
}

export default function JobQueue() {
  const [params, setParams] = useSearchParams()
  const selected = params.get('rental_id')
  const { data, error, reload } = useSnapshot(['/jobs/rentals'], 15000)
  const rentals = data?.[0].rentals || []
  const first = rentals[0]?.id
  useEffect(() => {
    if (!selected && first) setParams({ rental_id: first }, { replace: true })
  }, [selected, first, setParams])
  useEffect(() => { window.scrollTo(0, 0) }, [selected])
  const valid = selected && /^[1-9]\d*$/.test(selected)
  return <>
    <div className="breadcrumb"><Link className="btn-link" to="/jobs">My Jobs</Link> / Queue</div>
    {!valid && <QueueHeader />}
    {error && <Alert>{error} <button className="btn-link" onClick={reload}>Retry</button></Alert>}
    {valid
      ? <QueuePanel id={selected} key={selected} rentals={rentals} selectRental={rental_id => setParams({ rental_id })} />
      : selected ? <Alert>Invalid rental number.</Alert>
        : !data || first ? (!error && <Loading />) :
          <div className="panel"><Empty title="No active rentals">
            <Link className="btn-link" to="/marketplace">Rent a GPU</Link> to start a training job queue.
          </Empty></div>}
  </>
}
