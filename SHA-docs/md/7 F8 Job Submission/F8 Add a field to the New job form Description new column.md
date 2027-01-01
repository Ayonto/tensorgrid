# Add a field to the New job form (Description), new column

[Index](../00%20INDEX.md) · F8 Job Submission · Database · API · Backend · Frontend

A description that is typed in the New job form and shown on the job page.

## backend/models.py

### 1. Add the column to the model

**Find** · [open line 290](../../../backend/models.py#L290)

```python
    checkpoint_dir = Column(String(120), default="checkpoints")
```

**Add below** (paste at the start of the line **after** it)

```python
    description = Column(String(300), nullable=True)
```

### 2. Add the column to the real table. Run this in a terminal.

**Run in a terminal.** The script says which database it will change, then asks you.

```powershell
cd G:\Tensorgrid\backend
python ..\SHA-docs\templates\add_column.py jobs description "VARCHAR(300)"
```

## backend/schemas.py

### 3. Accept it

**Find** · [open line 146](../../../backend/schemas.py#L146)

```python
    checkpoint_dir: str = Field(default="checkpoints", min_length=1, max_length=120)
```

**Add below** (paste at the start of the line **after** it)

```python
    description: str | None = Field(default=None, max_length=300)
```

### 4. Return it

**Find** · [open line 162](../../../backend/schemas.py#L162)

```python
    checkpoint_dir: str | None = None
```

**Add below** (paste at the start of the line **after** it)

```python
    description: str | None = None
```

## backend/routers/jobs.py

### 5. Put it in the answer

**Find** · [open line 62](../../../backend/routers/jobs.py#L62)

```python
        "checkpoint_dir": job.checkpoint_dir,
```

**Add below** (paste at the start of the line **after** it)

```python
        "description": job.description,
```

## frontend/src/features/jobs/NewJob.jsx

### 6. Starting value (the submit code already sends every value of spec)

**Find** · [open line 29](../../../frontend/src/features/jobs/NewJob.jsx#L29)

```jsx
    output_dir: 'outputs', checkpoint_dir: 'checkpoints', ...changes,
```

**Add above** (paste at the start of the found line)

```jsx
    description: '',
```

### 7. Draw the input

**Find** · [open line 101](../../../frontend/src/features/jobs/NewJob.jsx#L101)

```jsx
            <div className="field"><label htmlFor="arguments">Arguments (optional)</label>
```

**Add above** (paste at the start of the found line)

```jsx
            <div className="field"><label htmlFor="description">Description (optional)</label>
              <input className="input" {...field('description')} maxLength={300} placeholder="What is this run for?" /></div>
```

## frontend/src/features/jobs/JobDetail.jsx

### 8. Show it on the job page

**Find** · [open line 58](../../../frontend/src/features/jobs/JobDetail.jsx#L58)

```jsx
        <dt>Python</dt><dd>{job.python_version}</dd>
```

**Add above** (paste at the start of the found line)

```jsx
        <dt>Description</dt><dd>{job.description || 'None'}</dd>
```

## How to explain it

`Job(**payload.model_dump(...))` copies every schema field into the model, so a new field with the same name in both places is saved without changing `create_job`.

## Database

Restart the backend after changing `models.py`. On the hosted database this adds a table or column that your team and the live website share. Practise with the practice database first: [Run the project locally](../1%20Start/Run%20the%20project%20locally.md).

---

Search words: add field to job form; job description; new input in job; project name; save extra job data

<!-- made by _build/build.py, edits here are lost -->
