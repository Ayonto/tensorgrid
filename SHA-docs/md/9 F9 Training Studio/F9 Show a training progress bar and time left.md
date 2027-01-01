# Show a training progress bar and time left

[Index](../00%20INDEX.md) · F9 Training Studio · Frontend

Finds "Epoch 3/10" in the log and shows a bar with the percentage and a time estimate.

## frontend/src/features/jobs/Terminal.jsx

### 1. Add the component

**Find** · [open line 52](../../../frontend/src/features/jobs/Terminal.jsx#L52)

```jsx
export default function Terminal({ id, live, connected }) {
```

**Add above** (paste at the start of the found line)

```jsx
function Progress({ rows, live }) {
  const seen = rows.map((r) => ({ at: r.at, m: r.text.match(/epoch\D{0,3}(\d+)\s*(?:\/|of)\s*(\d+)/i) })).filter((r) => r.m)
  if (!seen.length) return null
  const last = seen[seen.length - 1]
  const done = Number(last.m[1]), total = Number(last.m[2])
  if (!total || done > total) return null
  const percent = Math.round((100 * done) / total)
  const steps = done - Number(seen[0].m[1])
  const perEpoch = steps > 0 ? (toDate(last.at) - toDate(seen[0].at)) / steps : null      // milliseconds
  const minutes = perEpoch && Math.ceil((perEpoch * (total - done)) / 60000)
  return (
    <div className="panel-body">
      <div className="between"><b>Epoch {done} of {total}</b>
        <span className="muted">{percent}%{live && minutes > 0 && ` · about ${minutes} min left`}</span></div>
      <div className="meter" style={{ marginTop: 8 }}><span style={{ width: `${percent}%` }} /></div>
    </div>
  )
}

```

### 2. Show it above the log

**Find** · [open line 91](../../../frontend/src/features/jobs/Terminal.jsx#L91)

```jsx
      <div className="terminal-tools">
```

**Add above** (paste at the start of the found line)

```jsx
      <Progress rows={rows} live={live} />
```

## Check it

Open any practice job that has a log.

## Change it for another question

If the script prints steps instead: change the pattern to `/step\D{0,3}(\d+)\s*\/\s*(\d+)/i`.

---

Search words: progress bar; epoch progress; percentage; ETA; estimated time remaining; how much is done

<!-- made by _build/build.py, edits here are lost -->
