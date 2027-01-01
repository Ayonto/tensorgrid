# Sort the whole queue (by name, or reverse)

[Index](../00%20INDEX.md) · Job Queue (Junaed, SRS 2) · Frontend

Two buttons that send a new complete order to the existing API.

## frontend/src/features/jobs/JobQueue.jsx

### 1. Add the function

**Find** · [open line 63](../../../frontend/src/features/jobs/JobQueue.jsx#L63)

```jsx
  const settings = body => change('PATCH', '', body)
```

**Add above** (paste at the start of the found line)

```jsx
  function reorder(makeOrder) {
    const order = queue.pending.map(job => job.id)
    change('PUT', '/order', { expected_order: order, job_ids: makeOrder([...queue.pending]).map(job => job.id) })
  }
```

### 2. Add the buttons

**Find** · [open line 82](../../../frontend/src/features/jobs/JobQueue.jsx#L82)

```jsx
      <Link className="btn btn-primary" to={addJob}>+ Add job</Link>
    </QueueHeader> : <QueueHeader
```

**Replace it with**

```jsx
      <button className="btn btn-outline" disabled={blocked || queue.pending.length < 2}
        onClick={() => reorder(jobs => jobs.sort((a, b) => a.name.localeCompare(b.name)))}>Sort A–Z</button>
      <button className="btn btn-outline" disabled={blocked || queue.pending.length < 2}
        onClick={() => reorder(jobs => jobs.reverse())}>Reverse</button>
      <Link className="btn btn-primary" to={addJob}>+ Add job</Link>
    </QueueHeader> : <QueueHeader
```

---

Search words: sort queue; reverse queue; alphabetical; order by name; shortest first

<!-- made by _build/build.py, edits here are lost -->
