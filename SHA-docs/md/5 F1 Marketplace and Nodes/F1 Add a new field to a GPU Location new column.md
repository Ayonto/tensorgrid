# Add a new field to a GPU (Location), new column

[Index](../00%20INDEX.md) · F1 Marketplace and Nodes · Database · API · Backend · Frontend

A new "Location" box in the node form that is saved in the database and shown on the card and the GPU page. This is the complete path from form to database and back.

## backend/models.py

### 1. Add the column to the model

**Find** · [open line 149](../../../backend/models.py#L149)

```python
    driver_version = Column(String(40), nullable=True)
```

**Add below** (paste at the start of the line **after** it)

```python
    location = Column(String(100), nullable=True)
```

### 2. Add the column to the real table. Run this in a terminal, because create_all never changes an old table.

**Run in a terminal.** The script says which database it will change, then asks you.

```powershell
cd G:\Tensorgrid\backend
python ..\SHA-docs\templates\add_column.py nodes location "VARCHAR(100)"
```

## backend/schemas.py

### 3. Accept it when a node is created

**Find** · [open line 55](../../../backend/schemas.py#L55)

```python
    accept_new_rentals: bool = True
```

**Add above** (paste at the start of the found line)

```python
    location: str = Field(default="", max_length=100)
```

### 4. Accept it when a node is edited

**Find** · [open line 70](../../../backend/schemas.py#L70)

```python
    python_versions: list[str] | None = Field(default=None, min_length=1, max_length=10)
```

**Add below** (paste at the start of the line **after** it)

```python
    location: str | None = Field(default=None, max_length=100)
```

### 5. Allow the API to return it

**Find** · [open line 96](../../../backend/schemas.py#L96)

```python
    verification_status: Literal["pending", "verified", "mismatch"]
```

**Add above** (paste at the start of the found line)

```python
    location: str = ""
```

## backend/routers/nodes.py

### 6. Put it in the answer

**Find** · [open line 61](../../../backend/routers/nodes.py#L61)

```python
        "free_disk_gb": node.free_disk_gb,
```

**Add below** (paste at the start of the line **after** it)

```python
        "location": node.location or "",
```

### 7. Save it for a new node

**Find** · [open line 182](../../../backend/routers/nodes.py#L182)

```python
        free_disk_gb=payload.free_disk_gb,
```

**Add below** (paste at the start of the line **after** it)

```python
        location=payload.location,
```

## frontend/src/features/marketplace/NodeForm.jsx

### 8. Starting value

**Find** · [open line 9](../../../frontend/src/features/marketplace/NodeForm.jsx#L9)

```jsx
const EMPTY = {
```

**Add below** (paste at the start of the line **after** it)

```jsx
  location: '',
```

### 9. Send it to the API

**Find** · [open line 43](../../../frontend/src/features/marketplace/NodeForm.jsx#L43)

```jsx
    free_disk_gb: Number(v.free_disk_gb),
```

**Add below** (paste at the start of the line **after** it)

```jsx
    location: v.location.trim(),
```

### 10. Draw the input

**Find** · [open line 164](../../../frontend/src/features/marketplace/NodeForm.jsx#L164)

```jsx
            <Field label="System RAM (GB)" error={errors.system_ram_gb}>
```

**Add above** (paste at the start of the found line)

```jsx
            <Field label="Location" error={errors.location}>
              <input className={inputCls('location')} value={v.location} onChange={set('location')}
                placeholder="e.g. Dhaka" maxLength={100} aria-label="Location" />
            </Field>
```

## frontend/src/features/marketplace/NodeDetail.jsx

### 11. Show it on the GPU page

**Find** · [open line 51](../../../frontend/src/features/marketplace/NodeDetail.jsx#L51)

```jsx
              <Spec k="CPU cores" v={node.cpu_cores} />
```

**Add above** (paste at the start of the found line)

```jsx
              <Spec k="Location" v={node.location || 'Not set'} />
```

## frontend/src/features/marketplace/Marketplace.jsx

### 12. Show it on the card

**Find** · [open line 38](../../../frontend/src/features/marketplace/Marketplace.jsx#L38)

```jsx
        <VerificationBadge status={node.verification_status} />
```

**Add above** (paste at the start of the found line)

```jsx
        {node.location && <span>· {node.location}</span>}
```

## Check it

Edit a node, type a location, save, and open the GPU page.

## Change it for another question

Number field: model `Column(Integer, nullable=True)`, column type `INTEGER`, schemas `int | None = Field(default=None, ge=0)`, and in `toPayload` use `v.speed === '' ? null : Number(v.speed)`. Then also allow null in `update_node`: `field not in ("temperature_limit_c", "speed")`.

Dropdown field: copy the Python version dropdown from "Add a dropdown filter".

No access to change the table? Use the next recipe (new table) instead.

## How to explain it

One field goes through six places: form → JSON → Pydantic schema (checks it) → SQLAlchemy model → database column → `_serialize` and `NodePublic` → screen. If a field is missing in `NodePublic`, FastAPI silently removes it from the answer.

## Database

Restart the backend after changing `models.py`. On the hosted database this adds a table or column that your team and the live website share. Practise with the practice database first: [Run the project locally](../1%20Start/Run%20the%20project%20locally.md).

---

Search words: add a field; new column; new column in database; add location; add description; add input to form; store extra information; alter table; operating system; brand; internet speed

<!-- made by _build/build.py, edits here are lost -->
