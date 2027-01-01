# Highlight errors and count them

[Index](../00%20INDEX.md) · F9 Training Studio · Frontend

Lines that contain "error", "exception" or "traceback" become red, and a badge shows how many there are.

## frontend/src/features/jobs/Terminal.jsx

### 1. Describe an error line

**Find** · [open line 7](../../../frontend/src/features/jobs/Terminal.jsx#L7)

```jsx
const PAGE = 300
```

**Add below** (paste at the start of the line **after** it)

```jsx
const isError = row => /error|exception|traceback/i.test(row.text)
```

### 2. Show the count

**Find** · [open line 86](../../../frontend/src/features/jobs/Terminal.jsx#L86)

```jsx
        <h3>{live ? 'Live terminal' : 'Execution log'}</h3>
```

**Add below** (paste at the start of the line **after** it)

```jsx
        {rows.some(isError) && <span className="badge err">{rows.filter(isError).length} error lines</span>}
```

### 3. Colour the text

**Find** · [open line 107](../../../frontend/src/features/jobs/Terminal.jsx#L107)

```jsx
<span>{row.text}</span>
```

**Replace it with**

```jsx
<span style={isError(row) ? { color: '#ff8e8e', fontWeight: 600 } : undefined}>{row.text}</span>
```

---

Search words: highlight error; red text; count errors; warning lines; color log

<!-- made by _build/build.py, edits here are lost -->
