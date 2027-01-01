# Database code cheat sheet (SQLAlchemy)

[Index](../00%20INDEX.md) · Learn

## Read

| Need | Code |
|---|---|
| one row by id | `db.get(Node, 5)` (or `None`) |
| all | `db.query(Node).all()` |
| with a condition | `db.query(Node).filter(Node.vram_gb >= 16).all()` |
| equal, short form | `db.query(Node).filter_by(host_id=3).all()` |
| first one | `….first()` |
| AND | `.filter(A, B)` |
| OR | `.filter(A \| B)` with brackets around each part |
| one of several | `Node.status.in_(("online", "busy"))` |
| not one of | `Node.status.notin_(("removed",))` |
| text search | `Node.gpu_model.ilike(f"%{q}%")` |
| is empty | `Job.finished_at.is_(None)` |
| between | `Job.created_at.between(start, end)` |
| sort | `.order_by(Node.hourly_rate.desc())` |
| limit and skip | `.limit(10).offset(20)` |
| count | `.count()` |
| sum, average | `db.query(func.sum(Job.duration_seconds)).scalar()` with `from sqlalchemy import func` |
| group | `db.query(Job.status, func.count(Job.id)).group_by(Job.status).all()` |
| join | `db.query(Job, User).join(User, User.id == Job.user_id).all()` gives pairs |

## Change

```python
note = Note(title="Hi", user_id=user.id)     # insert
db.add(note)
db.commit()
db.refresh(note)                              # now note.id is filled

note.title = "New"                            # update
db.commit()

db.delete(note)                               # delete one
db.query(Note).filter_by(user_id=3).delete()  # delete many
db.commit()                                   # without commit nothing is saved
```

## A table

```python
class Note(Base):
    __tablename__ = "user_notes"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    title = Column(String(120), nullable=False)
    price = Column(Numeric(12, 2), default=0)       # money: never Float
    done = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
```

Types: `Integer`, `String(100)`, `Text`, `Boolean`, `DateTime`, `Numeric(12, 2)`, `Float`, `JSON`. MySQL and TiDB need a length for `String`.

`Base.metadata.create_all()` runs when the backend starts. It **creates missing tables** but never changes an old one. Old tables: [Add a new field to a GPU (Location), new column](../5%20F1%20Marketplace%20and%20Nodes/F1%20Add%20a%20new%20field%20to%20a%20GPU%20Location%20new%20column.md).

---

Search words: sqlalchemy query filter join insert update delete commit model column relationship count sum order limit

<!-- made by _build/build.py, edits here are lost -->
