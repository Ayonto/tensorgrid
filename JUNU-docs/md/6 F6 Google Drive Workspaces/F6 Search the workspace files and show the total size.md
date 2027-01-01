# Search the workspace files and show the total size

[Index](../00%20INDEX.md) · F6 Google Drive Workspaces · Frontend

A search box above the file table. The list is already in the browser.

## frontend/src/features/drive/Workspaces.jsx

### 1. Remember the text and filter the list

**Find** · [open line 58](../../../frontend/src/features/drive/Workspaces.jsx#L58)

```jsx
  const isConfig = (f) => ws.config_types.includes(ext(f.path))
```

**Add below** (paste at the start of the line **after** it)

```jsx
  const [query, setQuery] = useState('')
  const shown = ws.files.filter((f) => f.path.toLowerCase().includes(query.trim().toLowerCase()))
  const total = ws.files.reduce((sum, f) => sum + f.size, 0)
```

### 2. Draw the box

**Find** · [open line 61](../../../frontend/src/features/drive/Workspaces.jsx#L61)

```jsx
      <div className="panel-head"><h3>Files</h3>
```

**Replace it with**

```jsx
      <div className="panel-head"><h3>Files</h3>
        <label className="search actions"><input type="search" placeholder="File name…" aria-label="Search files"
          value={query} onChange={(e) => setQuery(e.target.value)} /></label>
```

### 3. Show the total size

**Find** · [open line 62](../../../frontend/src/features/drive/Workspaces.jsx#L62)

```jsx
{ws.truncated ? ' (first 1000 shown)' : ''}</span>
```

**Replace it with**

```jsx
{ws.truncated ? ' (first 1000 shown)' : ''} · {fileSize(total)}</span>
```

### 4. Show the filtered list

**Find** · [open line 71](../../../frontend/src/features/drive/Workspaces.jsx#L71)

```jsx
              {ws.files.map((f) => {
```

**Replace it with**

```jsx
              {shown.length === 0 && <tr><td colSpan="4" className="muted">No file matches “{query}”.</td></tr>}
              {shown.map((f) => {
```

---

Search words: search files; filter files; find file; total size; number of files; file type filter

<!-- made by _build/build.py, edits here are lost -->
