# Limit the number of workspaces per user

[Index](../00%20INDEX.md) · F6 Google Drive Workspaces · Backend · API

A user can have at most 5 workspaces.

## backend/routers/drive_workspaces.py

### 1. Write the number

**Find** · [open line 38](../../../backend/routers/drive_workspaces.py#L38)

```python
REDIRECT_PATH = "/drive/callback"
```

**Add below** (paste at the start of the line **after** it)

```python
MAX_WORKSPACES = 5
```

### 2. Check it before Google is called

**Find** · [open line 182](../../../backend/routers/drive_workspaces.py#L182)

```python
    if payload.folder_id == "root":
```

**Add above** (paste at the start of the found line)

```python
    if db.query(Workspace).filter(Workspace.user_id == user.id).count() >= MAX_WORKSPACES:
        raise HTTPException(status_code=409, detail=f"You can have at most {MAX_WORKSPACES} workspaces. Remove one first.")
```

## Check it

Set `MAX_WORKSPACES = 1` for a moment and press "+ Add workspace". The popup shows the message.

---

Search words: maximum workspaces; limit 5; too many workspaces; quota; business rule

<!-- made by _build/build.py, edits here are lost -->
