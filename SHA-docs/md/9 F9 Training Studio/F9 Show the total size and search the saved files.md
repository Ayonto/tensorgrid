# Show the total size and search the saved files

[Index](../00%20INDEX.md) · F9 Training Studio · Frontend

The results panel shows the total size and gets a search box.

## frontend/src/features/jobs/StudioPanels.jsx

### 1. Remember the search text

**Find** · [open line 84](../../../frontend/src/features/jobs/StudioPanels.jsx#L84)

```jsx
  const [downloading, setDownloading] = useState(null)
```

**Add below** (paste at the start of the line **after** it)

```jsx
  const [search, setSearch] = useState('')
  const shown = files.filter(f => `${f.path} ${f.kind}`.toLowerCase().includes(search.trim().toLowerCase()))
  const size = files.reduce((sum, f) => sum + f.size_bytes, 0)
```

### 2. Show the size and the box

**Find** · [open line 108](../../../frontend/src/features/jobs/StudioPanels.jsx#L108)

```jsx
        {problem && <Alert onClose={() => setProblem(null)}>{problem}</Alert>}
```

**Add above** (paste at the start of the found line)

```jsx
        {files.length > 0 && <div className="between" style={{ margin: '10px 0' }}>
          <input type="search" className="input" placeholder="Search files…" aria-label="Search files" value={search} onChange={e => setSearch(e.target.value)} />
          <b style={{ whiteSpace: 'nowrap' }}>{fileSize(size)} total</b>
        </div>}
```

### 3. Use the filtered list

**Find** · [open line 112](../../../frontend/src/features/jobs/StudioPanels.jsx#L112)

```jsx
        {files.map(file => (
```

**Replace it with**

```jsx
        {shown.map(file => (
```

---

Search words: total file size; search files; filter outputs; number of files; checkpoints only

<!-- made by _build/build.py, edits here are lost -->
