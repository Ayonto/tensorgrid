# Download the telemetry history as CSV

[Index](../00%20INDEX.md) · F5 Worker and Telemetry · Frontend

A button beside the time ranges downloads the points you see. It includes a small helper that works for every table.

## frontend/src/core/csv.js

### 1. Create this new file

**New file** `frontend/src/core/csv.js`

```js
// Download a list of objects as a CSV file that Excel can open.
export function downloadCsv(filename, rows) {
  if (!rows.length) return
  const clean = (v) => {
    let s = v == null ? '' : String(v)
    if (/^[=+\-@]/.test(s)) s = `'${s}`          // Excel must not run text as a formula
    return `"${s.replace(/"/g, '""')}"`
  }
  const head = Object.keys(rows[0])
  const lines = [head, ...rows.map((r) => head.map((k) => r[k]))].map((line) => line.map(clean).join(','))
  const link = document.createElement('a')
  link.href = URL.createObjectURL(new Blob(['\uFEFF' + lines.join('\n')], { type: 'text/csv;charset=utf-8' }))
  link.download = filename
  link.click()
  setTimeout(() => URL.revokeObjectURL(link.href), 1000)
}
```

## frontend/src/features/telemetry/Telemetry.jsx

### 2. Import the helper

**Find** · [open line 7](../../../frontend/src/features/telemetry/Telemetry.jsx#L7)

```jsx
import LineChart from './LineChart'
```

**Add above** (paste at the start of the found line)

```jsx
import { downloadCsv } from '../../core/csv'
```

### 3. Add the button

**Find** · [open line 160](../../../frontend/src/features/telemetry/Telemetry.jsx#L160)

```jsx
                <div className="actions filterbar">
```

**Add below** (paste at the start of the line **after** it)

```jsx
                  <button type="button" className="btn btn-outline btn-sm" disabled={!history.length}
                    onClick={() => downloadCsv(`node-${node.id}-telemetry.csv`, detail.data.history)}>Export CSV</button>
```

## Change it for another question

For another table, import the same helper and call it with a list of objects, for example the blocked accesses: `downloadCsv('blocked.csv', items)`. Never export worker keys.

---

Search words: export telemetry; download csv; excel report; export history; save chart data

<!-- made by _build/build.py, edits here are lost -->
