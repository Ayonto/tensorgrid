# Change the temperature limit on the Telemetry page

[Index](../00%20INDEX.md) · F5 Worker and Telemetry · Frontend

A small form under the current values. The endpoint `PUT /nodes/{id}` already exists and accepts one field alone.

## frontend/src/features/telemetry/Telemetry.jsx

### 1. Import api

**Find** · [open line 4](../../../frontend/src/features/telemetry/Telemetry.jsx#L4)

```jsx
import { workerCommand } from '../../core/api'
```

**Replace it with**

```jsx
import { api, workerCommand } from '../../core/api'
```

### 2. Create the form

**Find** · [open line 58](../../../frontend/src/features/telemetry/Telemetry.jsx#L58)

```jsx
function Current({ node, now }) {
```

**Add above** (paste at the start of the found line)

```jsx
function LimitForm({ node, onSaved }) {
  const [value, setValue] = useState(String(node.temperature_limit_c ?? ''))
  const [message, setMessage] = useState(null)
  const save = async (e) => {
    e.preventDefault()
    try {
      await api(`/nodes/${node.id}`, { method: 'PUT', body: { temperature_limit_c: value ? Number(value) : null } })
      setMessage({ kind: 'ok', text: 'Limit saved.' })
      onSaved()
    } catch (err) { setMessage({ kind: 'err', text: err.message }) }
  }
  return (
    <form className="card stack" onSubmit={save}>
      <div className="section-title" style={{ margin: 0 }}>Temperature limit</div>
      <div className="row gap-sm">
        <input className="input" type="number" step="1" aria-label="Temperature limit" placeholder="No limit" value={value} onChange={(e) => setValue(e.target.value)} />
        <button className="btn btn-primary">Save limit</button>
      </div>
      <Alert kind={message?.kind} onClose={() => setMessage(null)}>{message?.text}</Alert>
    </form>
  )
}

```

### 3. Put it on the page

**Find** · [open line 175](../../../frontend/src/features/telemetry/Telemetry.jsx#L175)

```jsx
              <Current node={node} now={now} />
```

**Add below** (paste at the start of the line **after** it)

```jsx
              <LimitForm key={node.id} node={node} onSaved={() => { reloadList(); reloadDetail() }} />
```

## How to explain it

The server checks the range again with Pydantic (`NodeUpdate`). Changing the limit does not change the hardware, so the node stays verified.

---

Search words: edit temperature limit; set limit; change threshold; inline edit; update node setting

<!-- made by _build/build.py, edits here are lost -->
