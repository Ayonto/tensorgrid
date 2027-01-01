# Add a "To top" button to the queue

[Index](../00%20INDEX.md) · Job Queue (Junaed, SRS 2) · Frontend

Puts a waiting job first with one click. The backend already accepts a complete new order.

## frontend/src/features/jobs/JobQueue.jsx

### 1. Add the function

**Find** · [open line 63](../../../frontend/src/features/jobs/JobQueue.jsx#L63)

```jsx
  const settings = body => change('PATCH', '', body)
```

**Add above** (paste at the start of the found line)

```jsx
  function toTop(index) {
    const order = queue.pending.map(job => job.id)
    const next = [order[index], ...order.filter((_, i) => i !== index)]
    change('PUT', '/order', { expected_order: order, job_ids: next })
  }
```

### 2. Add the button

**Find** · [open line 154](../../../frontend/src/features/jobs/JobQueue.jsx#L154)

```jsx
              <Move up name={job.name} disabled={blocked || i === 0} onClick={() => move(i, -1)} />
```

**Add above** (paste at the start of the found line)

```jsx
              <button className="btn btn-outline btn-sm" disabled={blocked || i === 0} onClick={() => toTop(i)}>To top</button>
```

## Check it

Press "To top" on the last job.

## How to explain it

The browser sends the order it saw (`expected_order`) and the new order. If a job started in the meantime, the server answers 409 instead of using an old list. This is called optimistic concurrency control.

---

Search words: move to top; run next; priority; first in queue; reorder

<!-- made by _build/build.py, edits here are lost -->
