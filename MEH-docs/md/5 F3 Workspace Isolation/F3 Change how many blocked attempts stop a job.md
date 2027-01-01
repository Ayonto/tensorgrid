# Change how many blocked attempts stop a job

[Index](../00%20INDEX.md) · F3 Workspace Isolation · Backend · API

A job is stopped after 3 blocked attempts (SRS 3.5). The number is in two places, because the server and the worker on the host's PC both enforce it. Change both to the same value.

## backend/routers/workspace.py

### 1. Change the limit on the server

**Find** · [open line 21](../../../backend/routers/workspace.py#L21)

```python
MAX_VIOLATIONS = 3
```

**Replace it with**

```python
MAX_VIOLATIONS = 5
```

## agent/sandbox.py

### 2. Change the limit in the worker

**Find** · [open line 35](../../../agent/sandbox.py#L35)

```python
MAX_VIOLATIONS = 3          # same limit the platform uses (backend/routers/workspace.py)
```

**Replace it with**

```python
MAX_VIOLATIONS = 5          # same limit the platform uses (backend/routers/workspace.py)
```

## Change it for another question

Stop at the first attempt: use `1` in both files. The page reads the number from the API, so the text changes by itself.

## How to explain it

The worker stops the process at once, without asking the server. The server counts again in the database, so a changed worker cannot hide repeated attempts that were reported.

This changes old behaviour on purpose, so some old automatic tests can fail afterwards: `test_f3_workspace.py::test_repeated_violations_stop_the_job`, `test_f3_workspace.py::test_violations_visible_only_to_node_host_and_job_owner`.

---

Search words: maximum violations; stop after 5 attempts; change limit from 3; strict mode; stop at first violation; max violations

<!-- made by _build/build.py, edits here are lost -->
