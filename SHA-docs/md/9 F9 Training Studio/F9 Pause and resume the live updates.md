# Pause and resume the live updates

[Index](../00%20INDEX.md) · F9 Training Studio · Frontend

A button that stops the studio's automatic refresh, and a constant for the refresh time.

## frontend/src/features/jobs/JobDetail.jsx

### 1. Put the refresh time in one place

**Find** · [open line 11](../../../frontend/src/features/jobs/JobDetail.jsx#L11)

```jsx
const isLive = job => job?.status === 'running' || job?.status === 'queued'
```

**Add below** (paste at the start of the line **after** it)

```jsx
const REFRESH_MS = 2000
```

### 2. Use it

**Find** · [open line 37](../../../frontend/src/features/jobs/JobDetail.jsx#L37)

```jsx
          timer = setTimeout(refresh, 2000)
```

**Replace it with**

```jsx
          timer = setTimeout(refresh, REFRESH_MS)
```

### 3. Remember if it is paused

**Find** · [open line 130](../../../frontend/src/features/jobs/JobDetail.jsx#L130)

```jsx
  const { data, error, now, reload } = useStudio(id, busy)
```

**Replace it with**

```jsx
  const [paused, setPaused] = useState(false)
  const { data, error, now, reload } = useStudio(id, busy || paused)
```

### 4. Add the button

**Find** · [open line 180](../../../frontend/src/features/jobs/JobDetail.jsx#L180)

```jsx
          {rental && (live || draft || job.status === 'interrupted') &&
```

**Add above** (paste at the start of the found line)

```jsx
          {live && <button className="btn btn-ghost" onClick={() => setPaused(!paused)}>{paused ? 'Resume updates' : 'Pause updates'}</button>}
```

## Check it

Press it on a running job. The runtime clock stops. The terminal has its own timer (1500 ms in Terminal.jsx).

## How to explain it

We use polling: the browser asks again every 2 seconds with `setTimeout`. WebSockets would push data instead, but polling is simpler, works through the Vercel proxy, and recovers by itself after a network error.

---

Search words: stop auto refresh; pause updates; polling interval; refresh every 5 seconds; change refresh rate; real time

<!-- made by _build/build.py, edits here are lost -->
