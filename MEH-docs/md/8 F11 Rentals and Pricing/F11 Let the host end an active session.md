# Let the host end an active session

[Index](../00%20INDEX.md) · F11 Rentals and Pricing · Frontend

The endpoint `POST /rentals/{id}/complete` already accepts the host. Only the button is missing.

## frontend/src/features/rentals/HostRentals.jsx

### 1. Show the right message afterwards

**Find** · [open line 62](../../../frontend/src/features/rentals/HostRentals.jsx#L62)

```jsx
      onUpdate(result.status === 'active' ? 'Rental #' + result.id + ' is active at ' + bdt(result.locked_rate) + '/hr.' :
```

**Replace it with**

```jsx
      onUpdate(action.kind === 'complete' ? 'Rental #' + result.id + ' ended. You earned ' + bdt(result.actual_cost) + '.' :
        result.status === 'active' ? 'Rental #' + result.id + ' is active at ' + bdt(result.locked_rate) + '/hr.' :
```

### 2. Add a heading for the button column

**Find** · [open line 92](../../../frontend/src/features/rentals/HostRentals.jsx#L92)

```jsx
<th>Est. earnings</th><th>Status</th></tr></thead>
```

**Replace it with**

```jsx
<th>Est. earnings</th><th>Status</th><th aria-label="Actions" /></tr></thead>
```

### 3. Add the button

**Find** · [open line 99](../../../frontend/src/features/rentals/HostRentals.jsx#L99)

```jsx
            <td data-label="Status"><span className="badge ok"><span className="dot" />Running</span></td>
```

**Add below** (paste at the start of the line **after** it)

```jsx
            <td className="row-actions"><button className="btn btn-ghost btn-sm"
              onClick={() => setAction({ rental: r, kind: 'complete' })}>End session</button></td>
```

### 4. Ask before ending

**Find** · [open line 107](../../../frontend/src/features/rentals/HostRentals.jsx#L107)

```jsx
    {action && <Confirm title={accept ? 'Accept this rental?' : 'Decline this request?'}
```

**Replace it with**

```jsx
    {action?.kind === 'complete' && <Confirm title="End this session?" confirmLabel="End now" danger busy={busy}
      onConfirm={respond} onCancel={() => !busy && setAction(null)}>
      <p>{action.rental.renter_name} loses access and running jobs are interrupted. You are paid for the confirmed minutes only.</p>
    </Confirm>}
    {action && action.kind !== 'complete' && <Confirm title={accept ? 'Accept this rental?' : 'Decline this request?'}
```

## How to explain it

The server already allowed renter, host and admin. It bills only to the last valid report and returns the rest of the escrow, as for every early end.

---

Search words: host stop rental; end session; kick renter; terminate; cancel active rental host; end button

<!-- made by _build/build.py, edits here are lost -->
