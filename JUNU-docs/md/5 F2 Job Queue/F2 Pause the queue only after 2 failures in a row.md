# Pause the queue only after 2 failures in a row

[Index](../00%20INDEX.md) · F2 Job Queue · Backend

With "Pause queue" selected, one failed job stops the queue today. Now the queue pauses after two failed jobs in a row. This also works for queues where the user selected "Continue".

## backend/job_queue.py

### 1. Choose the number

**Find** · [open line 38](../../../backend/job_queue.py#L38)

```python
def pause_after_failure(db, job):
```

**Add above** (paste at the start of the found line)

```python
MAX_FAILURES = 2


```

### 2. Count the latest results

**Find** · [open line 40](../../../backend/job_queue.py#L40)

```python
    if options and options.pause_on_failure and not options.paused:
```

**Replace it with**

```python
    db.flush()          # the failed job itself must be counted
    latest = (db.query(Job.status).filter(Job.rental_id == job.rental_id, Job.finished_at.isnot(None),
                                          Job.started_at.isnot(None))
              .order_by(Job.finished_at.desc(), Job.id.desc()).limit(MAX_FAILURES).all())
    too_many = len(latest) == MAX_FAILURES and all(status == "failed" for (status,) in latest)
    if options and too_many and not options.paused:
```

### 3. Also create the settings row if it is missing

**Find** · [open line 39](../../../backend/job_queue.py#L39)

```python
    options = settings(db, job.rental_id, lock=True)
```

**Replace it with**

```python
    options = settings(db, job.rental_id, lock=True, create=True)
```

## Change it for another question

Use the setting only when the user selected it: write `if options and options.pause_on_failure and too_many and not options.paused:`.

## How to explain it

The code runs inside the transaction that finishes the job, and the rental's queue row is locked. So the worker cannot take the next job before the queue is paused.

This changes old behaviour on purpose, so some old automatic tests can fail afterwards: `test_job_queue.py`, `test_rental_jobs.py`.

---

Search words: two failed jobs; consecutive failures; pause after several failures; failure limit; retry; stop after N failures

<!-- made by _build/build.py, edits here are lost -->
