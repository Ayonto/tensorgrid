import { useEffect, useState } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import { api } from '../../core/api'
import { bdt, toDate } from '../../core/format'
import { Alert, Empty, Loading } from '../../core/ui'
import { useFetch } from '../../core/useFetch'
import { duration } from './MyJobs'

function RunForm({ rental, remaining, workspace, review, onReview, fromQueue }) {
  const navigate = useNavigate()
  const { data, loading, error, reload } = useFetch(`/workspaces/${workspace.id}`)
  const [changes, setChanges] = useState({})
  const [busy, setBusy] = useState(false)
  const [problem, setProblem] = useState(null)

  if (loading) return <Loading label="Reading project files…" />
  if (error) return <Alert>{error} <button className="btn-link" onClick={reload}>Retry</button></Alert>
  if (data.truncated) return <Alert>Choose a smaller folder. Drive could only list part of this workspace.</Alert>

  const files = data.files.filter((f) => f.copyable).map((f) => f.path)
  const scripts = files.filter((path) => /\.py$/i.test(path))
  const dependencies = files.filter((path) => /\.(txt|in|pip)$/i.test(path) && path.length <= 100)
  const script = data.script && !data.script_missing ? data.script.path : scripts.length === 1 ? scripts[0] : ''
  const spec = {
    name: workspace.name, rental_id: rental.id, workspace_drive_folder: workspace.drive_folder_id,
    entry_command: script ? `python ${JSON.stringify(script)}` : '',
    arguments: '', python_version: rental.python_versions[0] || '',
    dependency_file: dependencies.includes('requirements.txt') ? 'requirements.txt' : '',
    output_dir: 'outputs', checkpoint_dir: 'checkpoints', ...changes,
  }
  const field = (name) => ({
    id: name, value: spec[name], onChange: (e) => {
      setChanges((old) => ({ ...old, [name]: e.target.value }))
      setProblem(null)
    },
  })

  const toggleReview = (enabled) => {
    onReview(enabled)
    setProblem(null)
    window.scrollTo(0, 0)
  }

  const submit = async (draft) => {
    setBusy(true)
    setProblem(null)
    try {
      const job = await api('/jobs', { method: 'POST', body: {
        ...spec, arguments: spec.arguments || null, dependency_file: spec.dependency_file || null, as_draft: draft,
      } })
      navigate(fromQueue && !draft ? '/jobs/queue?rental_id=' + rental.id : `/jobs/${job.id}`, { replace: true })
    } catch (err) {
      setProblem(err.message)
      setBusy(false)
    }
  }

  const unavailable = remaining <= 0 ? 'This rental has ended.' : rental.problem
  const ready = scripts.length > 0 && rental.python_versions.includes(spec.python_version)
  const formSubmit = (e) => {
    e.preventDefault()
    if (!ready || busy) return
    if (e.nativeEvent.submitter?.value === 'draft') return submit(true)
    if (review) {
      if (!unavailable) submit(false)
    } else {
      toggleReview(true)
    }
  }

  return (
    <form className="jobs-grid" onSubmit={formSubmit}>
      {review ? (
        <section className="panel">
          <div className="panel-head"><h3>What will run</h3></div>
          <div className="panel-body stack">
            <div className="between"><span className="muted">Job</span><b>{spec.name}</b></div>
            <div className="between"><span className="muted">Workspace</span><b>{workspace.drive_folder_path}</b></div>
            <div className="between"><span className="muted">Python</span><b>{spec.python_version}</b></div>
            <div className="between"><span className="muted">Dependencies</span><b>{spec.dependency_file || 'None'}</b></div>
            <div className="between"><span className="muted">Outputs</span><code>{spec.output_dir}</code></div>
            <div className="between"><span className="muted">Checkpoints</span><code>{spec.checkpoint_dir}</code></div>
            <div className="console job-command"><span className="g">{spec.entry_command}</span> {spec.arguments}</div>
            <div className="empty-note">The worker copies your project into a private job folder and sends both result folders back to Google Drive.</div>
          </div>
        </section>
      ) : (
        <div className="stack">
          <section className="card">
            <h2 className="section-title">Run specification</h2>
            {!scripts.length && <Alert>Add a Python script to this workspace, then <button type="button" className="btn-link" onClick={reload}>refresh files</button>.</Alert>}
            <div className="field"><label htmlFor="name">Job name</label>
              <input className="input" {...field('name')} maxLength={120} required pattern=".*\S.*" /></div>
            <div className="field"><label htmlFor="entry_command">Entry command</label>
              <div className="input-group"><span className="prefix mono">$</span>
                <input {...field('entry_command')} list="job-scripts" className="mono" maxLength={300} required placeholder="python train.py" />
                <datalist id="job-scripts">{scripts.map((path) => <option key={path} value={`python ${JSON.stringify(path)}`} />)}</datalist>
              </div>
              <div className="help">Run a .py file relative to the project folder. Quote paths containing spaces.</div>
            </div>
            <div className="field"><label htmlFor="arguments">Arguments (optional)</label>
              <input className="input mono" {...field('arguments')} maxLength={500} placeholder="--epochs 10 --batch-size 32" /></div>
            <div className="grid cols-2">
              <div><label htmlFor="python_version">Python version</label>
                <select className="select" {...field('python_version')} required>
                  {rental.python_versions.map((version) => <option key={version}>{version}</option>)}
                </select><div className="help">Versions offered by this node</div></div>
              <div><label htmlFor="dependency_file">Dependency file</label>
                <input className="input" list="job-dependencies" {...field('dependency_file')}
                  placeholder="None" maxLength={100} />
                <datalist id="job-dependencies">
                  {dependencies.map((path) => <option key={path} value={path} />)}
                </datalist>
                <div className="help">Enter a project file with one pip package per line. Compatible wheels are required.</div></div>
            </div>
          </section>
          <section className="card">
            <h2 className="section-title">Outputs &amp; checkpoints</h2>
            <div className="grid cols-2">
              {[['output_dir', 'Output directory'], ['checkpoint_dir', 'Checkpoint directory']].map(([key, label]) => (
                <div key={key}><label htmlFor={key}>{label}</label>
                  <div className="input-group"><span className="prefix mono">./</span>
                    <input {...field(key)} className="mono" maxLength={120} required /></div></div>
              ))}
            </div>
            <p className="help">Use separate folders relative to the project root. Your script can read their paths from <code>TG_OUTPUT_DIR</code> and <code>TG_CHECKPOINT_DIR</code>.</p>
          </section>
        </div>
      )}
      <aside className="card stack job-summary">
        <h2 className="section-title">Your rental</h2>
        <div className="between"><span className="muted">Node</span><b>{rental.gpu_model}</b></div>
        <div className="between"><span className="muted">Locked rate</span><b className="num">{bdt(rental.locked_rate)}/hr</b></div>
        <div className="between"><span className="muted">Time remaining</span><b className="num">{duration(remaining)}</b></div>
        <div className="divider" />
        <div className="help">Setup and training use your remaining rental time. Launching a job adds no separate charge.</div>
        <Alert kind="warn">{unavailable}</Alert>
        <Alert>{problem}</Alert>
        <button key={review ? 'launch' : 'review'} className="btn btn-primary btn-block" disabled={busy || !ready || !!unavailable}>
          {busy ? 'Validating…' : fromQueue ? (review ? 'Add to queue' : 'Review job')
            : (review ? 'Launch job' : 'Review & launch')}
        </button>
        {review ? <button type="button" className="btn btn-ghost btn-block" disabled={busy} onClick={() => toggleReview(false)}>Back</button>
          : <button type="submit" value="draft" className="btn btn-ghost btn-block" disabled={busy || !ready || !remaining}>Save draft</button>}
      </aside>
    </form>
  )
}

export default function NewJob() {
  const [params] = useSearchParams()
  const fromQueue = params.get('from') === 'queue'
  const [rentalId, setRentalId] = useState(params.get('rental_id') || '')
  const [workspaceId, setWorkspaceId] = useState(params.get('workspace_id') || '')
  const [review, setReview] = useState(false)
  const rentals = useFetch('/jobs/rentals')
  const spaces = useFetch('/workspaces')
  const [now, setNow] = useState(Date.now)
  const { data, reload } = rentals
  useEffect(() => {
    if (!data) return
    const start = performance.now()
    const tick = () => setNow(toDate(data.server_time).getTime() + performance.now() - start)
    tick()
    const clock = setInterval(tick, 1000)
    const refresh = setTimeout(reload, 15000)
    return () => { clearInterval(clock); clearTimeout(refresh) }
  }, [data, reload])

  const list = data?.rentals || []
  const workspaces = spaces.data || []
  const rental = list.find((r) => r.id === Number(rentalId))
  const workspace = workspaces.find((w) => w.id === Number(workspaceId))
  const remaining = (r) => Math.max(0, Math.ceil((toDate(r.ends_at) - now) / 1000))
  const loading = (!data && rentals.loading) || (!spaces.data && spaces.loading)
  const problem = rentals.error || spaces.error
  const reviewing = review && rental && workspace
  return (
    <>
      <div className="breadcrumb"><Link className="btn-link" to="/jobs">My Jobs</Link>
        {fromQueue && <> / <Link className="btn-link" to={'/jobs/queue?rental_id=' + rentalId}>Queue</Link></>}
        {' / New job'}{reviewing && ' / Review'}</div>
      <div className="page-head"><div><h1>{reviewing ? (fromQueue ? 'Review job' : 'Review & launch') : 'New training job'}</h1>
        <p>{reviewing ? 'Confirm the run before it enters the queue.' : 'Choose a rented GPU and a Google Drive project.'}</p></div></div>
      {loading && <Loading />}
      {problem && <Alert>{problem} <button className="btn-link" onClick={() => { reload(); spaces.reload() }}>Retry</button></Alert>}
      {!loading && !problem && !reviewing && (
        <section className="card job-choice">
          <h2 className="section-title">Run on your rented GPU</h2>
          {!list.length ? (
            <Empty title="No active rentals">You need a rental with time remaining to submit a job. <Link className="btn-link" to="/marketplace">Browse GPUs</Link></Empty>
          ) : (
            <div className="grid cols-2">
              <div><label htmlFor="rental">Choose a rental</label>
                <select id="rental" className="select" value={rental?.id || ''} onChange={(e) => { setRentalId(e.target.value); setReview(false) }}>
                  <option value="">Select a rented GPU</option>
                  {list.map((r) => <option value={r.id} key={r.id}>#{r.id} · {r.gpu_model} · {r.host_name} · {duration(remaining(r))} left</option>)}
                </select>
                {!workspace && <Alert kind="warn">{rental?.problem}</Alert>}
              </div>
              <div><label htmlFor="workspace">Project folder (Google Drive)</label>
                <select id="workspace" className="select" value={workspace?.id || ''} disabled={!workspaces.length}
                  onChange={(e) => { setWorkspaceId(e.target.value); setReview(false) }}>
                  <option value="">{workspaces.length ? 'Choose a workspace' : 'No workspaces yet'}</option>
                  {workspaces.map((w) => <option key={w.id} value={w.id}>{w.drive_folder_path || w.name}</option>)}
                </select>
                <div className="help"><Link className="btn-link" to="/workspaces">Manage Drive workspaces</Link></div>
              </div>
            </div>
          )}
        </section>
      )}
      {rental && workspace && <RunForm key={`${rental.id}-${workspace.id}`} rental={rental} remaining={remaining(rental)}
        workspace={workspace} review={review} onReview={setReview} fromQueue={fromQueue} />}
    </>
  )
}
