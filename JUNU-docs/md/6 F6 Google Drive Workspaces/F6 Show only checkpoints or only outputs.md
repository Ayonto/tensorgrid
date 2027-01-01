# Show only checkpoints or only outputs

[Index](../00%20INDEX.md) · F6 Google Drive Workspaces · Frontend

Three buttons above the saved files: All, Checkpoints, Outputs.

## frontend/src/features/drive/Workspaces.jsx

### 1. Remember the choice and filter

**Find** · [open line 107](../../../frontend/src/features/drive/Workspaces.jsx#L107)

```jsx
  const [busyId, setBusyId] = useState(null)
```

**Add below** (paste at the start of the line **after** it)

```jsx
  const [kind, setKind] = useState('')
  const shown = (data || []).map((row) => ({ ...row, files: row.files.filter((f) => !kind || f.kind === kind) }))
    .filter((row) => !kind || row.files.length > 0)
```

### 2. Draw the buttons

**Find** · [open line 122](../../../frontend/src/features/drive/Workspaces.jsx#L122)

```jsx
      {loading && !data && <Loading />}
      {data && data.length === 0 && (
```

**Replace it with**

```jsx
      <div className="filterbar" style={{ padding: '12px 18px 0' }}>
        {[['', 'All'], ['checkpoint', 'Checkpoints'], ['output', 'Outputs']].map(([value, label]) => (
          <button key={label} type="button" className={`chip sm${kind === value ? ' on' : ''}`} aria-pressed={kind === value}
            onClick={() => setKind(value)}>{label}</button>
        ))}
      </div>
      {loading && !data && <Loading />}
      {data && data.length === 0 && (
```

### 3. Show the filtered list

**Find** · [open line 126](../../../frontend/src/features/drive/Workspaces.jsx#L126)

```jsx
      {data?.map(({ job, files }) => (
```

**Replace it with**

```jsx
      {shown.map(({ job, files }) => (
```

---

Search words: filter results; only checkpoints; only outputs; tabs; results filter; hide empty jobs

<!-- made by _build/build.py, edits here are lost -->
