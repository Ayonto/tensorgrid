# Show a severity (High, Medium) for each attempt

[Index](../00%20INDEX.md) · F3 Workspace Isolation · API · Backend · Frontend

The server gives each attempt a level. Starting a program or changing a file is High, reading is Medium.

## backend/routers/workspace.py

### 1. Add the rule

**Find** · [open line 33](../../../backend/routers/workspace.py#L33)

```python
def _violation_out(v: WorkspaceViolation, node: Node, job: Job | None, user: User) -> dict:
```

**Add above** (paste at the start of the found line)

```python
SERIOUS = ("spawn", "exec", "system", "remove", "rename", "rmdir", "write", "link")


def severity(operation: str) -> str:
    return "high" if any(word in operation.lower() for word in SERIOUS) else "medium"


```

### 2. Send it to the page

**Find** · [open line 37](../../../backend/routers/workspace.py#L37)

```python
        "operation": v.operation, "attempted_path": v.attempted_path, "reason": v.reason,
```

**Add below** (paste at the start of the line **after** it)

```python
        "severity": severity(v.operation),
```

## frontend/src/features/workspace/WorkspaceSecurity.jsx

### 3. Show the level beside the operation

**Find** · [open line 75](../../../frontend/src/features/workspace/WorkspaceSecurity.jsx#L75)

```jsx
<span className="badge">{v.operation}</span>
```

**Replace it with**

```jsx
<span className="badge">{v.operation}</span> <span className={`badge ${v.severity === 'high' ? 'err' : 'busy'}`}>{v.severity === 'high' ? 'High' : 'Medium'}</span>
```

## How to explain it

The level is calculated from the operation, so it needs no new column and old attempts get a level too.

---

Search words: severity level; risk level; high medium low; classify violation; colour by danger; priority of violation

<!-- made by _build/build.py, edits here are lost -->
