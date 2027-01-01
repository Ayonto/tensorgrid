# Reorder the queue with drag and drop

[Index](../00%20INDEX.md) · F2 Job Queue · Frontend

The user drags a row to a new place. It uses the function and the API that the arrow buttons already use.

## frontend/src/features/jobs/JobQueue.jsx

### 1. Remember which row is dragged

**Find** · [open line 29](../../../frontend/src/features/jobs/JobQueue.jsx#L29)

```jsx
  const [removing, setRemoving] = useState(null)
```

**Add below** (paste at the start of the line **after** it)

```jsx
  const [dragged, setDragged] = useState(null)
```

### 2. Make each waiting row draggable

**Find** · [open line 148](../../../frontend/src/features/jobs/JobQueue.jsx#L148)

```jsx
          {rows.map((job, i) => <tr className="queue-pending" key={job.id}>
```

**Replace it with**

```jsx
          {rows.map((job, i) => <tr className="queue-pending" key={job.id} draggable={!blocked}
            style={{ cursor: blocked ? '' : 'grab', opacity: dragged === i ? .5 : 1 }}
            onDragStart={() => setDragged(i)} onDragEnd={() => setDragged(null)}
            onDragOver={e => e.preventDefault()}
            onDrop={e => { e.preventDefault(); if (dragged != null && dragged !== i) move(dragged, i - dragged); setDragged(null) }}>
```

## How to explain it

Dragging is only a new way to choose the order. The browser still sends the old order and the new order, and the server refuses an old list with 409. Keep the arrow buttons, because dragging does not work with a keyboard.

---

Search words: drag and drop; drag jobs; move with the mouse; reorder by dragging; sortable list

<!-- made by _build/build.py, edits here are lost -->
