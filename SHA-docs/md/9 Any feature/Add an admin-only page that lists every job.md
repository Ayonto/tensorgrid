# Add an admin-only page that lists every job

[Index](../00%20INDEX.md) · Any feature · API · Backend · Frontend

A protected endpoint with a join of jobs and users, and a table in a new admin tab "All jobs". (The admin tab "Jobs" already exists and belongs to Member 3.)

## backend/routers/jobs.py

### 1. Import the admin guard

**Find** · [open line 20](../../../backend/routers/jobs.py#L20)

```python
from deps import get_current_user
```

**Replace it with**

```python
from deps import get_current_user, require_admin
```

### 2. Add the endpoint (it must be above /{job_id})

**Find** · [open line 86](../../../backend/routers/jobs.py#L86)

```python
@router.get("/rentals", summary="My active, unexpired rentals and their worker availability")
```

**Add above** (paste at the start of the found line)

```python
@router.get("/all", summary="Every job on the platform (admin only)")
def all_jobs(db: Session = Depends(get_db), _: User = Depends(require_admin)):
    rows = db.query(Job, User.full_name).join(User, User.id == Job.user_id).order_by(Job.id.desc()).limit(200).all()
    return [{"id": job.id, "name": job.name, "user": name, "status": job.status,
             "created_at": job.created_at, "duration_seconds": job.duration_seconds} for job, name in rows]


```

## frontend/src/features/jobs/AdminJobs.jsx

### 3. Create this new file

**New file** `frontend/src/features/jobs/AdminJobs.jsx`

```jsx
import { dateTime } from '../../core/format'
import { Alert, Empty, Loading, StatusBadge } from '../../core/ui'
import { useFetch } from '../../core/useFetch'
import { duration } from './MyJobs'

export default function AdminJobs() {
  const { data: jobs, error } = useFetch('/jobs/all')
  return (
    <>
      <div className="page-head"><div><h1>All jobs</h1><p>The latest 200 jobs on the platform</p></div></div>
      <Alert>{error}</Alert>
      <div className="panel table-wrap">
        {!jobs && !error && <Loading />}
        {jobs?.length === 0 && <Empty title="No jobs yet" />}
        {jobs?.length > 0 && (
          <table className="table">
            <thead><tr><th>Job</th><th>User</th><th>Status</th><th>Duration</th><th>Created</th></tr></thead>
            <tbody>{jobs.map((j) => (
              <tr key={j.id}>
                <td className="t-main">{j.name}</td><td>{j.user}</td><td><StatusBadge status={j.status} /></td>
                <td>{duration(j.duration_seconds)}</td><td className="muted">{dateTime(j.created_at)}</td>
              </tr>
            ))}</tbody>
          </table>
        )}
      </div>
    </>
  )
}
```

## frontend/src/features/jobs/index.jsx

### 4. Import the page

**Find** · [open line 5](../../../frontend/src/features/jobs/index.jsx#L5)

```jsx
import JobQueue from './JobQueue'
```

**Add below** (paste at the start of the line **after** it)

```jsx
import AdminJobs from './AdminJobs'
```

### 5. Add the route

**Find** · [open line 10](../../../frontend/src/features/jobs/index.jsx#L10)

```jsx
  { path: '/jobs/new', element: <NewJob />, capability: 'researcher' },
```

**Add above** (paste at the start of the found line)

```jsx
  { path: '/admin/all-jobs', element: <AdminJobs />, capability: 'admin', nav: { label: 'All jobs', order: 45 } },
```

## How to explain it

The real protection is `Depends(require_admin)` in the backend: everyone else gets 403. `capability: 'admin'` in React only hides the page.

---

Search words: admin page; role based access; only admin; permission; admin jobs; all users jobs; access control; protect route; join tables

<!-- made by _build/build.py, edits here are lost -->
