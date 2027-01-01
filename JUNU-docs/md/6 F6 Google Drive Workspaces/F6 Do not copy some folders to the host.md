# Do not copy some folders to the host

[Index](../00%20INDEX.md) · F6 Google Drive Workspaces · Backend

Folders such as `.git`, `__pycache__` and `node_modules` are not needed for training. The page shows them as "Not copied", and the worker does not get them.

## backend/drive.py

### 1. Write the list

**Find** · [open line 36](../../../backend/drive.py#L36)

```python
MAX_FILES = 1000
```

**Add above** (paste at the start of the found line)

```python
IGNORED_FOLDERS = {".git", "__pycache__", "node_modules", ".venv", ".idea"}
```

### 2. Use it when the files are listed

**Find** · [open line 247](../../../backend/drive.py#L247)

```python
                              "copyable": not item["mimeType"].startswith(GOOGLE_APPS)})
```

**Replace it with**

```python
                              "copyable": not item["mimeType"].startswith(GOOGLE_APPS)
                              and not IGNORED_FOLDERS & set(path.split("/")[:-1])})
```

## Check it

Practice data has no such folder. Add `"data"` to the list for a moment and open Workspaces: `data/train.csv` gets the label "Not copied".

## Change it for another question

Skip large files: add `and int(item.get("size") or 0) <= 1024**3` to the same expression.

## How to explain it

One place decides what is copyable. The page, the job check and the worker all read this value, so they always agree.

---

Search words: ignore files; skip git folder; exclude; gitignore; do not copy; pycache; hidden files; exclude large files

<!-- made by _build/build.py, edits here are lost -->
