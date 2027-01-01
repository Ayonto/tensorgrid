# Show the content of a file (preview)

[Index](../00%20INDEX.md) · F6 Google Drive Workspaces · API · Backend · Frontend

A click on a file name opens its text in a popup. Only text files up to 200 KB from this workspace are shown.

## backend/routers/drive_workspaces.py

### 1. Add the endpoint

**Find** · [open line 249](../../../backend/routers/drive_workspaces.py#L249)

```python
@router.delete("/workspaces/{workspace_id}", summary="Stop using a folder as a workspace (Drive is untouched)")
```

**Add above** (paste at the start of the found line)

```python
PREVIEW_BYTES = 200_000


@router.get("/workspaces/{workspace_id}/files/{file_id}/preview", summary="Text of one workspace file")
def preview_file(workspace_id: int, file_id: str, db: Session = Depends(get_db),
                 user: User = Depends(get_current_user)):
    ws = _workspace(db, user, workspace_id)
    conn = _require_connection(db, user)
    with _drive_errors(db, conn):
        client = drive.Drive(conn)
        # Only files inside this folder. Otherwise an id could open any file in the user's Drive.
        item = next((f for f in client.walk(ws.drive_folder_id)[0] if f["id"] == file_id), None)
        if item is None or not item["copyable"]:
            raise HTTPException(status_code=404, detail="That file is not in this workspace.")
        if item["size"] > PREVIEW_BYTES:
            raise HTTPException(status_code=413, detail="Only files up to 200 KB can be previewed.")
        data = b"".join(client.download(file_id).iter_content(64 * 1024))
    try:
        return {"path": item["path"], "text": data.decode("utf-8")}
    except UnicodeDecodeError:
        raise HTTPException(status_code=422, detail="This is not a text file.")


```

## frontend/src/features/drive/Workspaces.jsx

### 2. Load the text after a click

**Find** · [open line 58](../../../frontend/src/features/drive/Workspaces.jsx#L58)

```jsx
  const isConfig = (f) => ws.config_types.includes(ext(f.path))
```

**Add below** (paste at the start of the line **after** it)

```jsx
  const [preview, setPreview] = useState(null)
  const open = async (f) => {
    try { setPreview(await api(`/workspaces/${ws.id}/files/${f.id}/preview`)) } catch (e) { setPreview({ path: f.path, text: e.message }) }
  }
```

### 3. Make the file name a button

**Find** · [open line 77](../../../frontend/src/features/drive/Workspaces.jsx#L77)

```jsx
                      <span className="path">{f.path}</span>
                      {script &&
```

**Replace it with**

```jsx
                      <button type="button" className="btn-link path" onClick={() => open(f)}>{f.path}</button>
                      {script &&
```

### 4. Draw the popup

**Find** · [open line 60](../../../frontend/src/features/drive/Workspaces.jsx#L60)

```jsx
    <div className="panel" style={{ marginBottom: 16 }}>
      <div className="panel-head"><h3>Files</h3>
```

**Replace it with**

```jsx
    <div className="panel" style={{ marginBottom: 16 }}>
      {preview && (
        <div className="modal-back" onMouseDown={(e) => e.target === e.currentTarget && setPreview(null)}>
          <div className="modal modal-lg" role="dialog" aria-modal="true" aria-label={preview.path}>
            <h3>{preview.path}</h3>
            <pre style={{ maxHeight: 400, overflow: 'auto', fontSize: 13 }}>{preview.text}</pre>
            <div className="actions"><button className="btn btn-primary" onClick={() => setPreview(null)}>Close</button></div>
          </div>
        </div>
      )}
      <div className="panel-head"><h3>Files</h3>
```

## How to explain it

React shows the text with `{preview.text}`, which never runs HTML or scripts from the file. The browser never gets a Google token, because the server reads the file.

---

Search words: preview file; view code; open file; read script; show content; file viewer

<!-- made by _build/build.py, edits here are lost -->
