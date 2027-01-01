# Add a description to a workspace (new column)

[Index](../00%20INDEX.md) · F6 Google Drive Workspaces · Database · API · Backend · Frontend

The pattern for every new workspace field: database, schema, endpoint, form and page.

## backend/models.py

### 1. Add the column

**Find** · [open line 432](../../../backend/models.py#L432)

```python
    drive_folder_path = Column(String(500), nullable=True)      # "My Drive / research / resnet"
```

**Add below** (paste at the start of the line **after** it)

```python
    description = Column(String(300), nullable=True)
```

### 2. Add it to the existing table

**Run in a terminal.** The script says which database it will change, then asks you.

```powershell
cd G:\Tensorgrid\backend
python ..\JUNU-docs\templates\add_column.py workspaces description "VARCHAR(300)"
```

## backend/schemas.py

### 3. Accept it in the request

**Find** · [open line 523](../../../backend/schemas.py#L523)

```python
    folder_id: str = Field(min_length=1, max_length=128)
```

**Add below** (paste at the start of the line **after** it)

```python
    description: str | None = Field(default=None, max_length=300)
```

## backend/routers/drive_workspaces.py

### 4. Save it

**Find** · [open line 194](../../../backend/routers/drive_workspaces.py#L194)

```python
                   drive_folder_path=path[:500])
```

**Replace it with**

```python
                   drive_folder_path=path[:500], description=(payload.description or "").strip() or None)
```

### 5. Send it to the page

**Find** · [open line 94](../../../backend/routers/drive_workspaces.py#L94)

```python
        "drive_folder_path": ws.drive_folder_path,
```

**Add below** (paste at the start of the line **after** it)

```python
        "description": ws.description,
```

## frontend/src/features/drive/FolderPicker.jsx

### 6. Remember the text

**Find** · [open line 10](../../../frontend/src/features/drive/FolderPicker.jsx#L10)

```jsx
  const [name, setName] = useState('')
```

**Add below** (paste at the start of the line **after** it)

```jsx
  const [description, setDescription] = useState('')
```

### 7. Send it

**Find** · [open line 28](../../../frontend/src/features/drive/FolderPicker.jsx#L28)

```jsx
body: { folder_id: here.id, name: name.trim() || null } }))
```

**Replace it with**

```jsx
body: { folder_id: here.id, name: name.trim() || null, description } }))
```

### 8. Draw the box

**Find** · [open line 65](../../../frontend/src/features/drive/FolderPicker.jsx#L65)

```jsx
        <div className="actions">
```

**Add above** (paste at the start of the found line)

```jsx
        <div className="field" style={{ marginTop: 14, marginBottom: 0 }}>
          <label htmlFor="ws-description">Description (optional)</label>
          <textarea id="ws-description" className="input" rows="2" maxLength={300} value={description}
            onChange={(e) => setDescription(e.target.value)} />
        </div>
```

## frontend/src/features/drive/Workspaces.jsx

### 9. Show it

**Find** · [open line 189](../../../frontend/src/features/drive/Workspaces.jsx#L189)

```jsx
            <div className="path muted" style={{ marginTop: 4 }}>{ws.drive_folder_path}</div>
```

**Add below** (paste at the start of the line **after** it)

```jsx
            {ws.description && <p style={{ margin: '6px 0 0' }}>{ws.description}</p>}
```

## Database

Restart the backend after changing `models.py`. On the hosted database this adds a table or column that your team and the live website share. Practise with the practice database first: [Run the project locally](../1%20Start/Run%20the%20project%20locally.md).

---

Search words: new field; description; note; comment; text box; workspace details; add column

<!-- made by _build/build.py, edits here are lost -->
