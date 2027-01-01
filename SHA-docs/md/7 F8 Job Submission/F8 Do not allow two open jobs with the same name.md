# Do not allow two open jobs with the same name

[Index](../00%20INDEX.md) · F8 Job Submission · API · Backend

The API refuses a new job if the user already has a draft, queued or running job with that name.

## backend/routers/jobs.py

### 1. Check after the normal validation

**Find** · [open line 214](../../../backend/routers/jobs.py#L214)

```python
    _validate(db, user, payload)
```

**Add below** (paste at the start of the line **after** it)

```python
    same = (db.query(Job.id).filter_by(user_id=user.id, name=payload.name)
            .filter(Job.status.in_(("draft", "queued", "running"))).first())
    if same:
        raise HTTPException(409, f"You already have an open job named '{payload.name}'.")
```

## Check it

Submit the same name twice. Some old tests reuse one job name on purpose, so they fail after this change. That is expected.

This changes old behaviour on purpose, so some old automatic tests can fail afterwards: `test_f8_jobs.py`, `test_job_queue.py`.

---

Search words: duplicate name; unique job name; prevent duplicate; already exists; 409 conflict

<!-- made by _build/build.py, edits here are lost -->
