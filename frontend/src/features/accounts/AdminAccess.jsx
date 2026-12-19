import { useEffect, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { api } from '../../core/api'
import { useAuth } from '../../core/auth'
import { timeAgo } from '../../core/format'
import { Alert, Avatar, Confirm, Empty, Loading, StatusBadge } from '../../core/ui'
import { useFetch } from '../../core/useFetch'

// ───────────────────────── Host requests ─────────────────────────
function HostRequests({ onChange }) {
  const [query, setQuery] = useState('')
  const [identity, setIdentity] = useState(null)
  const [status, setStatus] = useState('pending')
  const { data, error, loading, reload } = useFetch(`/admin/host-requests?status=${status}`)
  const [rejecting, setRejecting] = useState(null)
  const [reason, setReason] = useState('')
  const [busy, setBusy] = useState(false)
  const [msg, setMsg] = useState(null)
  const [err, setErr] = useState(null)

  const act = async (fn, okMsg) => {
    setBusy(true)
    setErr(null)
    try {
      await fn()
      setMsg(okMsg)
      reload()
      onChange()
    } catch (e) {
      setErr(e.message)
    } finally {
      setBusy(false)
      setRejecting(null)
      setReason('')
    }
  }

  return (
    <>
      <div className="filterbar" style={{ marginBottom: 14 }}>
        <label className="search"><input placeholder="Applicant, user ID or phone" value={query}
          onChange={e => setQuery(e.target.value)} /></label>
        {['pending', 'approved', 'rejected', 'all'].map((s) => (
          <button key={s} className={`chip sm${status === s ? ' on' : ''}`} onClick={() => { setIdentity(null); setStatus(s) }}>
            {s[0].toUpperCase() + s.slice(1)}
          </button>
        ))}
      </div>
      <Alert kind="ok" onClose={() => setMsg(null)}>{msg}</Alert>
      <Alert onClose={() => setErr(null)}>{err || error}</Alert>
      {loading && !data && <Loading />}
      {data && data.length === 0 && <div className="card"><Empty title={`No ${status === 'all' ? '' : status} host requests`} /></div>}
      <div className="grid cols-2">
        {data?.filter(r => [r.legal_name, r.phone, r.user_id].join(' ').toLowerCase()
          .includes(query.trim().toLowerCase())).map((r) => (
          <div key={r.id} className="card stack">
            <div className="between">
              <div><b>{r.legal_name}</b><div className="help" style={{ margin: 0 }}>User #{r.user_id} · submitted {timeAgo(r.submitted_at)}</div></div>
              <StatusBadge status={r.status} />
            </div>
            <div className="grid cols-2" style={{ gap: 10 }}>
              <div className="spec"><span className="k">National ID</span><span className="mono">{identity?.id === r.id && r.status === 'pending' ? identity.value : r.national_id_masked}</span>
                {r.status === 'pending' && <button className="btn-link" disabled={busy} onClick={async () => {
                  if (identity?.id === r.id) return setIdentity(null)
                  setBusy(true)
                  try {
                    const result = await api('/admin/host-requests/' + r.id + '/identity', { method: 'POST' })
                    setIdentity({ id: r.id, value: result.national_id })
                  } catch (e) { setErr(e.message) } finally { setBusy(false) }
                }}>{identity?.id === r.id ? 'Hide' : 'Reveal ID (logged)'}</button>}</div>
              <div className="spec"><span className="k">Phone</span><span>{r.phone || '—'}</span></div>
              <div className="spec span-2"><span className="k">Home address</span><span>{r.home_address || '—'}</span></div>
              <div className="spec span-2"><span className="k">Payout</span><span>{r.payout_method} · <span className="mono">{r.payout_account}</span></span></div>
            </div>
            {r.reject_reason && <div className="empty-note">Rejected: {r.reject_reason}</div>}
            {r.status === 'pending' && (
              <div className="row gap-sm">
                <button className="btn btn-primary btn-sm" disabled={busy}
                  onClick={() => act(() => api(`/admin/host-requests/${r.id}/approve`, { method: 'POST' }),
                    `${r.legal_name} is now a host.`)}>Approve</button>
                <button className="btn btn-outline btn-sm" disabled={busy} onClick={() => setRejecting(r)}>Reject</button>
              </div>
            )}
          </div>
        ))}
      </div>
      {rejecting && (
        <Confirm title={`Reject ${rejecting.legal_name}'s request?`} confirmLabel="Reject request" danger busy={busy}
          onCancel={() => setRejecting(null)}
          onConfirm={() => reason.trim()
            ? act(() => api(`/admin/host-requests/${rejecting.id}/reject`, { method: 'POST', body: { reason: reason.trim() } }),
              'Request rejected.')
            : setErr('Give a reason so the applicant knows what to fix.')}>
          <p>The applicant sees this reason and can apply again.</p>
          <textarea className="input" rows={3} value={reason} onChange={(e) => setReason(e.target.value)}
            placeholder="e.g. NID photo is unreadable" aria-label="Reason for rejection" autoFocus />
        </Confirm>
      )}
    </>
  )
}

// ───────────────────────── Users ─────────────────────────
function Users({ version }) {
  const [q, setQ] = useState('')
  const [query, setQuery] = useState('')
  const [cap, setCap] = useState('')
  useEffect(() => {
    const t = setTimeout(() => setQuery(q.trim()), 300)
    return () => clearTimeout(t)
  }, [q])
  const params = new URLSearchParams()
  if (query) params.set('q', query)
  if (cap) params.set('capability', cap)
  const { data, error, loading, reload } = useFetch(`/admin/users?${params}&v=${version}`)
  const { actionsFor, feedback } = useUserActions(reload)

  return (
    <>
      <div className="filterbar" style={{ marginBottom: 14 }}>
        <label className="search"><input type="search" aria-label="Search users" placeholder="Name or email…" value={q} onChange={(e) => setQ(e.target.value)} /></label>
        {[['', 'All'], ['researchers', 'Researchers'], ['hosts', 'Hosts'], ['pending', 'Host review'], ['admins', 'Admins'], ['suspended', 'Suspended'], ['deactivated', 'Deactivated']].map(([v, l]) => (
          <button key={v} className={`chip sm${cap === v ? ' on' : ''}`} onClick={() => setCap(v)}>{l}</button>
        ))}
      </div>
      {feedback}
      <Alert>{error}</Alert>
      <div className="panel">
        {loading && !data && <Loading />}
        {data && data.length === 0 && <Empty title="No users match" />}
        {data?.length > 0 && (
          <div className="table-wrap">
            <table className="table stack-table">
              <thead><tr><th>User</th><th>Capabilities</th><th>State</th><th /></tr></thead>
              <tbody>
                {data.map((u) => (
                  <tr key={u.id}>
                    <td className="row-title">
                      <div className="row gap-sm" style={{ alignItems: 'center', flexWrap: 'nowrap' }}>
                        <Avatar user={u} className="avatar-sm a2" />
                        <div><Link className="btn-link" to={'/admin/users/' + u.id}>{u.full_name}</Link><div className="help" style={{ margin: 0 }}>{u.email}</div></div>
                      </div>
                    </td>
                    <td data-label="Capabilities"><span className="row gap-sm wrap">
                      <span className="badge accent">Researcher</span>
                      {u.is_host && <span className="badge info">Host</span>}
                      {u.is_admin && <span className="badge ok">Admin</span>}
                    </span></td>
                    <td data-label="State"><StatusBadge status={u.status} /></td>
                    <td className="row-actions">{actionsFor(u)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

    </>
  )
}

export default function AdminAccess() {
  const [params, setParams] = useSearchParams()
  const tab = params.get('tab') === 'users' ? 'users' : 'requests'
  const [version, setVersion] = useState(0)          // refresh the user list after an approval
  return (
    <>
      <div className="page-head"><div><h1>Users</h1>
        <p>Review host verification requests and manage capabilities and account state. Only administrators can do this.</p></div></div>
      <div className="tabs" style={{ marginBottom: 20 }} role="tablist">
        <button role="tab" aria-selected={tab === 'requests'} className={tab === 'requests' ? 'active' : ''}
          onClick={() => setParams({ tab: 'requests' })}>Host requests</button>
        <button role="tab" aria-selected={tab === 'users'} className={tab === 'users' ? 'active' : ''}
          onClick={() => setParams({ tab: 'users' })}>Users</button>
      </div>
      {tab === 'requests' ? <HostRequests onChange={() => setVersion((v) => v + 1)} /> : <Users version={version} />}
    </>
  )
}

export function useUserActions(reload) {
  const { user: me } = useAuth()
  const [confirm, setConfirm] = useState(null)       // { title, text, label, danger, run }
  const [busy, setBusy] = useState(false)
  const [msg, setMsg] = useState(null)
  const [err, setErr] = useState(null)

  const run = async () => {
    setBusy(true)
    setErr(null)
    try {
      await confirm.run()
      setMsg(confirm.done)
      reload()
    } catch (e) {
      setErr(e.message)
    } finally {
      setBusy(false)
      setConfirm(null)
    }
  }
  const caps = (u, body, done) => ({ run: () => api(`/admin/users/${u.id}/capabilities`, { method: 'PUT', body }), done })
  const state = (u, action, done) => ({ run: () => api(`/admin/users/${u.id}/${action}`, { method: 'POST' }), done })

  const actionsFor = (u) => {
    if (u.id === me.id) return [<span key="you" className="faint">You</span>]
    const out = []
    out.push(u.is_host
      ? ['Remove host', { title: `Remove host capability from ${u.full_name}?`, text: 'Their nodes stay listed but they can no longer manage them until host is granted again.', label: 'Remove host', danger: true, ...caps(u, { is_host: false }, 'Host capability removed.') }]
      : ['Grant host', { title: `Grant host capability to ${u.full_name}?`, text: 'Normally this happens by approving a verified host request.', label: 'Grant host', ...caps(u, { is_host: true }, 'Host capability granted.') }])
    out.push(u.is_admin
      ? ['Remove admin', { title: `Remove admin from ${u.full_name}?`, text: 'They lose access to administration immediately.', label: 'Remove admin', danger: true, ...caps(u, { is_admin: false }, 'Admin removed.') }]
      : ['Make admin', { title: `Make ${u.full_name} an administrator?`, text: 'Admins can change any account\'s capabilities and state.', label: 'Make admin', ...caps(u, { is_admin: true }, 'Admin granted.') }])
    if (u.status === 'suspended' || u.status === 'deactivated') {
      out.push(['Reactivate', { title: `Reactivate ${u.full_name}?`, text: 'They can sign in again.', label: 'Reactivate', ...state(u, 'activate', 'Account reactivated.') }])
    } else {
      out.push(['Suspend', { title: `Suspend ${u.full_name}?`, text: 'They are signed out everywhere and every action is refused until reactivated.', label: 'Suspend', danger: true, ...state(u, 'suspend', 'Account suspended.') }])
      out.push(['Deactivate', { title: `Deactivate ${u.full_name}?`, text: 'Closes the account and signs them out everywhere. History is kept.', label: 'Deactivate', danger: true, ...state(u, 'deactivate', 'Account deactivated.') }])
    }
    return out.map(([label, c]) => (
      <button key={label} className="btn btn-ghost btn-sm" onClick={() => setConfirm(c)}>{label}</button>
    ))
  }

  const feedback = <>
    <Alert kind="ok" onClose={() => setMsg(null)}>{msg}</Alert>
    <Alert onClose={() => setErr(null)}>{err}</Alert>
      {confirm && (
        <Confirm title={confirm.title} confirmLabel={confirm.label} danger={confirm.danger} busy={busy}
          onConfirm={run} onCancel={() => setConfirm(null)}><p>{confirm.text}</p></Confirm>
      )}
  </>
  return { actionsFor, feedback }
}
