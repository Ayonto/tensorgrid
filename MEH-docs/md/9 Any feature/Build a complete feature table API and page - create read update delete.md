# Build a complete feature (table, API and page): create, read, update, delete

[Index](../00%20INDEX.md) · Any feature · Database · API · Backend · Frontend

A complete "Notes" feature: a new table, five API endpoints and a page with form, list, search, edit, tick and delete. Copy it, then use Replace All to change `Note`/`note`/`notes` into what the question asks for (Ticket, Announcement, Feedback…).

## backend/models.py

### 1. 1. The table

**Find** · [open line 242](../../../backend/models.py#L242)

```python
class Rental(Base):
```

**Add above** (paste at the start of the found line)

```python
class Note(Base):
    __tablename__ = "user_notes"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    title = Column(String(120), nullable=False)
    body = Column(Text, nullable=True)
    priority = Column(String(10), nullable=False, default="normal")
    done = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)


```

## backend/routers/notes.py

### 2. 2. The API. Create this new file.

**New file** `backend/routers/notes.py`

```python
"""Notes: create, read, update and delete."""
from datetime import datetime
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from database import get_db
from deps import get_current_user
from models import Note, User

router = APIRouter(prefix="/notes", tags=["Notes"])


class NoteCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    title: str = Field(min_length=1, max_length=120)
    body: str | None = Field(default=None, max_length=5000)
    priority: Literal["low", "normal", "high"] = "normal"


class NoteUpdate(BaseModel):
    """Every field is optional, so the page can change only one of them."""
    model_config = ConfigDict(str_strip_whitespace=True)

    title: str = Field(default=None, min_length=1, max_length=120)
    body: str | None = Field(default=None, max_length=5000)
    priority: Literal["low", "normal", "high"] = None
    done: bool = None


class NoteOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    body: str | None
    priority: str
    done: bool
    created_at: datetime


def _mine(db, user, note_id):
    note = db.get(Note, note_id)
    if note is None or note.user_id != user.id:
        raise HTTPException(status_code=404, detail="Note not found.")
    return note


@router.get("", response_model=list[NoteOut], summary="My notes")
def list_notes(q: str | None = Query(default=None, max_length=100), db: Session = Depends(get_db),
               user: User = Depends(get_current_user)):
    query = db.query(Note).filter(Note.user_id == user.id)
    if q:
        query = query.filter(Note.title.ilike(f"%{q}%"))
    return query.order_by(Note.id.desc()).all()


@router.post("", response_model=NoteOut, status_code=201, summary="Add a note")
def create_note(payload: NoteCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    note = Note(**payload.model_dump(), user_id=user.id)
    db.add(note)
    db.commit()
    db.refresh(note)
    return note


@router.get("/{note_id}", response_model=NoteOut, summary="One note")
def get_note(note_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return _mine(db, user, note_id)


@router.patch("/{note_id}", response_model=NoteOut, summary="Change a note")
def update_note(note_id: int, payload: NoteUpdate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    note = _mine(db, user, note_id)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(note, field, value)
    db.commit()
    db.refresh(note)
    return note


@router.delete("/{note_id}", summary="Delete a note")
def delete_note(note_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    db.delete(_mine(db, user, note_id))
    db.commit()
    return {"deleted": note_id}
```

## backend/main.py

### 3. 3. Switch the API on: import it

**Find** · [open line 15](../../../backend/main.py#L15)

```python
from routers import drive_workspaces, estimate, telemetry
```

**Replace it with**

```python
from routers import drive_workspaces, estimate, notes, telemetry
```

### 4. 4. Switch the API on: include it

**Find** · [open line 45](../../../backend/main.py#L45)

```python
app.include_router(drive_workspaces.router)
```

**Add below** (paste at the start of the line **after** it)

```python
app.include_router(notes.router)
```

## frontend/src/features/notes/index.jsx

### 5. 5. The tab. Create this new file.

**New file** `frontend/src/features/notes/index.jsx`

```jsx
import Notes from './Notes'

export const routes = [
  { path: '/notes', element: <Notes />, capability: 'researcher', nav: { label: 'Notes', order: 60 } },
]
```

## frontend/src/features/notes/Notes.jsx

### 6. 6. The page. Create this new file.

**New file** `frontend/src/features/notes/Notes.jsx`

```jsx
import { useState } from 'react'
import { api } from '../../core/api'
import { timeAgo } from '../../core/format'
import { Alert, Confirm, Empty, Loading } from '../../core/ui'
import { useFetch } from '../../core/useFetch'

const EMPTY = { title: '', body: '', priority: 'normal' }

export default function Notes() {
  const [q, setQ] = useState('')
  const { data: notes, error, reload } = useFetch(`/notes?q=${encodeURIComponent(q.trim())}`)
  const [form, setForm] = useState(EMPTY)
  const [editing, setEditing] = useState(null)        // id of the note in the form, or null for a new one
  const [deleting, setDeleting] = useState(null)      // note waiting for "are you sure?"
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState(null)
  const [problem, setProblem] = useState(null)

  const set = (key) => (e) => setForm({ ...form, [key]: e.target.value })
  const clear = () => { setForm(EMPTY); setEditing(null) }

  // One function for every change: call the API, show the result, load the list again.
  const run = async (path, options, done) => {
    setBusy(true); setProblem(null); setMessage(null)
    try {
      await api(path, options)
      setMessage(done)
      await reload()
      return true
    } catch (e) {
      setProblem(e.message)
      return false
    } finally {
      setBusy(false)
    }
  }

  const submit = async (e) => {
    e.preventDefault()
    if (!form.title.trim()) { setProblem('Enter a title.'); return }
    const ok = editing
      ? await run(`/notes/${editing}`, { method: 'PATCH', body: form }, 'Note changed.')
      : await run('/notes', { method: 'POST', body: form }, 'Note added.')
    if (ok) clear()
  }

  return (
    <>
      <div className="page-head">
        <div><h1>Notes</h1><p>Write down what you want to remember.</p></div>
        <label className="search"><input type="search" placeholder="Search notes…" aria-label="Search notes"
          value={q} onChange={(e) => setQ(e.target.value)} /></label>
      </div>
      <Alert kind="ok" onClose={() => setMessage(null)}>{message}</Alert>
      <Alert onClose={() => setProblem(null)}>{problem || error}</Alert>

      <div className="sidebar-layout">
        <form className="card stack" style={{ gap: 12, alignSelf: 'start' }} onSubmit={submit}>
          <div className="section-title" style={{ margin: 0 }}>{editing ? 'Edit note' : 'New note'}</div>
          <input className="input" placeholder="Title" aria-label="Title" maxLength={120} value={form.title} onChange={set('title')} />
          <textarea className="input" placeholder="Details (optional)" aria-label="Details" rows={4} value={form.body} onChange={set('body')} />
          <select className="select" aria-label="Priority" value={form.priority} onChange={set('priority')}>
            <option value="low">Low priority</option><option value="normal">Normal</option><option value="high">High priority</option>
          </select>
          <button className="btn btn-primary" disabled={busy}>{editing ? 'Save changes' : 'Add note'}</button>
          {editing && <button type="button" className="btn btn-ghost" onClick={clear}>Cancel</button>}
        </form>

        <div className="panel table-wrap">
          {!notes && !error && <Loading />}
          {notes?.length === 0 && <Empty title="No notes">Add your first note on the left.</Empty>}
          {notes?.length > 0 && (
            <table className="table">
              <thead><tr><th>Done</th><th>Title</th><th>Priority</th><th>Added</th><th /></tr></thead>
              <tbody>{notes.map((n) => (
                <tr key={n.id}>
                  <td><input type="checkbox" checked={n.done} disabled={busy} aria-label={`Done: ${n.title}`}
                    onChange={() => run(`/notes/${n.id}`, { method: 'PATCH', body: { done: !n.done } }, 'Note changed.')} /></td>
                  <td className="t-main" style={n.done ? { textDecoration: 'line-through' } : undefined}>{n.title}<div className="muted">{n.body}</div></td>
                  <td><span className={`badge ${n.priority === 'high' ? 'err' : ''}`}>{n.priority}</span></td>
                  <td className="muted">{timeAgo(n.created_at)}</td>
                  <td>
                    <button className="btn btn-outline btn-sm" onClick={() => {
                      setEditing(n.id); setForm({ title: n.title, body: n.body || '', priority: n.priority })
                    }}>Edit</button>{' '}
                    <button className="btn btn-ghost btn-sm" onClick={() => setDeleting(n)}>Delete</button>
                  </td>
                </tr>
              ))}</tbody>
            </table>
          )}
        </div>
      </div>

      {deleting && (
        <Confirm title="Delete this note?" danger confirmLabel="Delete" busy={busy} onCancel={() => setDeleting(null)}
          onConfirm={async () => {
            await run(`/notes/${deleting.id}`, { method: 'DELETE' }, 'Note deleted.')
            if (editing === deleting.id) clear()
            setDeleting(null)
          }}>
          <p>"{deleting.title}" will be removed for ever.</p>
        </Confirm>
      )}
    </>
  )
}
```

## Check it

Restart the backend. Add, edit, tick, search and delete a note. Refresh the page to prove that it is saved.

## Change it for another question

Make it public for everyone: remove `.filter(Note.user_id == user.id)` in `list_notes`.

Only an admin may write: use `Depends(require_admin)` in create, update and delete, and keep `get_current_user` for reading. That is an "Announcements" feature.

Connect it to a GPU: add `node_id = Column(Integer, ForeignKey("nodes.id"), nullable=False)` to the model and `node_id: int` to `NoteCreate`.

## How to explain it

The path of one click: button → `api()` → `/api/notes` → Vite sends it to port 8000 → the FastAPI function → SQLAlchemy → the database → JSON back → `reload()` → React draws the new list. Every query checks `user_id`, so one user cannot read another user's notes.

## Database

Restart the backend after changing `models.py`. On the hosted database this adds a table or column that your team and the live website share. Practise with the practice database first: [Run the project locally](../1%20Start/Run%20the%20project%20locally.md).

---

Search words: CRUD; full feature; new module; create read update delete; todo; notes; announcements; feedback; from scratch; new feature; form and table

<!-- made by _build/build.py, edits here are lost -->
