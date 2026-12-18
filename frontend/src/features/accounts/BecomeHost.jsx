import { useState } from 'react'
import { Link, Navigate, useNavigate } from 'react-router-dom'
import { api } from '../../core/api'
import { useAuth } from '../../core/auth'
import { Alert, Loading, Switch } from '../../core/ui'
import { useFetch } from '../../core/useFetch'

const PAYOUTS = ['bKash', 'Nagad', 'Bank transfer']

function validate(v) {
  const e = {}
  if (v.legal_name.trim().length < 2) e.legal_name = 'Enter your full legal name.'
  if (!/^(\d{10}|\d{13}|\d{17})$/.test(v.national_id.replace(/\s/g, ''))) e.national_id = 'NID must be 10, 13 or 17 digits.'
  if (!/^(\+?880|0)1[3-9]\d{8}$/.test(v.phone.replace(/[\s\-()]/g, ''))) e.phone = 'Enter a Bangladeshi mobile number, e.g. 01712345678.'
  if (v.home_address.trim().length < 5) e.home_address = 'Enter your home address.'
  if (v.payout_account.trim().length < 5) e.payout_account = 'Enter the account or wallet number.'
  if (!v.agree) e.agree = 'You must accept the Host Terms.'
  return e
}

export default function BecomeHost() {
  const { user, refresh } = useAuth()
  const navigate = useNavigate()
  const { data: me, loading } = useFetch('/accounts/me')
  const [v, setV] = useState(null)
  const [errors, setErrors] = useState({})
  const [err, setErr] = useState(null)
  const [saving, setSaving] = useState(false)

  if (user.is_host) return <Navigate to="/account?tab=capabilities" replace />
  if (loading || !me) return <Loading />
  const form = v || {
    legal_name: me.full_name || '', national_id: '', phone: me.phone || '', date_of_birth: '',
    home_address: me.home_address || '', payout_method: 'bKash', payout_account: '', agree: false,
  }
  const set = (k) => (e) => setV({ ...form, [k]: e?.target ? e.target.value : e })

  const submit = async (ev) => {
    ev.preventDefault()
    const e = validate(form)
    setErrors(e)
    setErr(null)
    if (Object.keys(e).length) return
    setSaving(true)
    try {
      const { agree, ...body } = form
      await api('/accounts/become-host', {
        method: 'POST',
        body: { ...body, national_id: body.national_id.replace(/\s/g, ''), date_of_birth: body.date_of_birth || null },
      })
      await refresh()
      navigate('/account?tab=capabilities', { replace: true })
    } catch (e2) {
      setErr(e2.message)
      setSaving(false)
    }
  }

  const F = ({ k, label, children }) => (
    <div className="field"><label htmlFor={`bh-${k}`}>{label}</label>{children}{errors[k] && <div className="err">{errors[k]}</div>}</div>
  )
  const input = (k, props = {}) => (
    <input id={`bh-${k}`} className={`input${errors[k] ? ' invalid' : ''}`} value={form[k]} onChange={set(k)} {...props} />
  )

  return (
    <form onSubmit={submit} noValidate>
      <div className="breadcrumb"><Link to="/account?tab=capabilities"><b>Account</b></Link> / Capabilities / Become a host</div>
      <div className="page-head"><div><h1>Become a host</h1>
        <p>Hosts run other people's code and receive payouts, so we verify your identity first.</p></div></div>
      <Alert onClose={() => setErr(null)}>{err}</Alert>
      <div className="grid cols-3">
        <div className="card span-2 stack">
          <div className="section-title">Identity</div>
          <div className="grid cols-2">
            {F({ k: 'legal_name', label: 'Full legal name', children: input('legal_name', { maxLength: 150 }) })}
            {F({ k: 'national_id', label: 'National ID (NID) number', children: input('national_id', { placeholder: '10, 13 or 17 digits', inputMode: 'numeric' }) })}
            {F({ k: 'phone', label: 'Phone number', children: input('phone', { placeholder: '01712345678' }) })}
            {F({ k: 'date_of_birth', label: 'Date of birth', children: input('date_of_birth', { type: 'date' }) })}
          </div>
          {F({ k: 'home_address', label: 'Home address', children: input('home_address', { maxLength: 300 }) })}
          <div className="divider" style={{ margin: 0 }} />
          <div className="section-title">Payout</div>
          <div className="grid cols-2">
            {F({ k: 'payout_method', label: 'Payout method', children: (
              <select id="bh-payout_method" className="select" value={form.payout_method} onChange={set('payout_method')}>
                {PAYOUTS.map((p) => <option key={p}>{p}</option>)}
              </select>) })}
            {F({ k: 'payout_account', label: 'Payout account number', children: input('payout_account', { placeholder: 'Account / wallet number', maxLength: 60 }) })}
          </div>
          <div>
            <div className="row gap-sm" style={{ fontSize: 13, alignItems: 'flex-start' }}>
              <Switch on={form.agree} onChange={set('agree')} label="Agree to Host Terms" />
              <span>I agree to the Host Terms, and confirm my machine is mine to rent out.</span>
            </div>
            {errors.agree && <div className="err" style={{ color: 'var(--danger)', fontSize: 12, marginTop: 6 }}>{errors.agree}</div>}
          </div>
        </div>
        <div className="card stack" style={{ alignSelf: 'start' }}>
          <div className="section-title">What happens next</div>
          <ul className="list-reset stack" style={{ gap: 10, fontSize: 13 }}>
            <li className="row gap-sm"><span className="badge">1</span><span>You submit this request.</span></li>
            <li className="row gap-sm"><span className="badge">2</span><span>An admin reviews your details.</span></li>
            <li className="row gap-sm"><span className="badge">3</span><span>Once approved, Host mode unlocks and you can register nodes.</span></li>
          </ul>
          <div className="empty-note">You stay a Researcher until an admin approves — nothing else changes meanwhile. Your NID is masked unless an administrator reveals it during review. Each reveal is logged.</div>
          <button className="btn btn-primary btn-block" disabled={saving}>{saving ? 'Submitting…' : 'Submit for review'}</button>
          <Link className="btn btn-ghost btn-block" to="/account?tab=capabilities">Cancel</Link>
        </div>
      </div>
    </form>
  )
}
