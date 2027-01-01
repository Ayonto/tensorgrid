# Download all results of a job as one ZIP

[Index](../00%20INDEX.md) · F6 Google Drive Workspaces · API · Backend · Frontend

A button beside each job. The server reads the files from Drive and packs them into one ZIP.

## backend/routers/drive_workspaces.py

### 1. Import the ZIP tools

**Find** · [open line 17](../../../backend/routers/drive_workspaces.py#L17)

```python
from tempfile import SpooledTemporaryFile
```

**Add below** (paste at the start of the line **after** it)

```python
from zipfile import ZIP_STORED, ZipFile
```

### 2. Add the endpoint

**Find** · [open line 278](../../../backend/routers/drive_workspaces.py#L278)

```python
@router.get("/workspaces/results/{output_id}/download", summary="Download one checkpoint / output file")
```

**Add above** (paste at the start of the found line)

```python
MAX_ZIP_BYTES = 500 * 1024 * 1024


@router.get("/workspaces/jobs/{job_id}/results.zip", summary="Download everything one of my jobs saved")
def download_all(job_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    job = db.get(Job, job_id)
    outputs = db.query(JobOutput).filter_by(job_id=job_id).order_by(JobOutput.path).all()
    if job is None or job.user_id != user.id or not outputs:
        raise HTTPException(status_code=404, detail="This job has no saved files.")
    if sum(o.size_bytes for o in outputs) > MAX_ZIP_BYTES:
        raise HTTPException(status_code=413, detail="These files are larger than 500 MB. Download them one by one.")
    conn = _require_connection(db, user)
    target = SpooledTemporaryFile(max_size=8 * 1024 * 1024)      # larger archives go to the disk, not to memory
    with _drive_errors(db, conn), ZipFile(target, "w", ZIP_STORED) as bundle:
        client = drive.Drive(conn)
        for o in outputs:
            with bundle.open(o.path, "w", force_zip64=True) as item:
                for part in client.download(o.drive_file_id).iter_content(64 * 1024):
                    item.write(part)
    target.seek(0)
    return StreamingResponse(iter(lambda: target.read(64 * 1024), b""), media_type="application/zip",
                             headers={"Content-Disposition": f'attachment; filename="job-{job.id}.zip"'})


```

## frontend/src/features/drive/Workspaces.jsx

### 3. Add the click function

**Find** · [open line 107](../../../frontend/src/features/drive/Workspaces.jsx#L107)

```jsx
  const [busyId, setBusyId] = useState(null)
```

**Add below** (paste at the start of the line **after** it)

```jsx
  const downloadAll = async (job) => {
    setBusyId('job' + job.id)
    try {
      const url = URL.createObjectURL(await api(`/workspaces/jobs/${job.id}/results.zip`, { download: true }))
      const link = document.createElement('a')
      link.href = url
      link.download = `job-${job.id}.zip`
      link.click()
      setTimeout(() => URL.revokeObjectURL(url), 2000)
    } catch (e) { onError(e.message) } finally { setBusyId(null) }
  }
```

### 4. Add the button

**Find** · [open line 132](../../../frontend/src/features/drive/Workspaces.jsx#L132)

```jsx
              <StatusBadge status={job.status} />
            </span>
```

**Replace it with**

```jsx
              {files.length > 1 && <button className="btn btn-outline btn-sm" disabled={busyId === 'job' + job.id}
                onClick={() => downloadAll(job)}>{busyId === 'job' + job.id ? 'Packing…' : 'Download all'}</button>}
              <StatusBadge status={job.status} />
            </span>
```

## How to explain it

`ZIP_STORED` does not compress, because model files hardly get smaller. `SpooledTemporaryFile` keeps small archives in memory and moves larger ones to the disk, so one large job cannot fill the server's memory.

---

Search words: download all; zip; export results; download checkpoints together; archive; one file

<!-- made by _build/build.py, edits here are lost -->
