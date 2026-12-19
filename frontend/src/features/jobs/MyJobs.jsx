import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { dateTime, toDate } from '../../core/format'
import { Alert, Empty, Loading, StatusBadge } from '../../core/ui'
import { useFetch } from '../../core/useFetch'

const filters = ['all', 'queued', 'running', 'completed', 'interrupted', 'failed', 'stopped', 'draft']

export function duration(seconds) {
  const hours = Math.floor(seconds / 3600)
  const minutes = Math.floor(seconds / 60) % 60
  const rest = Math.floor(seconds % 60)
  return hours ? `${hours}h ${minutes}m ${rest}s` : `${minutes}m ${rest}s`
}

export default function MyJobs() {
  const { data, error, loading, reload } = useFetch('/jobs')
  const [query, setQuery] = useState('')
  const [filter, setFilter] = useState('all')
  const jobs = data || []
  const refresh = jobs.some((j) => ['queued', 'running'].includes(j.status))

  useEffect(() => {
    if (!refresh || loading) return
    const timer = setTimeout(reload, 4000)
    return () => clearTimeout(timer)
  }, [reload, refresh, loading])

  const visible = jobs.filter((j) => (filter === 'all' || j.status === filter)
    && [j.name, j.node_gpu_model, String(j.id)].some((v) => v?.toLowerCase().includes(query.trim().toLowerCase())))

  return (
    <>
      <div className="page-head">
        <div><h1>My Jobs</h1><p>Training jobs and saved drafts</p></div>
        <div className="actions jobs-actions">
          <label className="search"><input type="search" aria-label="Search jobs" placeholder="Search jobs…"
            value={query} onChange={(e) => setQuery(e.target.value)} /></label>
          <Link className="btn btn-outline" to="/jobs/queue">Job queue</Link>
          <Link className="btn btn-primary" to="/jobs/new">+ New job</Link>
        </div>
      </div>
      <div className="filterbar jobs-filters" aria-label="Filter by status">
        {filters.map((name) => (
          <button key={name} className={`chip sm${filter === name ? ' on' : ''}`}
            aria-pressed={filter === name} onClick={() => setFilter(name)}>
            {name[0].toUpperCase() + name.slice(1)}
          </button>
        ))}
      </div>
      {error && <Alert>{error} <button className="btn-link" onClick={reload}>Retry</button></Alert>}
      <div className="panel table-wrap">
        {!data && loading && <Loading />}
        {data && !visible.length && (jobs.length
          ? <Empty title="No matching jobs">Try another name or status.</Empty>
          : <Empty title="No jobs yet">Choose an active GPU rental and a Drive workspace to start training.</Empty>)}
        {visible.length > 0 && (
          <table className="table stack-table jobs-table">
            <thead><tr><th>Job</th><th>Node</th><th>Status</th><th>Duration</th><th>Finished</th><th /></tr></thead>
            <tbody>{visible.map((job) => {
              const seconds = job.status === 'running' && job.started_at
                ? Math.max(0, (Date.now() - toDate(job.started_at)) / 1000) : job.duration_seconds
              return (
                <tr key={job.id}>
                  <td className="t-main"><Link to={`/jobs/${job.id}`}>{job.name}</Link></td>
                  <td className="muted" data-label="Node">{job.node_gpu_model || '—'}</td>
                  <td data-label="Status">{job.stop_requested ? <span className="badge busy">Stopping</span> : <StatusBadge status={job.status} />}</td>
                  <td className="num" data-label="Duration">{job.started_at ? duration(seconds) : '—'}</td>
                  <td className="muted" data-label="Finished">{dateTime(job.finished_at)}</td>
                  <td><Link className="btn btn-outline btn-sm" to={job.status === 'queued' ? '/jobs/queue?rental_id=' + job.rental_id : `/jobs/${job.id}`}>
                    {job.status === 'draft' ? 'Review' : job.status === 'queued' ? 'View queue' : job.status === 'running' ? 'Open studio' : 'Results'}
                  </Link></td>
                </tr>
              )
            })}</tbody>
          </table>
        )}
      </div>
    </>
  )
}
