# Ready-made UI parts and CSS classes

[Index](../00%20INDEX.md) · Learn

## Components from `core/ui.jsx`

```jsx
import { Alert, Confirm, CopyButton, Empty, Loading, StatusBadge, Switch } from '../../core/ui'

<Alert>{problem}</Alert>                              {/* red; hidden when empty */}
<Alert kind="ok">Saved.</Alert>                       {/* ok green · warn orange · info blue */}
<Loading label="Loading jobs…" />
<Empty title="No jobs yet">Create your first job.</Empty>
<StatusBadge status="running" />
<Switch on={open} onChange={setOpen} label="Open" />
<CopyButton text="hello" label="Copy" />
{asking && (
  <Confirm title="Delete it?" danger confirmLabel="Delete" onCancel={() => setAsking(false)} onConfirm={remove}>
    <p>This cannot be undone.</p>
  </Confirm>
)}
```

## Classes

| Need | Code |
|---|---|
| buttons | `btn btn-primary`, `btn btn-outline`, `btn btn-ghost`, `btn btn-danger`; add `btn-sm`, `btn-lg` or `btn-block` |
| white box | `card`; table box: `panel` |
| space between children | `card stack` |
| columns | `grid cols-2`, `grid cols-3`, `grid cols-4` |
| left and right | `between` |
| in a row | `row gap-sm` |
| inputs | `input`, `select`, `input-group` with `<span className="prefix">৳</span>` |
| label with input | `<div className="field"><label>…</label><input className="input" /></div>` |
| number card | `<div className="kpi"><div className="label">Jobs</div><div className="val">5</div></div>` |
| round filter button | `chip sm`, selected: `chip sm on` |
| coloured label | `badge ok`, `badge busy`, `badge err`, `badge info`, `badge off` |
| small heading | `section-title` |
| grey text | `muted`, help text: `help` |
| table | `<div className="panel table-wrap"><table className="table">…` |
| page heading | `<div className="page-head"><div><h1>Title</h1><p>Text</p></div></div>` |

---

Search words: css class button card table badge alert modal popup grid layout style component ui kit

<!-- made by _build/build.py, edits here are lost -->
