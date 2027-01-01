# Search and sort My rentals

[Index](../00%20INDEX.md) · F11 Rentals and Pricing · Frontend

A search box for GPU and host, and a dropdown for the order.

## frontend/src/features/rentals/index.jsx

### 1. Remember the choices

**Find** · [open line 21](../../../frontend/src/features/rentals/index.jsx#L21)

```jsx
  const [filter, setFilter] = useState('all')
```

**Add below** (paste at the start of the line **after** it)

```jsx
  const [query, setQuery] = useState('')
  const [sort, setSort] = useState('newest')
```

### 2. Filter and sort

**Find** · [open line 30](../../../frontend/src/features/rentals/index.jsx#L30)

```jsx
  const rows = rentals.filter(r => selected ? String(r.id) === selected : filter === 'all' || r.status === filter)
```

**Add below** (paste at the start of the line **after** it)

```jsx
    .filter(r => (r.node_gpu_model + ' ' + r.host_name + ' #' + r.id).toLowerCase().includes(query.trim().toLowerCase()))
    .sort((a, b) => sort === 'cost' ? b.actual_cost - a.actual_cost : sort === 'hours' ? b.hours - a.hours
      : sort === 'oldest' ? a.id - b.id : b.id - a.id)
```

### 3. Draw the controls

**Find** · [open line 48](../../../frontend/src/features/rentals/index.jsx#L48)

```jsx
    <section className="panel">
      {!data && !error && <Loading />}
```

**Add above** (paste at the start of the found line)

```jsx
    <div className="filterbar" style={{ marginBottom: 14 }}>
      <label className="search"><input type="search" placeholder="GPU, host or number…" aria-label="Search rentals"
        value={query} onChange={e => setQuery(e.target.value)} /></label>
      <select className="select" style={{ width: 'auto' }} aria-label="Sort rentals" value={sort} onChange={e => setSort(e.target.value)}>
        <option value="newest">Newest first</option><option value="oldest">Oldest first</option>
        <option value="cost">Highest cost</option><option value="hours">Most hours</option>
      </select>
    </div>
```

---

Search words: sort rentals; order by cost; search rental; newest first; filter by gpu; find rental

<!-- made by _build/build.py, edits here are lost -->
