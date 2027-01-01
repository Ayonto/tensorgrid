# Copy any form control (dropdown, radio, checkbox, date, slider, file)

[Index](../00%20INDEX.md) · Any feature · Frontend

One page with every common control and its state, error messages and a popup. Copy the part you need.

## frontend/src/features/formkit/index.jsx

### 1. Create this new file

**New file** `frontend/src/features/formkit/index.jsx`

```jsx
import FormKit from './FormKit'

export const routes = [
  { path: '/form-kit', element: <FormKit />, capability: 'researcher', nav: { label: 'Form kit', order: 90 } },
]
```

## frontend/src/features/formkit/FormKit.jsx

### 2. Create this new file

**New file** `frontend/src/features/formkit/FormKit.jsx`

```jsx
import { useState } from 'react'
import { Alert, Confirm, Switch } from '../../core/ui'

const START = { name: '', email: '', gpus: 1, size: 'medium', plan: 'hourly', tags: [], date: '', power: 50, notes: '', agree: false, alerts: true, file: null }

export default function FormKit() {
  const [f, setF] = useState(START)                     // all values of the form in one object
  const [errors, setErrors] = useState({})
  const [asking, setAsking] = useState(false)
  const [saved, setSaved] = useState(null)

  const put = (key, value) => setF((old) => ({ ...old, [key]: value }))
  const toggleTag = (tag) => put('tags', f.tags.includes(tag) ? f.tags.filter((t) => t !== tag) : [...f.tags, tag])

  const validate = () => {
    const e = {}
    if (f.name.trim().length < 3) e.name = 'Enter at least 3 letters.'
    if (!/^\S+@\S+\.\S+$/.test(f.email)) e.email = 'Enter a correct email address.'
    if (!Number.isInteger(Number(f.gpus)) || f.gpus < 1 || f.gpus > 8) e.gpus = 'Choose 1 to 8.'
    if (!f.date) e.date = 'Choose a date.'
    if (!f.agree) e.agree = 'You must agree first.'
    return e
  }
  const submit = (event) => {
    event.preventDefault()                               // stop the browser from reloading the page
    const e = validate()
    setErrors(e)
    setSaved(null)
    if (!Object.keys(e).length) setAsking(true)
  }

  return (
    <>
      <div className="page-head"><div><h1>Form kit</h1><p>Copy the control you need</p></div></div>
      <Alert kind="ok">{saved}</Alert>
      <form className="card stack" style={{ maxWidth: 560 }} onSubmit={submit} noValidate>

        <div className="field"><label htmlFor="fk-name">Text</label>
          <input id="fk-name" className="input" value={f.name} onChange={(e) => put('name', e.target.value)} />
          {errors.name && <div className="err-text" style={{ color: 'var(--danger-text)' }}>{errors.name}</div>}</div>

        <div className="field"><label htmlFor="fk-email">Email</label>
          <input id="fk-email" className="input" type="email" value={f.email} onChange={(e) => put('email', e.target.value)} />
          {errors.email && <div style={{ color: 'var(--danger-text)' }}>{errors.email}</div>}</div>

        <div className="field"><label htmlFor="fk-gpus">Number</label>
          <input id="fk-gpus" className="input" type="number" min="1" max="8" value={f.gpus} onChange={(e) => put('gpus', e.target.value)} />
          {errors.gpus && <div style={{ color: 'var(--danger-text)' }}>{errors.gpus}</div>}</div>

        <div className="field"><label htmlFor="fk-size">Dropdown</label>
          <select id="fk-size" className="select" value={f.size} onChange={(e) => put('size', e.target.value)}>
            {['small', 'medium', 'large'].map((s) => <option key={s} value={s}>{s}</option>)}
          </select></div>

        <div className="field"><label>Radio buttons</label>
          {['hourly', 'daily'].map((p) => (
            <label key={p} style={{ display: 'inline-block', marginRight: 16 }}>
              <input type="radio" name="plan" checked={f.plan === p} onChange={() => put('plan', p)} /> {p}</label>
          ))}</div>

        <div className="field"><label>Choose several</label>
          <div className="filterbar">{['vision', 'text', 'audio'].map((t) => (
            <button key={t} type="button" className={`chip sm${f.tags.includes(t) ? ' on' : ''}`} onClick={() => toggleTag(t)}>{t}</button>
          ))}</div></div>

        <div className="field"><label htmlFor="fk-date">Date</label>
          <input id="fk-date" className="input" type="date" value={f.date} onChange={(e) => put('date', e.target.value)} />
          {errors.date && <div style={{ color: 'var(--danger-text)' }}>{errors.date}</div>}</div>

        <div className="field"><label htmlFor="fk-power">Slider: {f.power}%</label>
          <input id="fk-power" type="range" min="0" max="100" value={f.power} onChange={(e) => put('power', Number(e.target.value))} /></div>

        <div className="field"><label htmlFor="fk-notes">Long text ({f.notes.length}/200)</label>
          <textarea id="fk-notes" className="input" rows={3} maxLength={200} value={f.notes} onChange={(e) => put('notes', e.target.value)} /></div>

        <div className="field"><label htmlFor="fk-file">File</label>
          <input id="fk-file" type="file" onChange={(e) => put('file', e.target.files[0] || null)} />
          {f.file && <small className="muted">{f.file.name}, {f.file.size} bytes</small>}</div>

        <div className="between"><span>On / off switch</span><Switch on={f.alerts} onChange={(v) => put('alerts', v)} label="Alerts" /></div>

        <label><input type="checkbox" checked={f.agree} onChange={(e) => put('agree', e.target.checked)} /> I agree
          {errors.agree && <div style={{ color: 'var(--danger-text)' }}>{errors.agree}</div>}</label>

        <div className="between">
          <button type="button" className="btn btn-ghost" onClick={() => { setF(START); setErrors({}) }}>Reset</button>
          <button className="btn btn-primary">Save</button>
        </div>
      </form>

      {asking && (
        <Confirm title="Save this form?" confirmLabel="Yes, save" onCancel={() => setAsking(false)}
          onConfirm={() => { setAsking(false); setSaved(`Saved ${f.name}.`) }}>
          <p>Here you would call <code>{"await api('/path', { method: 'POST', body: f })"}</code></p>
        </Confirm>
      )}
    </>
  )
}
```

## Check it

Open the tab "Form kit". Delete the folder `features/formkit` when you no longer need it.

## How to explain it

A "controlled input" has `value` from state and `onChange` that writes the state. React is always the owner of the value, so validation and reset are easy.

---

Search words: dropdown; radio button; checkbox; date picker; text area; slider; file upload; form; input; validation; submit form; multi select; color picker; popup; modal

<!-- made by _build/build.py, edits here are lost -->
