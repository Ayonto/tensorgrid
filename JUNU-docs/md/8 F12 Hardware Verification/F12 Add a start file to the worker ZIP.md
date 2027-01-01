# Add a start file to the worker ZIP

[Index](../00%20INDEX.md) · F12 Hardware Verification · Backend

The ZIP gets a `start.bat`. A Windows host opens it with a double click. It installs the packages and asks for the key.

## backend/routers/nodes.py

### 1. Write the file into the ZIP

**Find** · [open line 130](../../../backend/routers/nodes.py#L130)

```python
            bundle.write(path, name)
```

**Add below** (paste at the start of the line **after** it)

```python
        server = str(request.base_url).rstrip("/")
        bundle.writestr("start.bat", "\r\n".join([
            "@echo off", "cd /d %~dp0", "python -m pip install -r requirements.txt",
            f"python agent.py --server {server} --prompt-key", "pause", ""]))
```

### 2. Read the server's address from the request

**Find** · [open line 119](../../../backend/routers/nodes.py#L119)

```python
def worker_agent(_: User = Depends(require_host)):
```

**Replace it with**

```python
def worker_agent(request: Request, _: User = Depends(require_host)):
```

### 3. Import Request

**Find** · [open line 10](../../../backend/routers/nodes.py#L10)

```python
from fastapi import APIRouter
```

**Replace it with**

```python
from fastapi import Request
from fastapi import APIRouter
```

## Check it

Open My Nodes, press Download worker ZIP and look into the file.

## Change it for another question

On the hosted website the backend is behind a proxy. Write the address as text there, because `base_url` can show the internal address.

## How to explain it

The key is not in the ZIP. The worker asks for it, so a shared ZIP does not give anyone access to the node.

This changes old behaviour on purpose, so some old automatic tests can fail afterwards: `test_node_verification.py::test_worker_zip_is_host_only_and_contains_just_runtime_files`.

---

Search words: add file to zip; start.bat; easy start; installer; zip download; worker package; one click start

<!-- made by _build/build.py, edits here are lost -->
