# Draw a bar chart without a library

[Index](../00%20INDEX.md) · Any feature · Frontend

A small reusable bar chart. The example shows jobs by status on My Jobs.

## frontend/src/core/BarChart.jsx

### 1. Create this new file

**New file** `frontend/src/core/BarChart.jsx`

```jsx
// <BarChart title="Jobs" data={[['completed', 4], ['failed', 1]]} />
export default function BarChart({ title, data, unit = '' }) {
  const max = Math.max(...data.map(([, value]) => value), 1)
  return (
    <div className="card" role="img" aria-label={title}>
      <div className="section-title">{title}</div>
      {data.map(([label, value]) => (
        <div key={label} style={{ display: 'grid', gridTemplateColumns: '120px 1fr 60px', gap: 10, alignItems: 'center', marginBottom: 8 }}>
          <span className="muted">{label}</span>
          <span style={{ height: 14, borderRadius: 4, background: 'var(--accent)', width: `${(100 * value) / max}%` }} />
          <b>{value}{unit}</b>
        </div>
      ))}
    </div>
  )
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
import BarChart from '../../core/BarChart'
```

### 3. Count the jobs and draw the chart

**Find** · [open line 43](../../../frontend/src/features/jobs/MyJobs.jsx#L43)

```jsx
      <div className="filterbar jobs-filters" aria-label="Filter by status">
```

**Add above** (paste at the start of the found line)

```jsx
      {jobs.length > 0 && (
        <div style={{ marginBottom: 18 }}>
          <BarChart title="Jobs by status" data={filters.slice(1)
            .map((name) => [name, jobs.filter((j) => j.status === name).length]).filter(([, count]) => count > 0)} />
        </div>
      )}
```

## Change it for another question

Prices in the marketplace: `<BarChart title="Price per hour" unit=" ৳" data={nodes.map((n) => [n.gpu_model, n.hourly_rate])} />`.

---

Search words: bar chart; graph; chart; price chart; visualization; statistics chart

<!-- made by _build/build.py, edits here are lost -->
