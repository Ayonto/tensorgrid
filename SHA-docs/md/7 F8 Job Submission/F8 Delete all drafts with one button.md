# Delete all drafts with one button

[Index](../00%20INDEX.md) · F8 Job Submission · API · Backend · Frontend

One button that removes every saved draft of the signed-in user.

## backend/routers/jobs.py

### 1. Add the endpoint (it must be above DELETE /{job_id})

**Find** · [open line 86](../../../backend/routers/jobs.py#L86)

```python
@router.get("/rentals", summary="My active, unexpired rentals and their worker availability")
```

**Add above** (paste at the start of the found line)

```python
@router.delete("/drafts", summary="Delete all my drafts")
def delete_drafts(db: Session = Depends(get_db), user: User = Depends(require_researcher)):
    deleted = db.query(Job).filter_by(user_id=user.id, status="draft").delete()
    db.commit()
    return {"deleted": deleted}


```

## frontend/src/features/jobs/MyJobs.jsx

### 2. Import the API helper

**Find** · [open line 3](../../../frontend/src/features/jobs/MyJobs.jsx#L3)

```jsx
import { dateTime, toDate } from '../../core/format'
```

**Add above** (paste at the start of the found line)

```jsx
import { api } from '../../core/api'
```

### 3. Add the click function

**Find** · [open line 29](../../../frontend/src/features/jobs/MyJobs.jsx#L29)

```jsx
  const visible = jobs.filter(
```

**Add above** (paste at the start of the found line)

```jsx
  const drafts = jobs.filter((j) => j.status === 'draft').length
  const deleteDrafts = async () => {
    if (!window.confirm(`Delete ${drafts} draft(s)?`)) return
    try { await api('/jobs/drafts', { method: 'DELETE' }) } catch (e) { window.alert(e.message) }
    reload()
  }
```

### 4. Add the button

**Find** · [open line 39](../../../frontend/src/features/jobs/MyJobs.jsx#L39)

```jsx
          <Link className="btn btn-outline" to="/jobs/queue">Job queue</Link>
```

**Add above** (paste at the start of the found line)

```jsx
          {drafts > 0 && <button className="btn btn-danger" onClick={deleteDrafts}>Delete drafts ({drafts})</button>}
```

---

Search words: bulk delete; clear drafts; delete all; remove many

<!-- made by _build/build.py, edits here are lost -->
