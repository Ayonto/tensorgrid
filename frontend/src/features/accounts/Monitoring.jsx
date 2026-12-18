import { useUserActions } from './AdminAccess'
import { useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api } from '../../core/api'
import { useFetch } from '../../core/useFetch'
import { bdt, dateTime } from '../../core/format'
import { Alert, Empty, Loading, StatusBadge } from '../../core/ui'

function Table({ rows, columns }) {
  if (!rows.length) return <Empty title="No matching records" />
  return <div className="table-wrap"><table className="table">
    <thead><tr>{Object.keys(columns).map(title => <th key={title}>{title}</th>)}</tr></thead>
    <tbody>{rows.map(row => <tr key={row.id}>{Object.entries(columns).map(([title, render]) =>
      <td key={title}>{render(row) ?? '-'}</td>)}</tr>)}</tbody>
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
  return <div className="stack">
    <div className="page-head"><h1>Platform overview</h1>
      <button className="btn btn-outline" onClick={() => { reload(); audit.reload() }}>Refresh</button></div>
    <div className="grid cols-3">{cards.map(([label, count, path, note]) =>
      <Link className="card" key={label} to={'/admin/' + path}>
        <strong>{label}</strong><h2 className="num">{count}</h2><span className="muted">{note}</span>
      </Link>)}</div>
    <section className="card"><h2>Recent admin activity</h2>
      <Alert>{audit.error}</Alert>
      {audit.data && <Table rows={audit.data} columns={{
        Time: r => dateTime(r.created_at), Admin: r => person(r.admin_id, 'Admin'),
        Action: r => r.action, Target: r => r.resource + ' #' + r.target_id,
      }} />}
    </section>
  </div>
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
  return <div className="stack">
    <Link className="btn-link" to="/admin/access?tab=users">Back to user management</Link>
    <section className="card"><h1>{data.user.full_name} #{id}</h1>
      <p>{data.user.email} <StatusBadge status={data.user.status} /></p>
      <div className="row wrap">{actionsFor(data.user)}</div>
      {feedback}
      <strong>{bdt(data.wallet.balance)} available / {bdt(data.wallet.reserved)} reserved</strong>
    </section>
    <section className="card"><h2>Jobs</h2><Table rows={data.jobs} columns={jobs} /></section>
    <section className="card"><h2>Transaction history</h2>
      <Alert>{ledger.error}</Alert>
      {ledger.loading && <Loading />}
      {ledger.data && <Table rows={ledger.data} columns={{
        ID: r => r.id, Time: r => dateTime(r.created_at), Type: r => r.type, Rental: r => r.rental_id,
        Amount: r => bdt(r.amount), Balance: r => bdt(r.balance_after), Status: status, Reference: r => r.reference,
      }} />}
    </section>
  </div>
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
      {r.cpu_model} ({r.cpu_cores} cores)<br />{r.system_ram_gb} GB RAM<br />{r.storage}<br />
      Python {r.python_versions.join(', ')}</details>,
    'Hourly rate': r => bdt(r.hourly_rate), Sessions: r => r.sessions_count,
  }
  return <div className="stack">
    <div className="page-head"><h1>{label}</h1><button className="btn btn-outline" onClick={reload}>Refresh</button></div>
    <div className="filterbar">
      <label className="search"><input placeholder={'Search ' + label.toLowerCase()} value={search} onChange={e => setSearch(e.target.value)} /></label>
      <select aria-label="Status" value={filter} onChange={e => setFilter(e.target.value)}>
        <option value="">All statuses</option>
        {[...new Set([...(reports ? ['open', 'resolved'] : []), ...(data || []).map(r => r.status)])]
          .map(s => <option key={s}>{s}</option>)}
      </select>
    </div>
    <Alert>{error || problem}</Alert>
    {!data && !error && <Loading />}
    {data && (reports ? <Cases rows={rows} resolve={resolve} busy={busy} /> :
      <section className="card"><Table columns={columns} rows={rows} /></section>)}
  </div>
}

function Cases({ rows, resolve, busy }) {
  if (!rows.length) return <Empty title="No matching complaints" />
  return rows.map(r => <article className="card stack" key={r.id} style={{ overflowWrap: 'anywhere' }}>
    <div className="between"><strong>#{r.id} {r.subject}</strong>{status(r)}</div>
    <div>{r.type} / {dateTime(r.created_at)} {resolve && person(r.from_user_id, 'Reporter')}</div>
    {r.about_node_id && <span>Node #{r.about_node_id}</span>}
    {r.about_user_id && <span>Reported user #{r.about_user_id}</span>}
    <div style={{ whiteSpace: 'pre-wrap' }}>{r.body}</div>
    {r.resolved_at ? <small>Resolved {dateTime(r.resolved_at)}</small> :
      resolve && <button className="btn btn-primary" disabled={busy} onClick={() => resolve(r.id)}>Mark resolved</button>}
  </article>)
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
  return <div className="stack">
    <form className="card stack" onSubmit={submit}>
      <h2>File a complaint</h2>
      <label>Category<select name="type" className="input">{['other', 'billing', 'host', 'specs', 'drive'].map(t => <option key={t}>{t}</option>)}</select></label>
      <label>Subject<input className="input" name="subject" required maxLength={200} /></label>
      <label>Details<textarea className="input" name="body" rows={4} maxLength={10000} /></label>
      <div className="grid cols-2">
        <label>User ID (optional)<input name="about_user_id" className="input" type="number" min="1" /></label>
        <label>Node ID (optional)<input name="about_node_id" className="input" type="number" min="1" /></label>
      </div>
      <Alert>{problem || error}</Alert>
      <button disabled={busy} className="btn btn-primary">Submit complaint</button>
    </form>
    <h2>My complaints</h2>
    {data && <Cases rows={data} />}
  </div>
}
