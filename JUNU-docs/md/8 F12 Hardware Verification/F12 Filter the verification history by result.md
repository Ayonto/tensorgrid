# Filter the verification history by result

[Index](../00%20INDEX.md) · F12 Hardware Verification · API · Backend · Frontend

A dropdown above the history. The server filters, because the page only has 10 entries at a time.

## backend/routers/nodes.py

### 1. Accept the value

**Find** · [open line 144](../../../backend/routers/nodes.py#L144)

```python
                 limit: int = Query(10, ge=1, le=100), offset: int = Query(0, ge=0)):
    node = _own_node(db.get(Node, node_id), host)
    checks = (db.query(NodeVerification).filter_by(node_id=node.id)
```

**Replace it with**

```python
                 limit: int = Query(10, ge=1, le=100), offset: int = Query(0, ge=0),
                 result: str | None = Query(None, pattern="^(verified|mismatch|pending)$")):
    node = _own_node(db.get(Node, node_id), host)
    wanted = {"status": result} if result else {}
    checks = (db.query(NodeVerification).filter_by(node_id=node.id, **wanted)
```

## frontend/src/features/marketplace/HardwareVerification.jsx

### 2. Remember and send the choice

**Find** · [open line 60](../../../frontend/src/features/marketplace/HardwareVerification.jsx#L60)

```jsx
  const { data, error, reload } = useSnapshot([base + '?offset=' + offset], 7000)
```

**Replace it with**

```jsx
  const [result, setResult] = useState('')
  const { data, error, reload } = useSnapshot([base + '?offset=' + offset + (result ? '&result=' + result : '')], 7000)
```

### 3. Draw the dropdown

**Find** · [open line 106](../../../frontend/src/features/marketplace/HardwareVerification.jsx#L106)

```jsx
          <div className="panel-head"><h3>Verification history</h3></div>
          {!history.length && <div className="panel-body muted">The first worker report will appear here.</div>}
```

**Replace it with**

```jsx
          <div className="panel-head"><h3>Verification history</h3>
            <select className="select actions" style={{ width: 'auto' }} aria-label="Result" value={result}
              onChange={e => { setOffset(0); setResult(e.target.value) }}>
              <option value="">All results</option><option value="verified">Verified</option>
              <option value="mismatch">Mismatch</option><option value="pending">Pending</option>
            </select></div>
          {!history.length && <div className="panel-body muted">{result ? 'No check with this result.' : 'The first worker report will appear here.'}</div>}
```

---

Search words: filter history; only mismatch; history by status; query parameter; verification log filter

<!-- made by _build/build.py, edits here are lost -->
