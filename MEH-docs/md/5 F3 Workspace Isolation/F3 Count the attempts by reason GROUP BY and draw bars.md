# Count the attempts by reason (GROUP BY) and draw bars

[Index](../00%20INDEX.md) · F3 Workspace Isolation · API · Backend · Frontend

A new endpoint counts the blocked attempts per reason in the database. The page draws one bar for each reason.

## backend/routers/workspace.py

### 1. Import func for COUNT

**Find** · [open line 13](../../../backend/routers/workspace.py#L13)

```python
from sqlalchemy import or_
```

**Replace it with**

```python
from sqlalchemy import func, or_
```

### 2. Add the endpoint

**Find** · [open line 74](../../../backend/routers/workspace.py#L74)

```python
@router.get("/workspace/violations", summary="Blocked accesses on my nodes or by my jobs")
```

**Add above** (paste at the start of the found line)

```python
@router.get("/workspace/violations/summary", summary="Blocked accesses counted by reason")
def violation_summary(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    rows = (db.query(WorkspaceViolation.reason, func.count(WorkspaceViolation.id))
            .join(Node, Node.id == WorkspaceViolation.node_id)
            .outerjoin(Job, Job.id == WorkspaceViolation.job_id)
            .filter(or_(Node.host_id == user.id, Job.user_id == user.id))
            .group_by(WorkspaceViolation.reason).order_by(func.count(WorkspaceViolation.id).desc()).all())
    return [{"reason": reason, "count": count} for reason, count in rows]


```

## frontend/src/features/workspace/WorkspaceSecurity.jsx

### 3. Load the numbers

**Find** · [open line 19](../../../frontend/src/features/workspace/WorkspaceSecurity.jsx#L19)

```jsx
  const items = data?.items || []
```

**Add below** (paste at the start of the line **after** it)

```jsx
  const { data: reasons } = useFetch('/workspace/violations/summary')
```

### 4. Draw the bars

**Find** · [open line 49](../../../frontend/src/features/workspace/WorkspaceSecurity.jsx#L49)

```jsx
      <div className="grid cols-3">
```

**Add above** (paste at the start of the found line)

```jsx
      {reasons?.length > 0 && (
        <div className="card stack" style={{ marginBottom: 18 }}>
          <div className="section-title" style={{ margin: 0 }}>Attempts by reason</div>
          {reasons.map((r) => (
            <div key={r.reason}>
              <div className="between"><span>{r.reason}</span><b className="num">{r.count}</b></div>
              <div className="meter err"><span style={{ width: `${(100 * r.count) / reasons[0].count}%` }} /></div>
            </div>
          ))}
        </div>
      )}
```

## Change it for another question

Count by operation or by node: replace `WorkspaceViolation.reason` with `WorkspaceViolation.operation` or `Node.gpu_model` in all three places.

## How to explain it

The database counts, so the server does not load every row. The filter shows only my nodes or my jobs.

---

Search words: violations statistics; count by reason; most common violation; group by; chart of blocked attempts; summary

<!-- made by _build/build.py, edits here are lost -->
