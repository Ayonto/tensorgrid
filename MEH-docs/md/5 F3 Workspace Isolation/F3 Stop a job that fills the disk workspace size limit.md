# Stop a job that fills the disk (workspace size limit)

[Index](../00%20INDEX.md) · F3 Workspace Isolation · Backend

The worker checks the size of the job's folder every 2 seconds while the script runs. Above the limit it stops the job. This code runs on the host's PC, not on the server.

## agent/sandbox.py

### 1. Add the limit and a function that measures the folder

**Find** · [open line 37](../../../agent/sandbox.py#L37)

```python
GUARD = Path(__file__).with_name("guard_boot.py")
```

**Add below** (paste at the start of the line **after** it)

```python
MAX_WORKSPACE_GB = 50       # a job that writes more is stopped


def folder_size(root) -> int:
    """Bytes in a folder. Links are not followed."""
    total = 0
    for base, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if not _is_link(os.path.join(base, d))]
        for name in files:
            try:
                total += os.lstat(os.path.join(base, name)).st_size
            except OSError:
                pass                                # deleted while we were counting
    return total
```

### 2. Remember when the folder was measured

**Find** · [open line 208](../../../agent/sandbox.py#L208)

```python
        seen, reached = 0, None
```

**Add below** (paste at the start of the line **after** it)

```python
        measured = time.monotonic()
```

### 3. Measure while the job runs

**Find** · [open line 212](../../../agent/sandbox.py#L212)

```python
            nonlocal seen, reached
            check()
```

**Replace it with**

```python
            nonlocal seen, reached, measured
            check()
            if time.monotonic() - measured > 2:
                measured = time.monotonic()
                if folder_size(self.root) > MAX_WORKSPACE_GB * 2**30:
                    self.violations.append({"operation": "write", "attempted_path": str(self.root),
                                            "reason": f"workspace is larger than {MAX_WORKSPACE_GB} GB"})
                    raise _LimitReached
```

## Check it

Only the worker runs this code. To see it without a GPU, set `MAX_WORKSPACE_GB = 0.001` for a moment and run a script that writes a large file with `JobWorkspace`, as the tests in `agent/test_sandbox.py` do.

## How to explain it

Python cannot give one folder a fixed disk quota. Measuring every 2 seconds is simple, and the job is stopped through the same path as other violations. The folder is deleted afterwards.

---

Search words: maximum folder size; disk quota; storage limit; job writes too much; workspace size; limit disk usage; worker agent change

<!-- made by _build/build.py, edits here are lost -->
