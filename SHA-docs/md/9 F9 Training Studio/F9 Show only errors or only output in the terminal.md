# Show only errors or only output in the terminal

[Index](../00%20INDEX.md) · F9 Training Studio · Frontend

Buttons for All, stdout, stderr and worker lines.

## frontend/src/features/jobs/Terminal.jsx

### 1. Remember the choice

**Find** · [open line 55](../../../frontend/src/features/jobs/Terminal.jsx#L55)

```jsx
  const [wrap, setWrap] = useState(true)
```

**Add below** (paste at the start of the line **after** it)

```jsx
  const [stream, setStream] = useState('all')
```

### 2. Use it in the filter

**Find** · [open line 62](../../../frontend/src/features/jobs/Terminal.jsx#L62)

```jsx
    return q ? rows.filter(row => row.stream.includes(q) || row.text.toLowerCase().includes(q)) : rows
  }, [rows, query])
```

**Replace it with**

```jsx
    const lines = stream === 'all' ? rows : rows.filter(row => row.stream === stream)
    return q ? lines.filter(row => row.stream.includes(q) || row.text.toLowerCase().includes(q)) : lines
  }, [rows, query, stream])
```

### 3. Draw the buttons

**Find** · [open line 94](../../../frontend/src/features/jobs/Terminal.jsx#L94)

```jsx
        <button className={'chip sm' + (follow ? ' on' : '')} aria-pressed={follow}
```

**Add above** (paste at the start of the found line)

```jsx
        {['all', 'stdout', 'stderr', 'worker'].map(s => (
          <button key={s} className={'chip sm' + (stream === s ? ' on' : '')} onClick={() => { setStream(s); jump(0) }}>{s}</button>
        ))}
```

## Check it

Open `gan-experiment` and press stderr. Only the error lines stay.

## How to explain it

`useMemo` calculates the filtered list again only when rows, query or stream change. Each of them must be in the list at the end, otherwise the screen would show an old result.

---

Search words: filter log; only stderr; show errors; stdout; log level filter

<!-- made by _build/build.py, edits here are lost -->
