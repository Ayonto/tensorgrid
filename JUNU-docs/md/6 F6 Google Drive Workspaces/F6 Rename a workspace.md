# Rename a workspace

[Index](../00%20INDEX.md) · F6 Google Drive Workspaces · API · Backend · Frontend

A new endpoint and a popup with one input. The Drive folder keeps its name.

## backend/schemas.py

### 1. Describe the request

**Find** · [open line 527](../../../backend/schemas.py#L527)

```python
class WorkspaceMarks(BaseModel):
```

**Add above** (paste at the start of the found line)

```python
class WorkspaceRename(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    name: str = Field(min_length=1, max_length=120)


```

## backend/routers/drive_workspaces.py

### 2. Import it

**Find** · [open line 32](../../../backend/routers/drive_workspaces.py#L32)

```python
from schemas import DriveConnect, WorkspaceCreate, WorkspaceMarks
```

**Replace it with**

```python
from schemas import DriveConnect, WorkspaceCreate, WorkspaceMarks, WorkspaceRename
```

### 3. Add the endpoint

**Find** · [open line 216](../../../backend/routers/drive_workspaces.py#L216)

```python
@router.put("/workspaces/{workspace_id}/marks", summary="Mark the training script and the config file")
```

**Add above** (paste at the start of the found line)

```python
@router.patch("/workspaces/{workspace_id}", summary="Rename a workspace (Drive is untouched)")
def rename_workspace(workspace_id: int, payload: WorkspaceRename, db: Session = Depends(get_db),
                     user: User = Depends(get_current_user)):
    ws = _workspace(db, user, workspace_id)
    ws.name = payload.name
    db.commit()
    db.refresh(ws)
    return _ws_out(ws)


```

## frontend/src/features/drive/Workspaces.jsx

### 4. Let the detail tell the page about a change

**Find** · [open line 153](../../../frontend/src/features/drive/Workspaces.jsx#L153)

```jsx
function WorkspaceDetail({ id, onRemoved, onError }) {
```

**Replace it with**

```jsx
function WorkspaceDetail({ id, onRemoved, onError, onRenamed }) {
  const [name, setName] = useState(null)          // null = popup closed
  const rename = async () => {
    setBusy(true)
    try {
      const out = await api(`/workspaces/${id}`, { method: 'PATCH', body: { name } })
      setData((d) => ({ ...d, name: out.name }))
      setName(null)
      onRenamed()
    } catch (e) {
      onError(e.message)
    } finally {
      setBusy(false)
    }
  }
```

### 5. Add the button

**Find** · [open line 195](../../../frontend/src/features/drive/Workspaces.jsx#L195)

```jsx
            <button className="btn btn-ghost btn-sm" onClick={() => setRemoving(true)}>Remove</button>
```

**Add above** (paste at the start of the found line)

```jsx
            <button className="btn btn-ghost btn-sm" onClick={() => setName(ws.name)}>Rename</button>
```

### 6. Add the popup

**Find** · [open line 205](../../../frontend/src/features/drive/Workspaces.jsx#L205)

```jsx
      {removing && (
```

**Add above** (paste at the start of the found line)

```jsx
      {name !== null && (
        <Confirm title="Rename workspace" confirmLabel="Save name" busy={busy} disabled={!name.trim()}
          onConfirm={rename} onCancel={() => setName(null)}>
          <input className="input" aria-label="Workspace name" maxLength={120} value={name} onChange={(e) => setName(e.target.value)} />
        </Confirm>
      )}
```

### 7. Load the list again after a change

**Find** · [open line 285](../../../frontend/src/features/drive/Workspaces.jsx#L285)

```jsx
                <WorkspaceDetail key={selected.id} id={selected.id} onError={setErr}
```

**Replace it with**

```jsx
                <WorkspaceDetail key={selected.id} id={selected.id} onError={setErr} onRenamed={list.reload}
```

## How to explain it

Results in Drive are saved under "TensorGrid results / workspace name". After renaming, new results go to a new folder. Old results stay where they are and still work, because the database saves the Drive id of each file.

---

Search words: rename workspace; edit workspace name; change name; patch; update; edit button

<!-- made by _build/build.py, edits here are lost -->
