# Export a table to CSV (Excel)

[Index](../00%20INDEX.md) · F8 Job Submission · Frontend

A reusable helper plus a button that downloads the jobs you currently see.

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

## frontend/src/features/jobs/MyJobs.jsx

### 2. Import it

**Find** · [open line 5](../../../frontend/src/features/jobs/MyJobs.jsx#L5)

```jsx
import { useFetch } from '../../core/useFetch'
```

**Add below** (paste at the start of the line **after** it)

```jsx
import { downloadCsv } from '../../core/csv'
```

### 3. Add the button

**Find** · [open line 39](../../../frontend/src/features/jobs/MyJobs.jsx#L39)

```jsx
          <Link className="btn btn-outline" to="/jobs/queue">Job queue</Link>
```

**Add above** (paste at the start of the found line)

```jsx
          <button className="btn btn-outline" disabled={!visible.length} onClick={() => downloadCsv('my-jobs.csv',
            visible.map((j) => ({ id: j.id, name: j.name, gpu: j.node_gpu_model, status: j.status, seconds: j.duration_seconds, finished: j.finished_at })))}>Export CSV</button>
```

## Change it for another question

For My Nodes, import the same helper in MyNodes.jsx and call it with `list.map((n) => ({ gpu: n.gpu_model, vram: n.vram_gb, rate: n.hourly_rate, status: n.status }))`. Never export `agent_api_key`.

---

Search words: export CSV; download excel; export jobs; download report; export nodes

<!-- made by _build/build.py, edits here are lost -->
