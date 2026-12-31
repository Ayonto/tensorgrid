import { useEffect, useState } from 'react'
import { Link, useLocation, useNavigate, useParams } from 'react-router-dom'
import { api } from '../../core/api'
import { Alert, CopyButton, Loading, Switch } from '../../core/ui'

const PY_VERSIONS = ['3.8', '3.9', '3.10', '3.11', '3.12', '3.13', '3.14', '3.15']
const GPUS = ['RTX 4090', 'RTX 4080', 'RTX 4070 Ti', 'RTX 3090', 'RTX 3080', 'RTX 3060', 'RTX A5000', 'RTX A6000',
  'A100 40GB', 'Tesla T4', 'GTX 1080 Ti']
const EMPTY = {
  gpu_model: '', vram_gb: '', cpu_model: '', cpu_cores: '', system_ram_gb: '', work_path: '', free_disk_gb: '',
  python_versions: ['3.10', '3.11'], hourly_rate: '', temperature_limit_c: '83', accept_new_rentals: true, auto_accept: true,
}

function validate(v) {
  const e = {}
  const int = (k, max, label) => {
    const n = Number(v[k])
    if (!Number.isInteger(n) || n < 1 || n > max) e[k] = `${label} must be a whole number between 1 and ${max}.`
  }
  if (v.gpu_model.trim().length < 2) e.gpu_model = 'Enter the GPU model.'
  if (v.cpu_model.trim().length < 2) e.cpu_model = 'Enter the CPU model.'
  int('vram_gb', 256, 'VRAM')
  int('cpu_cores', 512, 'CPU cores')
  int('system_ram_gb', 4096, 'System RAM')
  int('free_disk_gb', 1000000, 'Free disk')
  if (!/^\s*"?([A-Za-z]:([\\/]|\s*"?$)|\/)/.test(v.work_path)) {
    e.work_path = 'Enter a full folder path, such as D:\\TensorGrid or /srv/tensorgrid.'
  }
  const rate = Number(v.hourly_rate)
  if (!/^\d+(\.\d{1,2})?$/.test(v.hourly_rate) || rate <= 0 || rate > 100000) {
    e.hourly_rate = 'Enter ৳0.01 to ৳100,000 with up to two decimal places.'
  }
  if (v.temperature_limit_c !== '' && !(Number(v.temperature_limit_c) >= 50 && Number(v.temperature_limit_c) <= 100)) {
    e.temperature_limit_c = 'Use a limit between 50 and 100 °C.'
  }
  if (v.python_versions.length === 0) e.python_versions = 'Offer at least one Python version.'
  return e
}

function toPayload(v) {
  return {
    gpu_model: v.gpu_model.trim(), cpu_model: v.cpu_model.trim(), work_path: v.work_path.trim(),
    free_disk_gb: Number(v.free_disk_gb),
    vram_gb: Number(v.vram_gb), cpu_cores: Number(v.cpu_cores), system_ram_gb: Number(v.system_ram_gb),
    hourly_rate: Number(v.hourly_rate),
    temperature_limit_c: v.temperature_limit_c === '' ? null : Number(v.temperature_limit_c),
    python_versions: v.python_versions, accept_new_rentals: v.accept_new_rentals, auto_accept: v.auto_accept,
  }
}

function Field({ label, error, children }) {
  return <div className="field"><label>{label}</label>{children}{error && <div className="err">{error}</div>}</div>
}

export default function NodeForm() {
  const { nodeId } = useParams()
  const editing = !!nodeId
  const navigate = useNavigate()
  const { created: justCreated, fromCheck, correction, fields } = useLocation().state || {}
  const checkUrl = '/host/nodes/' + nodeId + '/verification'
  const [v, setV] = useState(EMPTY)
  const [key, setKey] = useState(null)
  const [errors, setErrors] = useState({})
  const [serverError, setServerError] = useState(null)
  const [loading, setLoading] = useState(editing)
  const [saving, setSaving] = useState(false)
  const [saved, setSaved] = useState(false)

  useEffect(() => {
    if (!editing) return
    setLoading(true)
    // load from /nodes/mine so we only ever edit our own node (and get its key)
    api('/nodes/mine').then((nodes) => {
      const n = nodes.find((x) => String(x.id) === nodeId)
      if (!n) throw new Error('Node not found among your nodes.')
      const values = {
        ...EMPTY, ...Object.fromEntries(Object.entries(n).map(([k, x]) => [k, x == null ? '' : x])),
        vram_gb: String(n.vram_gb), cpu_cores: String(n.cpu_cores), system_ram_gb: String(n.system_ram_gb),
        free_disk_gb: n.free_disk_gb == null ? '' : String(n.free_disk_gb),
        hourly_rate: String(n.hourly_rate), temperature_limit_c: n.temperature_limit_c == null ? '' : String(n.temperature_limit_c),
      }
      if (correction) {
        for (const field of fields) {
          const value = correction[field]
          if (field === 'work_path' || value == null) continue   // only the host can choose the folder
          if (field === 'free_disk_gb') values.free_disk_gb = String(Math.floor(value))
          else if (field === 'python_versions') values.python_versions = value
          else if (typeof value === 'number') values[field] = String(Math.round(value))
          else values[field] = value
        }
      }
      setV(values)
      setKey(n.agent_api_key)
    }).catch((e) => setServerError(e.message)).finally(() => setLoading(false))
  }, [editing, nodeId, correction, fields])

  const set = (k) => (e) => {
    setSaved(false)
    setV((s) => ({ ...s, [k]: e?.target ? e.target.value : e }))
  }
  const togglePy = (ver) => set('python_versions')(
    v.python_versions.includes(ver) ? v.python_versions.filter((x) => x !== ver) : [...v.python_versions, ver])

  const submit = async (ev) => {
    ev.preventDefault()
    const e = validate(v)
    setErrors(e)
    setServerError(null)
    if (Object.keys(e).length) return
    setSaving(true)
    try {
      if (editing) {
        const n = await api(`/nodes/${nodeId}`, { method: 'PUT', body: toPayload(v) })
        if (fromCheck) { navigate(checkUrl, { replace: true }); return }
        setKey(n.agent_api_key)
        setSaved(true)
      } else {
        const n = await api('/nodes', { method: 'POST', body: toPayload(v) })
        navigate(`/host/nodes/${n.id}/edit`, { replace: true, state: { created: true } })
      }
    } catch (err) {
      setServerError(err.message)
    } finally {
      setSaving(false)
    }
  }

  if (loading) return <Loading />
  const inputCls = (k) => `input${errors[k] ? ' invalid' : ''}`

  return (
    <form onSubmit={submit} noValidate>
      <div className="breadcrumb"><Link to="/host/nodes"><b>My Nodes</b></Link> / {editing ? 'Edit node' : 'Register node'}</div>
      <div className="page-head">
        <div>
          <h1>{editing ? `Edit ${v.gpu_model || 'node'}` : 'Register a compute node'}</h1>
          <p>{editing ? 'Changes to the price apply to future rentals only.' : 'List your machine so researchers can rent it'}</p>
        </div>
      </div>
      {justCreated && <Alert kind="ok">Node registered. Copy its worker-agent key — the agent uses it to bring the node online.</Alert>}
      {correction && <Alert kind="info">Review the detected values below. Saving changes requests a new hardware check.</Alert>}
      {saved && <Alert kind="ok" onClose={() => setSaved(false)}>Changes saved.</Alert>}
      <Alert onClose={() => setServerError(null)}>{serverError}</Alert>

      <div className="grid cols-3">
        <div className="card span-2">
          <div className="section-title">Hardware</div>
          <div className="grid cols-2">
            <Field label="GPU model" error={errors.gpu_model}>
              <input className={inputCls('gpu_model')} list="gpu-models" value={v.gpu_model} onChange={set('gpu_model')}
                placeholder="e.g. RTX 4090" maxLength={100} />
              <datalist id="gpu-models">{GPUS.map((g) => <option key={g} value={g} />)}</datalist>
            </Field>
            <Field label="VRAM (GB)" error={errors.vram_gb}>
              <input className={inputCls('vram_gb')} type="number" min="1" value={v.vram_gb} onChange={set('vram_gb')} />
            </Field>
            <Field label="CPU model" error={errors.cpu_model}>
              <input className={inputCls('cpu_model')} value={v.cpu_model} onChange={set('cpu_model')}
                placeholder="e.g. AMD Ryzen 9 5900X" maxLength={100} />
            </Field>
            <Field label="Physical CPU cores" error={errors.cpu_cores}>
              <input className={inputCls('cpu_cores')} type="number" min="1" value={v.cpu_cores} onChange={set('cpu_cores')} />
            </Field>
            <Field label="System RAM (GB)" error={errors.system_ram_gb}>
              <input className={inputCls('system_ram_gb')} type="number" min="1" value={v.system_ram_gb} onChange={set('system_ram_gb')} />
            </Field>
          </div>
          <div className="divider" />
          <div className="section-title">Training location</div>
          <div className="grid cols-2">
            <Field label="Training folder" error={errors.work_path}>
              <input className={`${inputCls('work_path')} mono`} value={v.work_path} onChange={set('work_path')}
                placeholder="e.g. D:\TensorGrid" maxLength={255} spellCheck={false} aria-label="Training folder" />
              <div className="help">Jobs on this machine run only inside this folder. The worker creates it if needed. Only you can see it.</div>
            </Field>
            <Field label="Free disk for training (GB)" error={errors.free_disk_gb}>
              <input className={inputCls('free_disk_gb')} type="number" min="1" value={v.free_disk_gb}
                onChange={set('free_disk_gb')} placeholder="e.g. 200" aria-label="Free disk for training in GB" />
              <div className="help">Verification checks that this folder's drive has at least this much free.</div>
            </Field>
          </div>
          <div className="divider" />
          <div className="section-title">Software environment</div>
          <Field label="Available Python versions" error={errors.python_versions}>
            <div className="filterbar">
              {[...new Set([...PY_VERSIONS, ...v.python_versions])].map((p) => (
                <button key={p} type="button" className={`chip sm${v.python_versions.includes(p) ? ' on' : ''}`}
                  onClick={() => togglePy(p)} aria-pressed={v.python_versions.includes(p)}>{p}</button>
              ))}
            </div>
            <div className="help">Researchers pick one of these when submitting a job. CUDA &amp; GPU driver are detected by the worker agent.</div>
          </Field>
          <div className="divider" />
          <div className="section-title">Pricing &amp; availability</div>
          <div className="grid cols-2">
            <Field label="Hourly rate" error={errors.hourly_rate}>
              <div className={`input-group${errors.hourly_rate ? ' invalid' : ''}`}><span className="prefix">৳</span>
                <input type="number" min="0.01" max="100000" step="0.01" value={v.hourly_rate} onChange={set('hourly_rate')} aria-label="Hourly rate in BDT" />
              </div>
            </Field>
            <Field label="Temperature limit (°C)" error={errors.temperature_limit_c}>
              <input className={inputCls('temperature_limit_c')} type="number" min="50" max="100"
                value={v.temperature_limit_c} onChange={set('temperature_limit_c')} />
            </Field>
          </div>
          <div className="field" style={{ margin: 0 }}><label>Availability</label>
            <div className="between" style={{ fontSize: 13, maxWidth: 320 }}>
              <span>Accept new rentals</span>
              <Switch on={v.accept_new_rentals} onChange={set('accept_new_rentals')} label="Accept new rentals" />
            </div>
            <div className="between" style={{ fontSize: 13, maxWidth: 320, marginTop: 12 }}>
              <span>Auto-accept when free</span>
              <Switch on={v.auto_accept} onChange={set('auto_accept')} label="Auto-accept when free" />
            </div>
            <p className="help">{!v.accept_new_rentals ? 'New rentals are paused.' : v.auto_accept
              ? 'Researchers can start a rental immediately when this node is available.'
              : 'Review requests in Pricing & Rentals before compute time starts.'}</p>
          </div>
        </div>

        <div className="card stack" style={{ alignSelf: 'start' }}>
          <div className="section-title">Worker agent</div>
          {key ? (
            <>
              <p className="muted" style={{ fontSize: 13, margin: 0 }}>Run the agent on this machine with this key to bring the node online. Keep it private.</p>
              <div className="input-group"><input className="mono" type="password" value={key} readOnly aria-label="Worker agent key" /></div>
              <CopyButton text={key} label="Copy key" />
              <Link className="btn-link" to={checkUrl}>Connect worker and verify hardware</Link>
            </>
          ) : (
            <p className="muted" style={{ fontSize: 13, margin: 0 }}>An API key is generated when you save. Run the agent on this machine to bring the node online.</p>
          )}
          <div className="empty-note">New rentals require a verified listing. Changing the hardware, training location or Python versions triggers a new check.</div>
          <div className="divider" style={{ margin: 0 }} />
          <button className="btn btn-primary btn-block" disabled={saving}>{saving ? 'Saving…' : editing ? 'Save changes' : 'Save node'}</button>
          <Link className="btn btn-ghost btn-block" to={fromCheck ? checkUrl : '/host/nodes'}>{fromCheck ? 'Cancel' : editing ? 'Back to My Nodes' : 'Cancel'}</Link>
        </div>
      </div>
    </form>
  )
}
