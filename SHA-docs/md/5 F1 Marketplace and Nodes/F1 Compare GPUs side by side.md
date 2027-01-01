# Compare GPUs side by side

[Index](../00%20INDEX.md) · F1 Marketplace and Nodes · Frontend

Tick up to 3 GPUs, press Compare, and see them in a table in a popup.

## frontend/src/features/marketplace/Marketplace.jsx

### 1. Let the card show a checkbox

**Find** · [open line 23](../../../frontend/src/features/marketplace/Marketplace.jsx#L23)

```jsx
function GpuCard({ node, mine }) {
```

**Replace it with**

```jsx
function GpuCard({ node, mine, picked, onPick }) {
```

### 2. Draw the checkbox

**Find** · [open line 52](../../../frontend/src/features/marketplace/Marketplace.jsx#L52)

```jsx
      <Link to={`/marketplace/${node.id}`} className={`btn btn-block ${available ? 'btn-primary' : 'btn-outline'}`}>
```

**Add above** (paste at the start of the found line)

```jsx
      <label className="help" style={{ margin: 0 }}>
        <input type="checkbox" checked={picked} onChange={onPick} /> Compare
      </label>
```

### 3. Add the popup

**Find** · [open line 59](../../../frontend/src/features/marketplace/Marketplace.jsx#L59)

```jsx
export default function Marketplace() {
```

**Add above** (paste at the start of the found line)

```jsx
function CompareTable({ nodes, onClose }) {
  const rows = [
    ['Price / hr', (n) => bdt(n.hourly_rate)], ['VRAM', (n) => `${n.vram_gb} GB`], ['System RAM', (n) => `${n.system_ram_gb} GB`],
    ['CPU', (n) => n.cpu_model], ['Cores', (n) => n.cpu_cores], ['Python', (n) => n.python_versions.join(', ')],
    ['Reliability', (n) => (n.host_reliability == null ? 'New host' : `${n.host_reliability}%`)],
  ]
  return (
    <div className="modal-back" onMouseDown={(e) => e.target === e.currentTarget && onClose()}>
      <div className="modal modal-lg" role="dialog" aria-label="Compare GPUs">
        <h3>Compare GPUs</h3>
        <table className="table">
          <thead><tr><th />{nodes.map((n) => <th key={n.id}>{n.gpu_model}</th>)}</tr></thead>
          <tbody>{rows.map(([label, show]) => (
            <tr key={label}><td className="muted">{label}</td>{nodes.map((n) => <td key={n.id}>{show(n)}</td>)}</tr>
          ))}</tbody>
        </table>
        <div className="actions"><button className="btn btn-primary" onClick={onClose}>Close</button></div>
      </div>
    </div>
  )
}

```

### 4. Remember which GPUs are ticked

**Find** · [open line 63](../../../frontend/src/features/marketplace/Marketplace.jsx#L63)

```jsx
  const [estimating, setEstimating] = useState(false)
```

**Add below** (paste at the start of the line **after** it)

```jsx
  const [picked, setPicked] = useState([])          // ids of the ticked GPUs
  const [comparing, setComparing] = useState(false)
  const togglePick = (id) => setPicked((old) => (
    old.includes(id) ? old.filter((x) => x !== id) : old.length < 3 ? [...old, id] : old))
```

### 5. Pass them to each card

**Find** · [open line 148](../../../frontend/src/features/marketplace/Marketplace.jsx#L148)

```jsx
              {nodes.map((n) => <GpuCard key={n.id} node={n} mine={n.host_id === user.id} />)}
```

**Replace it with**

```jsx
              {nodes.map((n) => <GpuCard key={n.id} node={n} mine={n.host_id === user.id}
                picked={picked.includes(n.id)} onPick={() => togglePick(n.id)} />)}
```

### 6. Add the Compare button and popup

**Find** · [open line 153](../../../frontend/src/features/marketplace/Marketplace.jsx#L153)

```jsx
      {estimating && (
```

**Add above** (paste at the start of the found line)

```jsx
      {picked.length > 1 && (
        <button className="btn btn-primary" style={{ position: 'fixed', right: 24, bottom: 24 }} onClick={() => setComparing(true)}>
          Compare {picked.length} GPUs
        </button>
      )}
      {comparing && <CompareTable nodes={(listings || []).filter((n) => picked.includes(n.id))} onClose={() => setComparing(false)} />}
```

## Check it

Tick two cards, then press the button in the bottom-right corner.

## How to explain it

The parent (Marketplace) owns the list of ticked ids and passes `picked` and `onPick` down to each card as props. This is called "lifting state up".

---

Search words: compare nodes; compare GPUs; comparison table; select multiple; checkbox on card; popup; modal

<!-- made by _build/build.py, edits here are lost -->
