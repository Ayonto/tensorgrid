# Sort jobs and filter them by date

[Index](../00%20INDEX.md) · F8 Job Submission · Frontend

A sort dropdown and a "from date" box for My Jobs. Frontend only.

## frontend/src/features/jobs/MyJobs.jsx

### 1. Remember the choices

**Find** · [open line 19](../../../frontend/src/features/jobs/MyJobs.jsx#L19)

```jsx
  const [filter, setFilter] = useState('all')
```

**Add below** (paste at the start of the line **after** it)

```jsx
  const [sort, setSort] = useState('newest')
  const [from, setFrom] = useState('')
```

### 2. Filter and sort the list

**Find** · [open line 30](../../../frontend/src/features/jobs/MyJobs.jsx#L30)

```jsx
    && [j.name, j.node_gpu_model, String(j.id)].some((v) => v?.toLowerCase().includes(query.trim().toLowerCase())))
```

**Add below** (paste at the start of the line **after** it)

```jsx
    .filter((j) => !from || toDate(j.created_at) >= new Date(`${from}T00:00`))
    .sort((a, b) => (sort === 'name' ? a.name.localeCompare(b.name)
      : sort === 'longest' ? b.duration_seconds - a.duration_seconds
        : sort === 'oldest' ? a.id - b.id : b.id - a.id))
```

### 3. Draw the controls

**Find** · [open line 43](../../../frontend/src/features/jobs/MyJobs.jsx#L43)

```jsx
      <div className="filterbar jobs-filters" aria-label="Filter by status">
```

**Add above** (paste at the start of the found line)

```jsx
      <div className="filterbar" style={{ marginBottom: 12 }}>
        <select className="select" style={{ width: 'auto' }} value={sort} aria-label="Sort jobs" onChange={(e) => setSort(e.target.value)}>
          <option value="newest">Newest first</option><option value="oldest">Oldest first</option>
          <option value="name">Name A–Z</option><option value="longest">Longest first</option>
        </select>
        <label className="muted">Created from <input className="input" style={{ width: 'auto' }} type="date" value={from}
          aria-label="Created from" onChange={(e) => setFrom(e.target.value)} /></label>
      </div>
```

## Check it

Choose "Name A–Z", then pick a future date. The list becomes empty.

---

Search words: sort jobs; sort by name; filter by date; date picker; from date; order by duration

<!-- made by _build/build.py, edits here are lost -->
