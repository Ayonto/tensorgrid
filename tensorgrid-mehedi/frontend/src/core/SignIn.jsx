import { useEffect, useRef, useState } from 'react'
import { Navigate, useLocation, useNavigate } from 'react-router-dom'
import { api } from './api'
import { useAuth } from './auth'
import { Alert, Avatar, Loading } from './ui'
import brandMark from '../../assets/tensorgrid-mark-white.svg'

// Google Identity Services: loads Google's script and renders the official button.
function loadGoogleScript() {
  if (window.google?.accounts?.id) return Promise.resolve()
  return new Promise((resolve, reject) => {
    const s = document.createElement('script')
    s.src = 'https://accounts.google.com/gsi/client'
    s.async = true
    s.onload = resolve
    s.onerror = () => reject(new Error('Could not load Google sign-in. Check your internet connection.'))
    document.head.appendChild(s)
  })
}

function GoogleButton({ clientId, onCredential, onError }) {
  const ref = useRef(null)
  const handlers = useRef({ onCredential, onError })
  handlers.current = { onCredential, onError }
  useEffect(() => {
    let alive = true
    loadGoogleScript().then(() => {
      if (!alive || !ref.current) return
      window.google.accounts.id.initialize({
        client_id: clientId,
        callback: (r) => handlers.current.onCredential(r.credential),
      })
      window.google.accounts.id.renderButton(ref.current, {
        theme: 'outline', size: 'large', text: 'continue_with', shape: 'rectangular', width: 316,
      })
    }).catch((e) => handlers.current.onError(e.message))
    return () => { alive = false }
  }, [clientId])
  return <div ref={ref} style={{ display: 'flex', justifyContent: 'center', minHeight: 44 }} />
}

function DevSignIn({ onPick, busy }) {
  const [users, setUsers] = useState(null)
  useEffect(() => { api('/auth/dev-users').then(setUsers).catch(() => setUsers([])) }, [])
  if (!users) return <Loading />
  return (
    <div className="card stack" style={{ textAlign: 'left', gap: 10 }}>
      <div>
        <div className="section-title" style={{ marginBottom: 4 }}>Developer sign-in</div>
        <p className="help" style={{ margin: 0 }}>Local development only (DEV_LOGIN=true). Pick a seeded account.</p>
      </div>
      {users.map((u) => (
        <button key={u.id} className="dev-user" disabled={busy} onClick={() => onPick(u.id)}>
          <Avatar user={u} className="avatar-sm a2" />
          <span style={{ flex: 1, minWidth: 0 }}>
            <b style={{ fontSize: 13 }}>{u.full_name}</b>
            <span className="help" style={{ display: 'block', margin: 0 }}>{u.email}</span>
          </span>
          <span className="row gap-sm">
            {u.is_admin && <span className="badge accent">Admin</span>}
            {u.is_host && <span className="badge info">Host</span>}
            {u.status !== 'active' && <span className="badge">{u.status.replace('_', ' ')}</span>}
          </span>
        </button>
      ))}
    </div>
  )
}

export default function SignIn() {
  const { user, signIn, notice, setNotice } = useAuth()
  const [config, setConfig] = useState(null)
  const [error, setError] = useState(null)
  const [busy, setBusy] = useState(false)
  const navigate = useNavigate()
  const location = useLocation()

  useEffect(() => {
    api('/auth/config').then(setConfig).catch((e) => setError(e.message))
  }, [])

  const finish = async (call) => {
    setBusy(true)
    setError(null)
    setNotice(null)
    try {
      signIn(await call())
      navigate(location.state?.from || '/', { replace: true })
    } catch (e) {
      setError(e.message)
    } finally {
      setBusy(false)
    }
  }
  const onCredential = (credential) => finish(() => api('/auth/google', { method: 'POST', body: { credential } }))
  const onDev = (userId) => finish(() => api('/auth/dev-login', { method: 'POST', body: { user_id: userId } }))

  if (user) return <Navigate to="/" replace />

  return (
    <div className="auth-page">
      <div style={{ width: 380, maxWidth: '100%', textAlign: 'center' }}>
        <div className="auth-logo"><img src={brandMark} width="32" alt="" /></div>
        <h1 style={{ fontSize: 24 }}>Welcome to TensorGrid</h1>
        <p className="muted" style={{ margin: '8px 0 26px' }}>Rent affordable GPU compute, or earn from your idle GPU.</p>
        <Alert kind="warn">{notice}</Alert>
        <Alert>{error}</Alert>
        {!config && !error && <Loading />}
        {config && (
          <div className="stack">
            <div className="card pad-lg stack">
              {config.google_client_id
                ? <GoogleButton clientId={config.google_client_id} onCredential={onCredential} onError={setError} />
                : <div className="empty-note" style={{ display: 'block' }}>
                    Google sign-in is not configured yet. Set <span className="mono">GOOGLE_CLIENT_ID</span> in
                    {' '}<span className="mono">backend/.env</span> and restart the backend.
                  </div>}
              {busy && <Loading label="Signing in…" />}
              <div className="empty-note" style={{ justifyContent: 'center' }}>
                New here? You start as a Researcher — no approval needed.
              </div>
            </div>
            {config.dev_login && <DevSignIn onPick={onDev} busy={busy} />}
          </div>
        )}
        <p className="help" style={{ marginTop: 18 }}>By continuing you agree to the Terms &amp; Privacy Policy.</p>
      </div>
    </div>
  )
}
