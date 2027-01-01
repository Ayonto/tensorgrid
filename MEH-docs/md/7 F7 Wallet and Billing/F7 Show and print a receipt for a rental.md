# Show and print a receipt for a rental

[Index](../00%20INDEX.md) · F7 Wallet and Billing · Frontend

A new page shows one finished rental as a receipt. The print button of the browser can also save it as PDF.

## frontend/src/features/rentals/Receipt.jsx

### 1. Create this new file

**New file** `frontend/src/features/rentals/Receipt.jsx`

```jsx
import { Link, useParams } from 'react-router-dom'
import { bdt, dateTime } from '../../core/format'
import { Alert, Loading, StatusBadge } from '../../core/ui'
import { useFetch } from '../../core/useFetch'

const Line = ({ label, children }) => <div className="between"><span className="muted">{label}</span><b className="num">{children}</b></div>

export default function Receipt() {
  const { rentalId } = useParams()
  const { data: r, error } = useFetch('/rentals/' + rentalId)
  if (error) return <Alert>{error}</Alert>
  if (!r) return <Loading />
  const open = ['active', 'requested'].includes(r.status)
  return <>
    <div className="breadcrumb"><Link to="/rentals"><b>Rentals</b></Link> / Receipt</div>
    <div className="card stack" style={{ maxWidth: 520 }}>
      <div className="between"><h1 style={{ fontSize: 22 }}>Receipt · Rental #{r.id}</h1><StatusBadge status={r.status} /></div>
      {open && <Alert kind="warn">This rental is not finished. The final amount can change.</Alert>}
      <Line label="GPU">{r.node_gpu_model}</Line>
      <Line label="Host">{r.host_name}</Line>
      <Line label="Started">{dateTime(r.started_at)}</Line>
      <Line label="Booked">{r.hours} h × {bdt(r.locked_rate)}</Line>
      <Line label="Held in escrow">{bdt(r.max_cost)}</Line>
      <Line label="Used">{r.used_minutes} min</Line>
      <div className="divider" />
      <Line label="Charged">{bdt(r.actual_cost)}</Line>
      <Line label="Returned to the wallet">{open ? '—' : bdt(r.max_cost - r.actual_cost)}</Line>
      <p className="help">Test payment. No real money was transferred.</p>
      <button className="btn btn-primary" onClick={() => window.print()}>Print or save as PDF</button>
    </div>
  </>
}
```

## frontend/src/features/rentals/index.jsx

### 2. Import the page

**Find** · [open line 8](../../../frontend/src/features/rentals/index.jsx#L8)

```jsx
import HostRentals from './HostRentals'
```

**Add below** (paste at the start of the line **after** it)

```jsx
import Receipt from './Receipt'
```

### 3. Give it an address

**Find** · [open line 83](../../../frontend/src/features/rentals/index.jsx#L83)

```jsx
  { path: '/rentals', element: <MyRentals />, capability: 'researcher', nav: { label: 'Rentals', order: 20 } },
```

**Add below** (paste at the start of the line **after** it)

```jsx
  { path: '/rentals/:rentalId/receipt', element: <Receipt />, capability: 'researcher' },
```

### 4. Add the link to finished rentals

**Find** · [open line 69](../../../frontend/src/features/rentals/index.jsx#L69)

```jsx
            <td className="right-align row-actions">
```

**Add below** (paste at the start of the line **after** it)

```jsx
              {!open && <Link className="btn btn-ghost btn-sm" to={'/rentals/' + r.id + '/receipt'}>Receipt</Link>}
```

## Check it

Open Rentals and press Receipt beside a completed rental.

## How to explain it

The page needs no new endpoint. `GET /rentals/{id}` already checks that only the renter, the host or an admin can read a rental.

---

Search words: receipt; invoice; bill; print; pdf; payment details; statement for one rental; download invoice

<!-- made by _build/build.py, edits here are lost -->
