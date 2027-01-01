# Allow other file types as script or config file

[Index](../00%20INDEX.md) · F6 Google Drive Workspaces · Backend

The "Config" button appears for the endings in one list. This adds `.txt` and `.csv`. The page reads the list from the server, so only one line changes.

## backend/routers/drive_workspaces.py

### 1. Add the endings

**Find** · [open line 37](../../../backend/routers/drive_workspaces.py#L37)

```python
CONFIG_TYPES = (".json", ".yaml", ".yml", ".toml", ".cfg", ".ini", ".conf")
```

**Replace it with**

```python
CONFIG_TYPES = (".json", ".yaml", ".yml", ".toml", ".cfg", ".ini", ".conf", ".txt", ".csv")
```

## Change it for another question

Notebooks (`.ipynb`) as a training script need more work: the worker starts `python <file>`, and `validate_spec` in `backend/job_execution.py` accepts only `.py`.

---

Search words: file type; extension; allow txt; allow csv; config type; notebook; ipynb; mark other files

<!-- made by _build/build.py, edits here are lost -->
