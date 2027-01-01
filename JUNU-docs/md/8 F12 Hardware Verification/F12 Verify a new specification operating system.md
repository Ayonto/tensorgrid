# Verify a new specification (operating system)

[Index](../00%20INDEX.md) · F12 Hardware Verification · Database · API · Backend · Frontend

One new field through the whole verification: the host registers it, the worker detects it, the server compares it and the page shows it. Use the same steps for any other specification.

## backend/models.py

### 1. Add the column

**Find** · [open line 141](../../../backend/models.py#L141)

```python
    system_ram_gb = Column(Integer, nullable=False)
```

**Add below** (paste at the start of the line **after** it)

```python
    os_name = Column(String(20), nullable=True)
```

### 2. Add it to the existing table

**Run in a terminal.** The script says which database it will change, then asks you.

```powershell
cd G:\Tensorgrid\backend
python ..\JUNU-docs\templates\add_column.py nodes os_name "VARCHAR(20)"
```

## backend/schemas.py

### 3. Accept it when a node is registered

**Find** · [open line 49](../../../backend/schemas.py#L49)

```python
    system_ram_gb: int = Field(gt=0, le=4096)
```

**Add below** (paste at the start of the line **after** it)

```python
    os_name: Literal["Windows", "Linux", "macOS"] | None = None
```

### 4. Accept it when a node is edited

**Find** · [open line 67](../../../backend/schemas.py#L67)

```python
    system_ram_gb: int | None = Field(default=None, gt=0, le=4096)
```

**Add below** (paste at the start of the line **after** it)

```python
    os_name: Literal["Windows", "Linux", "macOS"] | None = None
```

### 5. Show it to everyone

**Find** · [open line 88](../../../backend/schemas.py#L88)

```python
    system_ram_gb: int
    free_disk_gb: int | None = None
```

**Replace it with**

```python
    system_ram_gb: int
    os_name: str | None = None
    free_disk_gb: int | None = None
```

### 6. Accept it from the worker

**Find** · [open line 437](../../../backend/schemas.py#L437)

```python
    work_path_error: str | None = Field(default=None, max_length=200)
```

**Add below** (paste at the start of the line **after** it)

```python
    os_name: str | None = Field(default=None, max_length=20)
```

## backend/verification.py

### 7. Add it to the compared fields

**Find** · [open line 9](../../../backend/verification.py#L9)

```python
               "free_disk_gb", "python_versions")
INVENTORY_FIELDS = {"cpu_model",
```

**Replace it with**

```python
               "free_disk_gb", "python_versions", "os_name")
INVENTORY_FIELDS = {"os_name", "cpu_model",
```

### 8. Accept old listings and old workers without this value

**Find** · [open line 41](../../../backend/verification.py#L41)

```python
    return advertised == actual
```

**Replace it with**

```python
    if field == "os_name":
        return advertised is None or actual is None or advertised == actual
    return advertised == actual
```

### 9. Read it from the report

**Find** · [open line 88](../../../backend/verification.py#L88)

```python
    mismatches = [field for field, value in registered(node).items()
```

**Add above** (paste at the start of the found line)

```python
    actual["os_name"] = report.os_name
```

## backend/routers/nodes.py

### 10. Save it

**Find** · [open line 180](../../../backend/routers/nodes.py#L180)

```python
        system_ram_gb=payload.system_ram_gb,
```

**Add below** (paste at the start of the line **after** it)

```python
        os_name=payload.os_name,
```

### 11. Send it

**Find** · [open line 60](../../../backend/routers/nodes.py#L60)

```python
        "system_ram_gb": node.system_ram_gb,
```

**Add below** (paste at the start of the line **after** it)

```python
        "os_name": node.os_name,
```

### 12. Allow empty for this field

**Find** · [open line 207](../../../backend/routers/nodes.py#L207)

```python
        if value is None and field != "temperature_limit_c":
```

**Replace it with**

```python
        if value is None and field not in ("temperature_limit_c", "os_name"):
```

## agent/hardware.py

### 13. Detect it on the host's PC

**Find** · [open line 108](../../../agent/hardware.py#L108)

```python
def inventory():
    data = {}
```

**Replace it with**

```python
def inventory():
    data = {"os_name": {"Darwin": "macOS"}.get(platform.system(), platform.system())}
```

## frontend/src/features/marketplace/NodeForm.jsx

### 14. Starting value

**Find** · [open line 10](../../../frontend/src/features/marketplace/NodeForm.jsx#L10)

```jsx
  gpu_model: '', vram_gb: '',
```

**Replace it with**

```jsx
  os_name: '', gpu_model: '', vram_gb: '',
```

### 15. Send it

**Find** · [open line 43](../../../frontend/src/features/marketplace/NodeForm.jsx#L43)

```jsx
    free_disk_gb: Number(v.free_disk_gb),
```

**Add below** (paste at the start of the line **after** it)

```jsx
    os_name: v.os_name || null,
```

### 16. Draw the dropdown

**Find** · [open line 169](../../../frontend/src/features/marketplace/NodeForm.jsx#L169)

```jsx
          <div className="section-title">Training location</div>
```

**Add above** (paste at the start of the found line)

```jsx
          <Field label="Operating system">
            <select className="select" aria-label="Operating system" value={v.os_name} onChange={set('os_name')}>
              <option value="">Not stated</option><option>Windows</option><option>Linux</option><option>macOS</option>
            </select>
          </Field>
```

## frontend/src/features/marketplace/HardwareVerification.jsx

### 17. Show it in the comparison

**Find** · [open line 13](../../../frontend/src/features/marketplace/HardwareVerification.jsx#L13)

```jsx
['python_versions', 'Python versions'],
```

**Replace it with**

```jsx
['python_versions', 'Python versions'],
  ['os_name', 'Operating system'],
```

## How to explain it

Five places belong together: the column, the two schemas, `SPEC_FIELDS`, the worker's `inventory()` and the `fields` list in the page. `SPEC_FIELDS` also decides which edits start a new check.

## Database

Restart the backend after changing `models.py`. On the hosted database this adds a table or column that your team and the live website share. Practise with the practice database first: [Run the project locally](../1%20Start/Run%20the%20project%20locally.md).

---

Search words: new specification; verify another field; operating system; add hardware field; detect storage type; new check; compare more

<!-- made by _build/build.py, edits here are lost -->
