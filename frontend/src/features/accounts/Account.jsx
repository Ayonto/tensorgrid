import { useEffect, useState } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import { api } from '../../core/api'
import { useAuth } from '../../core/auth'
import { bdt, dateTime, monthYear, timeAgo } from '../../core/format'
import { Alert, Avatar, Confirm, Loading, StatusBadge, Switch } from '../../core/ui'
import { useFetch } from '../../core/useFetch'

import { Reports } from './Monitoring'

const TABS = [['profile', 'Profile'], ['security', 'Security'], ['capabilities', 'Capabilities'], ['reports', 'Complaints']]
const GOOGLE_DOT = { width: 22, height: 22, borderRadius: '50%', flex: 'none',
  background: 'conic-gradient(#ea4335 0 25%,#fbbc05 25% 50%,#34a853 50% 75%,#4285f4 75%)' }

function CapabilityBadges({ me }) {
  return (
    <span className="row gap-sm wrap">
      {me.is_researcher && <span className="badge accent">Researcher</span>}
      {me.is_host && <span className="badge info">Host</span>}
      {me.is_admin && <span className="badge ok">Admin</span>}
    </span>
  )
}

// ───────────────────────── Profile ─────────────────────────
function Profile({ me, onSaved }) {
  const [v, setV] = useState({ full_name: me.full_name || '', phone: me.phone || '', home_address: me.home_address || '' })
  const [msg, setMsg] = useState(null)
  const [err, setErr] = useState(null)
  const [saving, setSaving] = useState(false)
  const set = (k) => (e) => setV((s) => ({ ...s, [k]: e.target.value }))

  const save = async (e) => {
    e.preventDefault()
    setSaving(true)
    setErr(null)
    setMsg(null)
    try {
      const updated = await api('/accounts/me', {
        method: 'PUT',
        body: { full_name: v.full_name.trim(), phone: v.phone.trim() || null, home_address: v.home_address.trim() || null },
      })
      onSaved(updated)
      setMsg('Profile saved.')
    } catch (e2) {
      setErr(e2.message)
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="grid cols-3">
      <form className="card span-2 stack" onSubmit={save}>
        <div className="section-title">Profile</div>
        <Alert kind="ok" onClose={() => setMsg(null)}>{msg}</Alert>
        <Alert onClose={() => setErr(null)}>{err}</Alert>
        <div className="row" style={{ alignItems: 'center', gap: 16 }}>
          <Avatar user={me} size={64} />
          <p className="help" style={{ margin: 0 }}>{me.google_linked ? 'Photo synced from your Google account.' : 'Sign in with Google to sync your photo.'}</p>
        </div>
        <div className="grid cols-2">
          <div className="field"><label htmlFor="pf-name">Full name</label>
            <input id="pf-name" className="input" value={v.full_name} onChange={set('full_name')} required minLength={2} maxLength={150} /></div>
          <div className="field"><label htmlFor="pf-email">Email</label>
            <input id="pf-email" className="input" value={me.email} readOnly style={{ background: 'var(--surface-2)', color: 'var(--muted)' }} /></div>
          <div className="field"><label htmlFor="pf-phone">Phone</label>
            <input id="pf-phone" className="input" value={v.phone} onChange={set('phone')} placeholder="01712345678" maxLength={30} /></div>
          <div className="field"><label htmlFor="pf-addr">Home address</label>
            <input id="pf-addr" className="input" value={v.home_address} onChange={set('home_address')} maxLength={300} /></div>
        </div>
        <div><button className="btn btn-primary" disabled={saving}>{saving ? 'Saving…' : 'Save changes'}</button></div>
      </form>
      <div className="card stack" style={{ alignSelf: 'start' }}>
        <div className="section-title">Account status</div>
        <div className="between"><span className="muted">State</span><StatusBadge status={me.status} /></div>
        <div className="between"><span className="muted">Member since</span><b>{monthYear(me.created_at)}</b></div>
        <div className="between"><span className="muted">Capabilities</span><CapabilityBadges me={me} /></div>
        {me.wallet_balance != null && (
          <>
            <div className="divider" style={{ margin: 0 }} />
            <div className="between"><span className="muted">Wallet</span><b className="num">{bdt(me.wallet_balance)}</b></div>
            <p className="help" style={{ margin: 0 }}>One wallet is shared across all your capabilities.</p>
          </>
        )}
      </div>
    </div>
  )
}

// ───────────────────────── Security ─────────────────────────
function device(ua = '') {
  const browser = /Edg\//.test(ua) ? 'Edge' : /OPR\//.test(ua) ? 'Opera' : /Chrome\//.test(ua) ? 'Chrome'
    : /Firefox\//.test(ua) ? 'Firefox' : /Safari\//.test(ua) ? 'Safari' : /python|httpx|curl|Postman/i.test(ua) ? 'API client' : 'Browser'
  const os = /Windows/.test(ua) ? 'Windows' : /Android/.test(ua) ? 'Android' : /iPhone|iPad/.test(ua) ? 'iOS'
    : /Mac OS X/.test(ua) ? 'macOS' : /Linux/.test(ua) ? 'Linux' : ''
  return os ? `${browser} · ${os}` : browser
}

function Security({ me }) {
  const { signOut } = useAuth()
  const navigate = useNavigate()
  const { data: sessions, error, loading, reload } = useFetch('/accounts/sessions')
  const [err, setErr] = useState(null)
  const [confirm, setConfirm] = useState(false)
  const [busy, setBusy] = useState(false)

  const run = async (fn) => {
    setErr(null)
    try { await fn(); reload() } catch (e) { setErr(e.message) }
  }
  const deactivate = async () => {
    setBusy(true)
    try {
      await api('/accounts/me', { method: 'DELETE' })
      await signOut()
      navigate('/signin')
    } catch (e) {
      setErr(e.message)
      setBusy(false)
      setConfirm(false)
    }
  }

  return (
    <div className="grid cols-3">
      <div className="span-2 stack">
        <div className="card">
          <div className="section-title">Sign-in method</div>
          <div className="between wrap">
            <div className="row" style={{ alignItems: 'center', gap: 12, overflowWrap: 'anywhere' }}>
              <span style={GOOGLE_DOT} />
              <div><b>Google</b><div className="help" style={{ margin: 0 }}>{me.email}</div></div>
            </div>
            {me.google_linked ? <span className="badge ok"><span className="dot" />Connected</span>
              : <span className="badge">Not linked yet</span>}
          </div>
          <p className="help" style={{ marginTop: 12 }}>TensorGrid uses Google sign-in — there's no separate password here.
            Two-step verification is managed in your Google account.</p>
        </div>
        <div className="panel">
          <div className="panel-head">
            <h3>Active sessions</h3>
            <button className="btn btn-ghost btn-sm" style={{ marginLeft: 'auto' }}
              disabled={!sessions || sessions.length < 2}
              onClick={() => run(() => api('/accounts/sessions/revoke-others', { method: 'POST' }))}>
              Sign out of all others
            </button>
          </div>
          <Alert onClose={() => setErr(null)}>{err || error}</Alert>
          {loading && !sessions && <Loading />}
          {sessions && (
            <div className="table-wrap">
              <table className="table stack-table">
                <thead><tr><th>Device</th><th>Signed in</th><th>Last active</th><th /></tr></thead>
                <tbody>
                  {sessions.map((s) => (
                    <tr key={s.id}>
                      <td className="t-main row-title">
                        {device(s.user_agent)}
                        {s.is_current && <span className="badge accent" style={{ marginLeft: 6 }}>this device</span>}
                        {s.method === 'dev' && <span className="badge" style={{ marginLeft: 6 }}>developer sign-in</span>}
                        <div className="help" style={{ margin: 0 }}>{s.ip_address || ''}</div>
                      </td>
                      <td className="muted" data-label="Signed in">{dateTime(s.created_at)}</td>
                      <td className="muted" data-label="Last active">{s.is_current ? 'Now' : timeAgo(s.last_seen_at)}</td>
                      <td className="row-actions">
                        {!s.is_current && (
                          <button className="btn btn-ghost btn-sm"
                            onClick={() => run(() => api(`/accounts/sessions/${s.id}`, { method: 'DELETE' }))}>Sign out</button>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </div>
      <div className="card stack" style={{ alignSelf: 'start' }}>
        <div className="section-title">Danger zone</div>
        <p className="help" style={{ margin: 0 }}>Deactivating closes your account and signs you out everywhere. Your rental
          and wallet history is kept for billing records. Only an administrator can reactivate it.</p>
        <button className="btn btn-danger btn-block" onClick={() => setConfirm(true)}>Deactivate account</button>
      </div>
      {confirm && (
        <Confirm title="Deactivate your account?" confirmLabel="Deactivate" danger busy={busy}
          onConfirm={deactivate} onCancel={() => setConfirm(false)}>
          <p>You will be signed out on every device and won't be able to sign in again unless an administrator reactivates the account.</p>
        </Confirm>
      )}
    </div>
  )
}

// ───────────────────────── Capabilities ─────────────────────────
function Capabilities({ me }) {
  const { mode, setMode } = useAuth()
  const navigate = useNavigate()
  const { data: request, loading } = useFetch(me.is_host ? null : '/accounts/host-request')
  const pending = request?.status === 'pending'
  const rejected = request?.status === 'rejected'
  const switchTo = (m) => {
    setMode(m)
    navigate('/')
  }

  return (
    <div className="grid cols-2">
      <div className="card stack">
        <div className="between">
          <div className="row" style={{ alignItems: 'center', gap: 10 }}><span className="badge accent">Researcher</span><b>Enabled</b></div>
          <Switch on disabled label="Researcher capability" />
        </div>
        <p className="muted" style={{ fontSize: 13, margin: 0 }}>Rent GPUs, submit training jobs, and manage workspaces. Every account starts here.</p>
        {mode !== 'researcher' && <button className="btn btn-outline btn-sm" style={{ alignSelf: 'start' }} onClick={() => switchTo('researcher')}>Switch to Researcher mode</button>}
      </div>

      <div className="card stack">
        <div className="between">
          <div className="row" style={{ alignItems: 'center', gap: 10 }}>
            <span className={`badge ${me.is_host ? 'info' : ''}`}>Host</span>
            <b className={me.is_host ? '' : 'muted'}>{me.is_host ? 'Enabled' : pending ? 'Under review' : 'Not enabled'}</b>
          </div>
          <Switch on={me.is_host} disabled label="Host capability" />
        </div>
        <p className="muted" style={{ fontSize: 13, margin: 0 }}>List your own machine as a compute node and earn in BDT. Requires identity verification.</p>
        {me.is_host && mode !== 'host' && (
          <button className="btn btn-primary btn-sm" style={{ alignSelf: 'start' }} onClick={() => switchTo('host')}>Switch to Host mode</button>
        )}
        {!me.is_host && !loading && pending && (
          <div className="empty-note">Submitted {timeAgo(request.submitted_at)} — an administrator is reviewing it.</div>
        )}
        {!me.is_host && !loading && rejected && (
          <Alert kind="warn">Your last request was rejected{request.reject_reason ? `: ${request.reject_reason}` : '.'}</Alert>
        )}
        {!me.is_host && !loading && !pending && (
          <Link className="btn btn-primary btn-sm" style={{ alignSelf: 'start' }} to="/account/become-host">
            {rejected ? 'Apply again' : 'Become a host'}
          </Link>
        )}
      </div>

      {me.is_admin && (
        <div className="card stack">
          <div className="between">
            <div className="row" style={{ alignItems: 'center', gap: 10 }}><span className="badge ok">Admin</span><b>Enabled</b></div>
            <Switch on disabled label="Admin capability" />
          </div>
          <p className="muted" style={{ fontSize: 13, margin: 0 }}>Granted by another administrator. Review host requests and manage accounts.</p>
          {mode !== 'admin' && <button className="btn btn-outline btn-sm" style={{ alignSelf: 'start' }} onClick={() => switchTo('admin')}>Switch to Admin mode</button>}
        </div>
      )}

      <div className="card span-2 stack" style={{ background: 'var(--surface-2)' }}>
        <div className="section-title">How modes work</div>
        <p className="muted" style={{ fontSize: 13, margin: 0 }}>
          Switch the active view anytime from the top bar once you have more than one capability. Each mode shows its own
          dashboard and actions; capabilities are only ever granted or removed by an administrator.
        </p>
        <div className="empty-note">One identity · one shared wallet · data from each capability stays separated and private.</div>
      </div>
    </div>
  )
}

export default function Account() {
  const [params, setParams] = useSearchParams()
  const tab = TABS.some(([t]) => t === params.get('tab')) ? params.get('tab') : 'profile'
  const { setUser, refresh } = useAuth()
  const { data: me, error, loading, setData } = useFetch('/accounts/me')
  useEffect(() => { refresh() }, [refresh])     // pick up capability changes made by an admin

  const onSaved = (updated) => {
    setData(updated)
    setUser((u) => ({ ...u, full_name: updated.full_name }))
  }

  return (
    <>
      <div className="page-head"><div><h1>Account</h1><p>Your profile, security and capabilities</p></div></div>
      <div className="tabs" style={{ marginBottom: 20 }} role="tablist">
        {TABS.map(([id, label]) => (
          <button key={id} role="tab" aria-selected={tab === id} className={tab === id ? 'active' : ''}
            onClick={() => setParams({ tab: id })}>{label}</button>
        ))}
      </div>
      <Alert>{error}</Alert>
      {loading && !me && <Loading />}
      {me && tab === 'reports' && <Reports />}
      {me && tab === 'profile' && <Profile me={me} onSaved={onSaved} />}
      {me && tab === 'security' && <Security me={me} />}
      {me && tab === 'capabilities' && <Capabilities me={me} />}
    </>
  )
}
