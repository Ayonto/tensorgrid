# Add a column to the My Jobs table

[Index](../00%20INDEX.md) · F8 Job Submission · Frontend

Shows the Python version of each job. Every table needs two changes: one heading and one cell in the same position.

## frontend/src/features/jobs/MyJobs.jsx

### 1. Add the heading

**Find** · [open line 59](../../../frontend/src/features/jobs/MyJobs.jsx#L59)

```jsx
            <thead><tr><th>Job</th><th>Node</th>
```

**Replace it with**

```jsx
            <thead><tr><th>Job</th><th>Node</th><th>Python</th>
```

### 2. Add the cell

**Find** · [open line 66](../../../frontend/src/features/jobs/MyJobs.jsx#L66)

```jsx
                  <td className="muted" data-label="Node">{job.node_gpu_model || '—'}</td>
```

**Add below** (paste at the start of the line **after** it)

```jsx
                  <td className="num" data-label="Python">{job.python_version || '—'}</td>
```

## Change it for another question

Fields you can show: `id, rental_id, entry_command, arguments, python_version, dependency_file, output_dir, checkpoint_dir, status, duration_seconds, created_at, started_at, finished_at, exit_code, message`. For dates use `{dateTime(job.created_at)}`.

`billed_cost` is always 0, because billing belongs to the rental, not to the job.

---

Search words: add table column; show python version in table; show cost; show created date; new column

<!-- made by _build/build.py, edits here are lost -->
