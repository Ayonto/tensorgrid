# Count verified and mismatched nodes on My Nodes

[Index](../00%20INDEX.md) · F12 Hardware Verification · Frontend

Three numbers and a warning that names the nodes with a mismatch. The list already contains the status of each node.

## frontend/src/features/marketplace/MyNodes.jsx

### 1. Count

**Find** · [open line 45](../../../frontend/src/features/marketplace/MyNodes.jsx#L45)

```jsx
  const sessions = list.reduce((a, n) => a + n.sessions_count, 0)
```

**Add above** (paste at the start of the found line)

```jsx
  const count = (status) => list.filter((n) => n.verification_status === status).length
  const wrong = list.filter((n) => n.verification_status === 'mismatch')
```

### 2. Show them

**Find** · [open line 57](../../../frontend/src/features/marketplace/MyNodes.jsx#L57)

```jsx
      <div className="grid cols-4 summary-grid" style={{ marginBottom: 18 }}>
```

**Add above** (paste at the start of the found line)

```jsx
      {wrong.length > 0 && <Alert kind="warn">These nodes cannot be rented until you correct them:{' '}
        {wrong.map((n) => <Link key={n.id} className="btn-link" to={`/host/nodes/${n.id}/verification`}>{n.gpu_model} #{n.id}{' '}</Link>)}</Alert>}
      <div className="filterbar" style={{ marginBottom: 14 }}>
        <span className="badge ok">{count('verified')} verified</span>
        <span className="badge busy">{count('pending')} pending</span>
        <span className="badge err">{count('mismatch')} mismatch</span>
      </div>
```

---

Search words: verification summary; how many verified; warning mismatch; count pending; dashboard card; alert host

<!-- made by _build/build.py, edits here are lost -->
