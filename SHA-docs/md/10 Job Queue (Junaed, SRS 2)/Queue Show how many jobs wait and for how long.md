# Show how many jobs wait and for how long

[Index](../00%20INDEX.md) · Job Queue (Junaed, SRS 2) · Frontend

A line of text above the table with the number of waiting jobs and the oldest waiting time.

## frontend/src/features/jobs/JobQueue.jsx

### 1. Import timeAgo

**Find** · [open line 4](../../../frontend/src/features/jobs/JobQueue.jsx#L4)

```jsx
import { dateTime, toDate } from '../../core/format'
```

**Replace it with**

```jsx
import { dateTime, timeAgo, toDate } from '../../core/format'
```

### 2. Show the text

**Find** · [open line 127](../../../frontend/src/features/jobs/JobQueue.jsx#L127)

```jsx
    <section className="panel table-wrap">
```

**Add above** (paste at the start of the found line)

```jsx
    {queue.pending.length > 0 && <p className="muted">
      <b>{queue.pending.length}</b> waiting · oldest submitted {timeAgo(queue.pending.map(job => job.submitted_at).sort()[0])}
    </p>}
```

---

Search words: queue length; waiting time; number of waiting jobs; queue information

<!-- made by _build/build.py, edits here are lost -->
