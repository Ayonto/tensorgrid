import { useUserActions } from './AdminAccess'
import { useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api } from '../../core/api'
import { useFetch } from '../../core/useFetch'
import { bdt, dateTime } from '../../core/format'
import { Alert, Empty, Loading, StatusBadge } from '../../core/ui'

function Table({ rows, columns }) {
  if (!rows.length) return <Empty title="No matching records" />
  return <div className="table-wrap"><table className="table stack-table">
    <thead><tr>{Object.keys(columns).map(title => <th key={title}>{title}</th>)}</tr></thead>
    <tbody>{rows.map(row => <tr key={row.id}>{Object.entries(columns).map(([title, render], index) =>
      <td key={title} data-label={index ? title : undefined} className={index ? undefined : 'row-title t-main'}>
        {render(row) ?? '—'}
      </td>)}</tr>)}</tbody>
  </table></div>
}

const person = (id, name) => <Link className="btn-link" to={'/admin/users/' + id}>{name} #{id}</Link>
const status = r => <StatusBadge status={r.status} />
const jobs = {
  Job: r => '#' + r.id + ' ' + r.name,
  Node: r => r.node_id ? '#' + r.node_id + ' ' + r.node_gpu_model : 'Unassigned',
  Status: status,
}

export function Overview() {
  const { data, error, reload } = useFetch('/admin/overview')
  const audit = useFetch('/admin/audit')
  if (!data) return error ? <Alert>{error}</Alert> : <Loading />
  const cards = [
    ['Users', data.total_users, 'access?tab=users'],
    ['Nodes', data.total_nodes, 'nodes', data.online_nodes + ' online'],
    ['Jobs', data.total_jobs, 'jobs', data.active_jobs + ' running'],
    ['Pending host requests', data.pending_host_requests, 'access'],
    ['Open complaints', data.open_complaints, 'complaints'],
  ]
  return <>
    <div className="page-head">
      <h1>Platform overview</h1>
      <div className="actions"><button className="btn btn-outline" onClick={() => { reload(); audit.reload() }}>Refresh</button></div>
    </div>
    <div className="grid summary-grid admin-stats">{cards.map(([label, count, path, note]) =>
      <Link className="kpi" key={label} to={'/admin/' + path}>
        <div className="label">{label}</div><div className="val">{count}</div>
        {note && <div className="delta muted">{note}</div>}
      </Link>)}</div>
    <section className="panel">
      <div className="panel-head"><h3>Recent admin activity</h3></div>
      <Alert>{audit.error}</Alert>
      {audit.data && <Table rows={audit.data} columns={{
        Time: r => dateTime(r.created_at), Admin: r => person(r.admin_id, 'Admin'),
        Action: r => r.action, Target: r => r.resource + ' #' + r.target_id,
      }} />}
    </section>
  </>
}

export function UserDetails() {
  const { id } = useParams()
  return <History key={id} id={id} />
}

function History({ id }) {
  const path = '/admin/users/' + id
  const { data, error, reload } = useFetch(path)
  const { actionsFor, feedback } = useUserActions(reload)
  const ledger = useFetch(path + '/transactions')
  if (!data) return error ? <Alert>{error}</Alert> : <Loading />
  return <>
    <div className="breadcrumb"><Link className="btn-link" to="/admin/access?tab=users">Users</Link> / #{id}</div>
    <div className="page-head">
      <div><h1>{data.user.full_name} <StatusBadge status={data.user.status} /></h1><p>{data.user.email}</p></div>
      <div className="actions">{actionsFor(data.user)}</div>
    </div>
    {feedback}
    <div className="grid cols-2 admin-stats">
      <div className="kpi"><div className="label">Available balance</div><div className="val">{bdt(data.wallet.balance)}</div></div>
      <div className="kpi"><div className="label">Reserved in escrow</div><div className="val">{bdt(data.wallet.reserved)}</div></div>
    </div>
    <section className="panel">
      <div className="panel-head"><h3>Jobs</h3></div>
      <Table rows={data.jobs} columns={jobs} />
    </section>
    <section className="panel ledger">
      <div className="panel-head"><h3>Transaction history</h3></div>
      <Alert>{ledger.error}</Alert>
      {ledger.loading && <Loading />}
      {ledger.data && <Table rows={ledger.data} columns={{
        ID: r => r.id, Time: r => dateTime(r.created_at), Type: r => r.type, Rental: r => r.rental_id,
        Amount: r => bdt(r.amount), Balance: r => bdt(r.balance_after), Status: status, Reference: r => r.reference,
      }} />}
    </section>
  </>
}

export function Monitor({ label }) {
  const reports = label === 'Complaints'
  const { data, error, reload } = useFetch('/admin/' + label.toLowerCase() + (reports ? '?status=all' : ''))
  const [filter, setFilter] = useState(reports ? 'open' : '')
  const [search, setSearch] = useState('')
  const [problem, setProblem] = useState('')
  const [busy, setBusy] = useState(false)
  async function resolve(id) {
    setBusy(true)
    setProblem('')
    try {
      await api('/admin/complaints/' + id + '/resolve', { method: 'POST' })
      await reload()
    } catch (e) { setProblem(e.message) } finally { setBusy(false) }
  }
  const rows = (data || []).filter(r => (!filter || filter === r.status) &&
    Object.values(r).join(' ').toLowerCase().includes(search.trim().toLowerCase()))
  const columns = label === 'Jobs' ? {
    ...jobs, Researcher: r => person(r.user_id, r.researcher), Host: r => r.host_name, Started: r => dateTime(r.started_at),
  } : {
    Node: r => '#' + r.id + ' ' + r.gpu_model, Host: r => person(r.host_id, r.host_name), Status: status,
    Hardware: r => <details><summary>{r.vram_gb} GB VRAM</summary>
      {r.cpu_model} ({r.cpu_cores} cores)<br />{r.system_ram_gb} GB RAM<br />{r.free_disk_gb ? r.free_disk_gb + ' GB free disk' : 'Free disk not set'}<br />
      Python {r.python_versions.join(', ')}</details>,
    'Hourly rate': r => bdt(r.hourly_rate), Sessions: r => r.sessions_count,
  }
  return <>
    <div className="page-head">
      <h1>{label}</h1>
      <div className="actions monitor-actions">
        <label className="search"><input type="search" aria-label={'Search ' + label.toLowerCase()}
          placeholder={'Search ' + label.toLowerCase()} value={search} onChange={e => setSearch(e.target.value)} /></label>
        <select className="select" aria-label="Status" value={filter} onChange={e => setFilter(e.target.value)}>
          <option value="">All statuses</option>
          {[...new Set([...(reports ? ['open', 'resolved'] : []), ...(data || []).map(r => r.status)])]
            .map(s => <option key={s} value={s}>{s[0].toUpperCase() + s.slice(1).replaceAll('_', ' ')}</option>)}
        </select>
        <button className="btn btn-outline" onClick={reload}>Refresh</button>
      </div>
    </div>
    <Alert>{error || problem}</Alert>
    {!data && !error && <Loading />}
    {data && (reports ? <Cases rows={rows} resolve={resolve} busy={busy} /> :
      <section className="panel"><Table columns={columns} rows={rows} /></section>)}
  </>
}

function Cases({ rows, resolve, busy }) {
  if (!rows.length) return <div className="panel"><Empty title="No matching complaints" /></div>
  return <div className="stack">{rows.map(r => <article className="panel complaint" key={r.id}>
    <div className="panel-head"><h3>#{r.id} {r.subject}</h3><div className="actions">{status(r)}</div></div>
    <div className="panel-body stack">
      <small className="muted">{r.type} · {dateTime(r.created_at)}
        {resolve && <> · {person(r.from_user_id, 'Reporter')}</>}
        {r.about_node_id && <> · Node #{r.about_node_id}</>}
        {r.about_user_id && <> · User #{r.about_user_id}</>}
      </small>
      {r.body && <div style={{ whiteSpace: 'pre-wrap' }}>{r.body}</div>}
      {r.resolved_at ? <small className="muted">Resolved {dateTime(r.resolved_at)}</small> :
        resolve && <div><button className="btn btn-primary btn-sm" disabled={busy} onClick={() => resolve(r.id)}>Mark resolved</button></div>}
    </div>
  </article>)}</div>
}

export function Reports() {
  const { data, error, reload } = useFetch('/complaints')
  const [busy, setBusy] = useState(false)
  const [problem, setProblem] = useState('')
  async function submit(e) {
    e.preventDefault()
    const form = e.currentTarget
    const body = Object.fromEntries(new FormData(form))
    for (const key of ['about_user_id', 'about_node_id']) body[key] = Number(body[key]) || null
    setBusy(true)
    setProblem('')
    try {
      await api('/complaints', { method: 'POST', body })
      form.reset()
      await reload()
    } catch (err) { setProblem(err.message) } finally { setBusy(false) }
  }
  return <div className="grid cols-2 complaint-layout">
    <form className="card" onSubmit={submit}>
      <h2 className="section-title">File a complaint</h2>
      <div className="field"><label htmlFor="case-type">Category</label>
        <select id="case-type" name="type" className="select">{['other', 'billing', 'host', 'specs', 'drive'].map(t =>
          <option key={t} value={t}>{t[0].toUpperCase() + t.slice(1)}</option>)}</select></div>
      <div className="field"><label htmlFor="case-subject">Subject</label>
        <input id="case-subject" className="input" name="subject" required maxLength={200} /></div>
      <div className="field"><label htmlFor="case-details">Details</label>
        <textarea id="case-details" className="input" name="body" rows={4} maxLength={10000} /></div>
      <div className="grid cols-2">
        <div className="field"><label htmlFor="case-user">User ID (optional)</label>
          <input id="case-user" name="about_user_id" className="input" type="number" min="1" /></div>
        <div className="field"><label htmlFor="case-node">Node ID (optional)</label>
          <input id="case-node" name="about_node_id" className="input" type="number" min="1" /></div>
      </div>
      <Alert>{problem || error}</Alert>
      <button disabled={busy} className="btn btn-primary">Submit complaint</button>
    </form>
    <section>
      <h2 className="section-title">My complaints</h2>
      {data && <Cases rows={data} />}
    </section>
  </div>
}
