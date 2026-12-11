// F4 · AI Based Resource Estimation — Member-1 (Md. Shakibul Islam)
import { useEffect, useState } from 'react'
import { api } from '../../core/api'
import { Alert, Switch } from '../../core/ui'

const ARCHS = [['transformer', 'Transformer'], ['cnn', 'CNN'], ['diffusion', 'Diffusion'], ['rnn', 'RNN / LSTM'], ['other', 'Other']]
const TASKS = [['training', 'Train from scratch'], ['fine_tuning', 'Full fine-tune'], ['lora', 'LoRA / adapters'], ['inference', 'Inference only']]
const PRECISIONS = ['fp32', 'fp16', 'bf16', 'int8', 'int4']
const OPTIMIZERS = [['adamw', 'AdamW'], ['adam', 'Adam'], ['sgd', 'SGD'], ['adafactor', 'Adafactor']]
const PRESETS = [
  { label: 'ResNet-50', model_name: 'ResNet-50', architecture: 'cnn', task: 'training', parameters_millions: 25.6, image_size: 224, batch_size: 64, precision: 'fp16' },
  { label: 'BERT-base', model_name: 'BERT-base', architecture: 'transformer', task: 'fine_tuning', parameters_millions: 110, sequence_length: 512, batch_size: 32, precision: 'fp16' },
  { label: 'Llama 3 8B · LoRA', model_name: 'Llama 3 8B', architecture: 'transformer', task: 'lora', parameters_millions: 8030, sequence_length: 2048, batch_size: 4, precision: 'bf16' },
  { label: 'Stable Diffusion 1.5', model_name: 'Stable Diffusion 1.5', architecture: 'diffusion', task: 'fine_tuning', parameters_millions: 860, image_size: 512, batch_size: 4, precision: 'fp16' },
]
const BLANK = {
  model_name: '', architecture: 'transformer', task: 'fine_tuning', parameters_millions: '', precision: 'bf16',
  batch_size: 8, sequence_length: 512, image_size: 224, optimizer: 'adamw', gradient_checkpointing: false, notes: '',
}
const PARTS = [['weights_gb', 'Model weights'], ['gradients_gb', 'Gradients'], ['optimizer_gb', 'Optimizer state'], ['activations_gb', 'Activations']]

const usesTokens = (a) => a === 'transformer' || a === 'rnn' || a === 'other'
const usesImages = (a) => a === 'cnn' || a === 'diffusion' || a === 'other'
const gb = (n) => `${Number(n).toLocaleString('en-US', { maximumFractionDigits: 1 })} GB`

function Select({ value, onChange, options, label }) {
  return (
    <select className="select" value={value} onChange={(e) => onChange(e.target.value)} aria-label={label}>
      {options.map(([v, l]) => <option key={v} value={v}>{l}</option>)}
    </select>
  )
}

function check(f) {
  const errs = {}
  const whole = (v, lo, hi) => Number.isInteger(Number(v)) && Number(v) >= lo && Number(v) <= hi
  if (f.model_name.trim().length < 2) errs.model_name = 'Enter the model name.'
  if (!(Number(f.parameters_millions) > 0) || Number(f.parameters_millions) > 2000000) errs.parameters_millions = 'Enter the size in millions of parameters (e.g. 110).'
  if (!whole(f.batch_size, 1, 4096)) errs.batch_size = 'Whole number from 1 to 4096.'
  if (f.architecture !== 'other' && usesTokens(f.architecture) && !whole(f.sequence_length, 1, 1000000)) errs.sequence_length = 'Tokens per sample, e.g. 512.'
  if (f.architecture !== 'other' && usesImages(f.architecture) && !whole(f.image_size, 8, 8192)) errs.image_size = 'Pixels per side, e.g. 224.'
  return errs
}

function payload(f) {
  const body = {
    model_name: f.model_name.trim(), architecture: f.architecture, task: f.task,
    parameters_millions: Number(f.parameters_millions), precision: f.precision, batch_size: Number(f.batch_size),
    optimizer: f.task === 'inference' ? 'none' : f.optimizer, gradient_checkpointing: f.gradient_checkpointing,
    notes: f.notes.trim() || null,
  }
  if (usesTokens(f.architecture) && f.sequence_length !== '') body.sequence_length = Number(f.sequence_length)
  if (usesImages(f.architecture) && f.image_size !== '') body.image_size = Number(f.image_size)
  return body
}

function Result({ r, onBack, onApply }) {
  const total = Math.max(r.vram_gb, 0.1)
  return (
    <>
      <div className="between" style={{ marginBottom: 14 }}>
        <span className="badge accent">Advisory estimate</span>
        <span className={`badge ${r.confidence === 'high' ? 'ok' : r.confidence === 'medium' ? 'info' : 'busy'}`}>
          {r.confidence} confidence
        </span>
      </div>
      <div className="grid cols-2" style={{ marginBottom: 16 }}>
        <div className="kpi"><div className="label">GPU VRAM</div><div className="val">{gb(r.vram_gb)}</div>
          <div className="delta muted">per GPU, at peak</div></div>
        <div className="kpi"><div className="label">System RAM</div><div className="val">{gb(r.system_ram_gb)}</div>
          <div className="delta muted">host memory</div></div>
      </div>
      <div className="section-title">Where the VRAM goes</div>
      <div className="stack" style={{ gap: 10, marginBottom: 16 }}>
        {PARTS.map(([k, label]) => (
          <div className="gauge" key={k}>
            <div className="between muted">{label} <b>{gb(r.breakdown[k])}</b></div>
            <div className="meter"><span style={{ width: `${Math.min(100, (100 * r.breakdown[k]) / total)}%` }} /></div>
          </div>
        ))}
      </div>
      {r.assumptions.length > 0 && (
        <>
          <div className="section-title">Assumptions</div>
          <ul className="estimate-notes">{r.assumptions.map((a) => <li key={a}>{a}</li>)}</ul>
        </>
      )}
      <p className="help" style={{ margin: '12px 0 0' }}>
        Actual memory use depends on your code, framework version and data. Leave some headroom.
      </p>
      <div className="actions">
        <button className="btn btn-ghost" onClick={onBack}>Change inputs</button>
        <button className="btn btn-primary" onClick={() => onApply(r.suggested_min_vram_gb)}>
          Show nodes with ≥ {r.suggested_min_vram_gb} GB VRAM
        </button>
      </div>
    </>
  )
}

export default function EstimateResources({ onClose, onApply }) {
  const [f, setF] = useState(BLANK)
  const [errs, setErrs] = useState({})
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState(null)
  const [result, setResult] = useState(null)
  const set = (k) => (v) => setF((s) => ({ ...s, [k]: v }))
  const input = (k) => (e) => set(k)(e.target.value)

  useEffect(() => {
    const esc = (e) => e.key === 'Escape' && !busy && onClose()
    window.addEventListener('keydown', esc)
    return () => window.removeEventListener('keydown', esc)
  }, [busy, onClose])

  const submit = async (e) => {
    e.preventDefault()
    const found = check(f)
    setErrs(found)
    if (Object.keys(found).length) return
    setBusy(true)
    setError(null)
    setResult(null)
    try {
      setResult(await api('/estimate', { method: 'POST', body: payload(f) }))
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  const field = (k, label, control, help) => (
    <div className="field">
      <label htmlFor={`est-${k}`}>{label}</label>
      {control}
      {errs[k] ? <div className="err">{errs[k]}</div> : help && <div className="help">{help}</div>}
    </div>
  )
  const num = (k, props = {}) => (
    <input id={`est-${k}`} className={`input${errs[k] ? ' invalid' : ''}`} type="number" value={f[k]} onChange={input(k)} {...props} />
  )

  return (
    <div className="modal-back" onMouseDown={(e) => e.target === e.currentTarget && !busy && onClose()}>
      <div className="modal modal-lg" role="dialog" aria-modal="true" aria-label="Estimate resources">
        <div className="between" style={{ marginBottom: 6 }}>
          <h3 style={{ margin: 0 }}>Estimate resources</h3>
          <button className="btn btn-ghost btn-sm" onClick={onClose} aria-label="Close">✕</button>
        </div>
        <p>Describe the run you are planning to get an estimate of the GPU memory and system RAM it needs.</p>

        {result ? (
          <Result r={result} onBack={() => setResult(null)} onApply={onApply} />
        ) : (
          <form onSubmit={submit} noValidate>
            <div className="filterbar" style={{ marginBottom: 16 }}>
              {PRESETS.map(({ label, ...p }) => (
                <button key={label} type="button" className="chip sm" onClick={() => { setF({ ...BLANK, ...p }); setErrs({}) }}>{label}</button>
              ))}
            </div>
            <div className="grid cols-2" style={{ gap: '0 16px' }}>
              {field('model_name', 'Model', <input id="est-model_name" className={`input${errs.model_name ? ' invalid' : ''}`}
                placeholder="e.g. ResNet-50" maxLength={120} value={f.model_name} onChange={input('model_name')} />)}
              {field('parameters_millions', 'Parameters (millions)', num('parameters_millions', { min: 0, step: 'any', placeholder: 'e.g. 110' }))}
              {field('architecture', 'Architecture', <Select label="Architecture" value={f.architecture} onChange={set('architecture')} options={ARCHS} />)}
              {field('task', 'Workload', <Select label="Workload" value={f.task} onChange={set('task')} options={TASKS} />)}
              {field('precision', 'Precision', <Select label="Precision" value={f.precision} onChange={set('precision')} options={PRECISIONS.map((p) => [p, p.toUpperCase()])} />)}
              {field('batch_size', 'Batch size', num('batch_size', { min: 1, max: 4096, step: 1 }))}
              {usesTokens(f.architecture) && field('sequence_length', 'Sequence length', num('sequence_length', { min: 1, step: 1 }),
                f.architecture === 'other' ? 'Tokens per sample (optional)' : 'Tokens per sample')}
              {usesImages(f.architecture) && field('image_size', 'Image size', num('image_size', { min: 8, step: 1 }),
                f.architecture === 'other' ? 'Pixels per side (optional)' : 'Pixels per side')}
              {f.task !== 'inference' && field('optimizer', 'Optimizer', <Select label="Optimizer" value={f.optimizer} onChange={set('optimizer')} options={OPTIMIZERS} />)}
              {f.task !== 'inference' && (
                <div className="field">
                  <label>Gradient checkpointing</label>
                  <div className="between" style={{ fontSize: 13, minHeight: 40 }}>
                    <span className="muted">Saves memory, trains slower</span>
                    <Switch on={f.gradient_checkpointing} onChange={set('gradient_checkpointing')} label="Gradient checkpointing" />
                  </div>
                </div>
              )}
            </div>
            {field('notes', 'Anything else (optional)', <input id="est-notes" className="input" maxLength={300}
              placeholder="e.g. LoRA rank 16, 4 data-loader workers" value={f.notes} onChange={input('notes')} />)}
            <Alert onClose={() => setError(null)}>{error}</Alert>
            <div className="actions" style={{ marginTop: 4 }}>
              <button type="button" className="btn btn-ghost" onClick={onClose} disabled={busy}>Cancel</button>
              <button className="btn btn-primary" disabled={busy}>{busy ? 'Estimating…' : 'Estimate'}</button>
            </div>
          </form>
        )}
      </div>
    </div>
  )
}
