# Add a new field to a GPU without changing the old table

[Index](../00%20INDEX.md) · F1 Marketplace and Nodes · Database · API · Backend · Frontend

The same Location field, but stored in a new one-to-one table. `create_all` makes new tables by itself, so no ALTER TABLE is needed. This is how the project stores the training folder.

## backend/models.py

### 1. Create the new table

**Find** · [open line 242](../../../backend/models.py#L242)

```python
class Rental(Base):
```

**Add above** (paste at the start of the found line)

```python
class NodeExtra(Base):
    """Extra listing details. A separate table, so the nodes table does not change."""
    __tablename__ = "node_extras"

    node_id = Column(Integer, ForeignKey("nodes.id"), primary_key=True)
    location = Column(String(100), nullable=True)


```

### 2. Connect it to Node

**Find** · [open line 156](../../../backend/models.py#L156)

```python
    host = relationship("User", back_populates="nodes", foreign_keys=[host_id])
```

**Add below** (paste at the start of the line **after** it)

```python
    extra = relationship("NodeExtra", uselist=False, lazy="selectin", cascade="all, delete-orphan")
```

### 3. Make node.location read and write the new table

**Find** · [open line 183](../../../backend/models.py#L183)

```python
    def _set_disk(self, field, value):
```

**Add above** (paste at the start of the found line)

```python
    @property
    def location(self):
        return self.extra.location if self.extra else None

    @location.setter
    def location(self, value):
        if self.extra is None:
            self.extra = NodeExtra()
        self.extra.location = value

```

## backend/schemas.py

### 4. Accept it when a node is created

**Find** · [open line 55](../../../backend/schemas.py#L55)

```python
    accept_new_rentals: bool = True
```

**Add above** (paste at the start of the found line)

```python
    location: str = Field(default="", max_length=100)
```

### 5. Accept it when a node is edited

**Find** · [open line 70](../../../backend/schemas.py#L70)

```python
    python_versions: list[str] | None = Field(default=None, min_length=1, max_length=10)
```

**Add below** (paste at the start of the line **after** it)

```python
    location: str | None = Field(default=None, max_length=100)
```

### 6. Allow the API to return it

**Find** · [open line 96](../../../backend/schemas.py#L96)

```python
    verification_status: Literal["pending", "verified", "mismatch"]
```

**Add above** (paste at the start of the found line)

```python
    location: str = ""
```

## backend/routers/nodes.py

### 7. Put it in the answer

**Find** · [open line 61](../../../backend/routers/nodes.py#L61)

```python
        "free_disk_gb": node.free_disk_gb,
```

**Add below** (paste at the start of the line **after** it)

```python
        "location": node.location or "",
```

### 8. Save it for a new node

**Find** · [open line 182](../../../backend/routers/nodes.py#L182)

```python
        free_disk_gb=payload.free_disk_gb,
```

**Add below** (paste at the start of the line **after** it)

```python
        location=payload.location,
```

## frontend/src/features/marketplace/NodeForm.jsx

### 9. Starting value

**Find** · [open line 9](../../../frontend/src/features/marketplace/NodeForm.jsx#L9)

```jsx
const EMPTY = {
```

**Add below** (paste at the start of the line **after** it)

```jsx
  location: '',
```

### 10. Send it to the API

**Find** · [open line 43](../../../frontend/src/features/marketplace/NodeForm.jsx#L43)

```jsx
    free_disk_gb: Number(v.free_disk_gb),
```

**Add below** (paste at the start of the line **after** it)

```jsx
    location: v.location.trim(),
```

### 11. Draw the input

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

### 12. Show it on the GPU page

**Find** · [open line 51](../../../frontend/src/features/marketplace/NodeDetail.jsx#L51)

```jsx
              <Spec k="CPU cores" v={node.cpu_cores} />
```

**Add above** (paste at the start of the found line)

```jsx
              <Spec k="Location" v={node.location || 'Not set'} />
```

## frontend/src/features/marketplace/Marketplace.jsx

### 13. Show it on the card

**Find** · [open line 38](../../../frontend/src/features/marketplace/Marketplace.jsx#L38)

```jsx
        <VerificationBadge status={node.verification_status} />
```

**Add above** (paste at the start of the found line)

```jsx
        {node.location && <span>· {node.location}</span>}
```

## Check it

Restart the backend. The table `node_extras` is created at start. Everything else is the same as the column version.

## How to explain it

`create_all()` creates missing tables but never alters existing ones. A one-to-one table avoids a migration on the shared database. The `@property` hides this, so the rest of the code just uses `node.location`.

## Database

Restart the backend after changing `models.py`. On the hosted database this adds a table or column that your team and the live website share. Practise with the practice database first: [Run the project locally](../1%20Start/Run%20the%20project%20locally.md).

---

Search words: new field without alter table; separate table; one to one table; relationship; no migration; extra table

<!-- made by _build/build.py, edits here are lost -->
