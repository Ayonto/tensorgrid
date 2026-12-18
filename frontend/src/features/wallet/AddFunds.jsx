import { useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../../core/api'
import { bdt } from '../../core/format'
import { Alert, Loading } from '../../core/ui'
import { useFetch } from '../../core/useFetch'

export default function AddFunds() {
  const { data: wallet, error, reload } = useFetch('/wallet')
  const [amount, setAmount] = useState('2000')
  const [busy, setBusy] = useState(false)
  const [problem, setProblem] = useState('')
  const valid = /^\d+(\.\d{1,2})?$/.test(amount) && Number(amount) >= 10 && Number(amount) <= 500000

  const pay = async event => {
    event.preventDefault()
    if (!valid || busy || !wallet?.sandbox_configured) return
    setBusy(true)
    setProblem('')
    try {
      const result = await api('/wallet/add-funds', { method: 'POST', body: { amount } })
      window.location.assign(result.checkout_url)
    } catch (e) {
      setProblem(e.message)
      setBusy(false)
    }
  }

  return <div className="finance">
    <div className="breadcrumb"><Link to="/wallet"><b>Wallet</b></Link> / Add funds</div>
    <div className="page-head"><div><h1>Add funds</h1><p>Top up your BDT wallet to rent compute</p></div></div>
    {error && <Alert>{error} <button className="btn-link" onClick={reload}>Retry</button></Alert>}
    {!wallet ? !error && <Loading /> : <form className="finance-grid" onSubmit={pay}>
      <section className="card">
        <div className="field">
          <label htmlFor="amount">Amount (BDT)</label>
          <div className="input-group">
            <span className="prefix">৳</span>
            <input id="amount" type="number" inputMode="decimal" min="10" max="500000" step="0.01"
              value={amount} onChange={e => setAmount(e.target.value)} disabled={busy} required />
          </div>
          {!valid && <div className="err">Enter ৳10 to ৳500,000 with up to two decimal places.</div>}
        </div>
        <div className="filterbar amount-options" role="group" aria-label="Suggested amounts">
          {[500, 1000, 2000, 5000].map(n => <button key={n} type="button" disabled={busy}
            className={'chip sm' + (Number(amount) === n ? ' on' : '')} aria-pressed={Number(amount) === n}
            onClick={() => setAmount(String(n))}>{bdt(n)}</button>)}
        </div>
        <h2 className="section-title">Payment method</h2>
        <div className="card between payment-method">
          <div className="filterbar"><span className="badge accent">shurjoPay</span>Cards · Mobile banking · Net banking</div>
          <svg width="20" height="20" viewBox="0 0 20 20" aria-label="Selected" role="img">
            <circle cx="10" cy="10" r="9" fill="var(--accent)" />
            <path d="m5.5 10 3 3 6-6" fill="none" stroke="white" strokeWidth="1.8" strokeLinecap="round" />
          </svg>
        </div>
        <div className="empty-note"><span className="badge busy">Test mode</span>Sandbox payment only. No real money is charged.</div>
        <details className="wallet-test-card">
          <summary>Test card for the next screen</summary>
          <p>Use <b className="num">4111 1111 1111 1111</b> · 12 / 2030 · CVV 123</p>
          <p>Enter TensorGrid Sandbox as the card owner and select <strong>Success</strong>. Never enter real payment details.</p>
        </details>
      </section>
      <aside className="card stack finance-summary">
        <h2 className="section-title">Summary</h2>
        <div className="between"><span className="muted">Top-up amount</span><b className="num">{valid ? bdt(amount) : '—'}</b></div>
        <div className="between"><span className="muted">Gateway fee (test)</span><b className="num">{bdt(0)}</b></div>
        <div className="divider" />
        <div className="between total" aria-live="polite"><span>New balance</span>
          <b className="num">{valid ? bdt(wallet.balance + Number(amount)) : '—'}</b>
        </div>
        {!wallet.sandbox_configured && <Alert kind="warn">Checkout is unavailable. Check the sandbox settings in backend/.env.</Alert>}
        <Alert>{problem}</Alert>
        <button type="submit" className="btn btn-block btn-primary btn-lg" disabled={!valid || busy || !wallet.sandbox_configured}>
          {busy ? 'Opening checkout…' : 'Proceed to shurjoPay'}
        </button>
        <p className="help center-note">You'll return to your wallet after checkout. We verify the payment before adding credit.</p>
      </aside>
    </form>}
  </div>
}
