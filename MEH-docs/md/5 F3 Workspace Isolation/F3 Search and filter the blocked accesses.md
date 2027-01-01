# Search and filter the blocked accesses

[Index](../00%20INDEX.md) · F3 Workspace Isolation · Frontend

A search box and a dropdown above the table of blocked accesses. The data is already in the page, so only the frontend changes.

## frontend/src/features/workspace/WorkspaceSecurity.jsx

### 1. Remember the choices and filter the list

**Find** · [open line 20](../../../frontend/src/features/workspace/WorkspaceSecurity.jsx#L20)

```jsx
  const dayAgo = Date.now() - 86400000
```

**Add above** (paste at the start of the found line)

```jsx
  const [query, setQuery] = useState('')
  const [kind, setKind] = useState('')
  const shown = items.filter((v) => (!kind || v.operation === kind)
    && `${v.attempted_path} ${v.reason} ${v.job_name || ''} ${v.node_gpu_model}`.toLowerCase().includes(query.trim().toLowerCase()))
```

### 2. Draw the controls

**Find** · [open line 51](../../../frontend/src/features/workspace/WorkspaceSecurity.jsx#L51)

```jsx
          <div className="panel-head"><h3>Blocked accesses</h3></div>
```

**Replace it with**

```jsx
          <div className="panel-head"><h3>Blocked accesses</h3>
            <div className="actions filterbar">
              <label className="search"><input type="search" placeholder="Path, reason or job…" aria-label="Search blocked accesses"
                value={query} onChange={(e) => setQuery(e.target.value)} /></label>
              <select className="select" style={{ width: 'auto' }} aria-label="Operation" value={kind} onChange={(e) => setKind(e.target.value)}>
                <option value="">All operations</option>
                {[...new Set(items.map((v) => v.operation))].sort().map((name) => <option key={name}>{name}</option>)}
              </select>
            </div>
          </div>
```

### 3. Show the filtered list

**Find** · [open line 65](../../../frontend/src/features/workspace/WorkspaceSecurity.jsx#L65)

```jsx
                  {items.map((v) => (
```

**Replace it with**

```jsx
                  {shown.map((v) => (
```

### 4. Say it when nothing matches

**Find** · [open line 60](../../../frontend/src/features/workspace/WorkspaceSecurity.jsx#L60)

```jsx
          {items.length > 0 && (
```

**Add above** (paste at the start of the found line)

```jsx
          {items.length > 0 && shown.length === 0 && <Empty title="No matching attempts">Change the search or the operation.</Empty>}
```

## Change it for another question

Only attempts that stopped a job: add `&& (!onlyStopped || v.job_stopped)` and a `Switch`.

---

Search words: search blocked attempts; filter by operation; filter violations; only stopped jobs; search path; find violation

<!-- made by _build/build.py, edits here are lost -->
