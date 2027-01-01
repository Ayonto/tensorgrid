# Add a new page with a tab in the top bar

[Index](../00%20INDEX.md) · Any feature · Frontend

Create one new folder. The project finds it by itself, adds the tab and the address. You do not edit App.jsx.

## frontend/src/features/insights/index.jsx

### 1. Create this new file (the folder is new too)

**New file** `frontend/src/features/insights/index.jsx`

```jsx
import Insights from './Insights'

// capability: who may open it ('researcher' = every user, 'host', 'admin').  order: position of the tab.
export const routes = [
  { path: '/insights', element: <Insights />, capability: 'researcher', nav: { label: 'Insights', order: 35 } },
]
```

## frontend/src/features/insights/Insights.jsx

### 2. Create the page

**New file** `frontend/src/features/insights/Insights.jsx`

```jsx
import { Link } from 'react-router-dom'
import { useAuth } from '../../core/auth'
import { bdt } from '../../core/format'
import { Alert, Empty, Loading } from '../../core/ui'
import { useFetch } from '../../core/useFetch'

export default function Insights() {
  const { user } = useAuth()
  const { data: nodes, error, loading } = useFetch('/nodes?sort=price_asc')

  return (
    <>
      <div className="page-head">
        <div><h1>Insights</h1><p>Hello {user.full_name}. These are the cheapest GPUs.</p></div>
      </div>
      <Alert>{error}</Alert>
      <div className="panel table-wrap">
        {loading && <Loading />}
        {nodes?.length === 0 && <Empty title="Nothing here yet">No GPU is listed.</Empty>}
        {nodes?.length > 0 && (
          <table className="table">
            <thead><tr><th>GPU</th><th>VRAM</th><th>Price / hr</th><th /></tr></thead>
            <tbody>{nodes.slice(0, 5).map((n) => (
              <tr key={n.id}>
                <td className="t-main">{n.gpu_model}</td>
                <td>{n.vram_gb} GB</td>
                <td>{bdt(n.hourly_rate)}</td>
                <td><Link className="btn btn-outline btn-sm" to={`/marketplace/${n.id}`}>Open</Link></td>
              </tr>
            ))}</tbody>
          </table>
        )}
      </div>
    </>
  )
}
```

## Check it

The tab appears without a restart. If not, press F5.

## How to explain it

`registry.js` uses `import.meta.glob('../features/*/index.jsx')` to collect the `routes` of every feature folder. That is how three members could add pages without changing the same file.

---

Search words: new page; add tab; navigation; menu; route; new screen; add link in navbar

<!-- made by _build/build.py, edits here are lost -->
