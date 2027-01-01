# Let the researcher write a message to the host

[Index](../00%20INDEX.md) · F11 Rentals and Pricing · Database · API · Backend · Frontend

A text box in the booking form. The host sees the text under the request. This is the pattern for every new field in the booking form.

## backend/models.py

### 1. Add the column

**Find** · [open line 258](../../../backend/models.py#L258)

```python
    escrow_txn_id = Column(Integer, nullable=True)
```

**Add below** (paste at the start of the line **after** it)

```python
    note = Column(String(300), nullable=True)
```

### 2. Add it to the existing table

**Run in a terminal.** The script says which database it will change, then asks you.

```powershell
cd G:\Tensorgrid\backend
python ..\MEH-docs\templates\add_column.py rentals note "VARCHAR(300)"
```

## backend/schemas.py

### 3. Accept it in the request

**Find** · [open line 222](../../../backend/schemas.py#L222)

```python
    expected_auto_accept: bool | None = None
```

**Add below** (paste at the start of the line **after** it)

```python
    note: str | None = Field(default=None, max_length=300)
```

### 4. Send it in the answer

**Find** · [open line 261](../../../backend/schemas.py#L261)

```python
class RentalOut(BaseModel):
```

**Add below** (paste at the start of the line **after** it)

```python
    note: str | None = None
```

## backend/routers/rentals.py

### 5. Put it in the answer

**Find** · [open line 41](../../../backend/routers/rentals.py#L41)

```python
        "hours": rental.hours,
        "locked_rate": float(rental.locked_rate),
```

**Replace it with**

```python
        "note": rental.note,
        "hours": rental.hours,
        "locked_rate": float(rental.locked_rate),
```

### 6. Save it

**Find** · [open line 131](../../../backend/routers/rentals.py#L131)

```python
        start_mode=payload.start_mode if automatic else "scheduled",
```

**Add below** (paste at the start of the line **after** it)

```python
        note=(payload.note or "").strip() or None,
```

## frontend/src/features/rentals/Booking.jsx

### 7. Remember the text

**Find** · [open line 23](../../../frontend/src/features/rentals/Booking.jsx#L23)

```jsx
  const [busy, setBusy] = useState(false)
```

**Add above** (paste at the start of the found line)

```jsx
  const [note, setNote] = useState('')
```

### 8. Send it

**Find** · [open line 42](../../../frontend/src/features/rentals/Booking.jsx#L42)

```jsx
        node_id: node.id, hours: Number(hours), start_mode: immediate ? 'now' : 'scheduled',
```

**Add below** (paste at the start of the line **after** it)

```jsx
        note,
```

### 9. Draw the box

**Find** · [open line 104](../../../frontend/src/features/rentals/Booking.jsx#L104)

```jsx
        <div className="empty-note booking-note">
```

**Add above** (paste at the start of the found line)

```jsx
        <section className="card field" style={{ margin: 0 }}>
          <label htmlFor="note">Message to the host (optional)</label>
          <textarea className="input" id="note" rows="2" maxLength="300" value={note} disabled={busy} onChange={e => setNote(e.target.value)} />
          <div className="help">{note.length} of 300</div>
        </section>
```

## frontend/src/features/rentals/HostRentals.jsx

### 10. Show it to the host

**Find** · [open line 75](../../../frontend/src/features/rentals/HostRentals.jsx#L75)

```jsx
<small className="muted">#{r.id} · {timeAgo(r.created_at)}</small></td>
```

**Replace it with**

```jsx
<small className="muted">#{r.id} · {timeAgo(r.created_at)}</small>
            {r.note && <div className="help">“{r.note}”</div>}</td>
```

## Check it

As Shahriar, request the GTX 1650 SUPER with a message. Then sign in as Rafiq and open Pricing & Rentals.

## How to explain it

The path of one field: form → JSON → `RentalCreate` checks the length → `Rental` model → database column → `_serialize` and `RentalOut` → the host's page. If `RentalOut` does not have the field, FastAPI removes it from the answer.

## Database

Restart the backend after changing `models.py`. On the hosted database this adds a table or column that your team and the live website share. Practise with the practice database first: [Run the project locally](../1%20Start/Run%20the%20project%20locally.md).

---

Search words: note; comment with request; message to host; purpose; reason for rental; new field booking form; new column

<!-- made by _build/build.py, edits here are lost -->
