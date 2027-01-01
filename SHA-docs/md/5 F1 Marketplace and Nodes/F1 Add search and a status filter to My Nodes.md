# Add search and a status filter to My Nodes

[Index](../00%20INDEX.md) · F1 Marketplace and Nodes · Frontend

A search box and a status dropdown above the table. Frontend only.

## frontend/src/features/marketplace/MyNodes.jsx

### 1. Remember the typed text and the chosen status

**Find** · [open line 27](../../../frontend/src/features/marketplace/MyNodes.jsx#L27)

```jsx
  const [err, setErr] = useState(null)
```

**Add below** (paste at the start of the line **after** it)

```jsx
  const [search, setSearch] = useState('')
  const [status, setStatus] = useState('all')
```

### 2. Filter the list

**Find** · [open line 44](../../../frontend/src/features/marketplace/MyNodes.jsx#L44)

```jsx
  const list = nodes || []
```

**Add below** (paste at the start of the line **after** it)

```jsx
  const shown = list.filter((n) => (status === 'all' || n.status === status)
    && `${n.gpu_model} ${n.cpu_model} ${n.id}`.toLowerCase().includes(search.trim().toLowerCase()))
```

### 3. Draw the controls

**Find** · [open line 68](../../../frontend/src/features/marketplace/MyNodes.jsx#L68)

```jsx
      <div className="panel">
```

**Add above** (paste at the start of the found line)

```jsx
      <div className="filterbar" style={{ marginBottom: 12 }}>
        <label className="search"><input type="search" placeholder="Search my nodes…" aria-label="Search my nodes"
          value={search} onChange={(e) => setSearch(e.target.value)} /></label>
        <select className="select" style={{ width: 'auto' }} value={status} aria-label="Status" onChange={(e) => setStatus(e.target.value)}>
          {['all', 'online', 'busy', 'throttled', 'offline', 'flagged'].map((s) => <option key={s} value={s}>{s}</option>)}
        </select>
        <span className="muted">{shown.length} of {list.length}</span>
      </div>
```

### 4. Use the filtered list in the table

**Find** · [open line 78](../../../frontend/src/features/marketplace/MyNodes.jsx#L78)

```jsx
                {list.map((n) => (
```

**Replace it with**

```jsx
                {shown.map((n) => (
```

## Check it

Search `tesla`. One row stays.

---

Search words: search in table; filter table; status filter in my nodes; search my nodes

<!-- made by _build/build.py, edits here are lost -->
