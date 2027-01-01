# Change the default settings of a new queue

[Index](../00%20INDEX.md) · F2 Job Queue · Backend

Today a new queue continues after a failed job and has no time limit. This makes a new queue pause after a failure and need 10 minutes of rental time for each new job.

## backend/job_queue.py

### 1. Give every queue without saved settings the new defaults

**Find** · [open line 11](../../../backend/job_queue.py#L11)

```python
    if options is None and create:
        options = RentalQueue(rental_id=rental_id)
        db.add(options)
        db.flush()
```

**Replace it with**

```python
    if options is None:
        options = RentalQueue(rental_id=rental_id, paused=False, pause_on_failure=True,
                              min_remaining_minutes=10, unstarted_count=0)
        if create:
            db.add(options)
            db.flush()
```

### 2. Save the row when a failure pauses the queue

**Find** · [open line 39](../../../backend/job_queue.py#L39)

```python
    options = settings(db, job.rental_id, lock=True)
```

**Replace it with**

```python
    options = settings(db, job.rental_id, lock=True, create=True)
```

## How to explain it

A queue without a row in `rental_queues` uses these values. Queues whose owner already changed a setting keep their own values.

This changes old behaviour on purpose, so some old automatic tests can fail afterwards: `test_job_queue.py`, `test_rental_jobs.py`.

---

Search words: default setting; pause on failure by default; default minimum time; new queue settings; stop queue when job fails

<!-- made by _build/build.py, edits here are lost -->
