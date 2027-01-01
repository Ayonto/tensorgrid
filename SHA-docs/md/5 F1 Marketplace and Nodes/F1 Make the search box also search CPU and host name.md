# Make the search box also search CPU and host name

[Index](../00%20INDEX.md) · F1 Marketplace and Nodes · Backend · Frontend

Now the search box looks only at the GPU model. After this it looks at GPU model, CPU model and host name.

## backend/routers/nodes.py

### 1. Search three columns instead of one

**Find** · [open line 100](../../../backend/routers/nodes.py#L100)

```python
        query = query.filter(Node.gpu_model.ilike(f"%{q}%"))
```

**Replace it with**

```python
        like = f"%{q}%"
        query = query.filter(Node.gpu_model.ilike(like) | Node.cpu_model.ilike(like)
                             | Node.host.has(User.full_name.ilike(like)))
```

## frontend/src/features/marketplace/Marketplace.jsx

### 2. Update the hint in the box

**Find** · [open line 100](../../../frontend/src/features/marketplace/Marketplace.jsx#L100)

```jsx
placeholder="GPU model…"
```

**Replace it with**

```jsx
placeholder="GPU, CPU or host…"
```

## Check it

Search `epyc` or `rafiq`.

## How to explain it

`ilike` is a case-insensitive SQL LIKE. The `|` means OR. `Node.host.has(...)` looks in the related users table. SQLAlchemy sends the text as a parameter, so this is safe from SQL injection.

---

Search words: search by host name; search by CPU; search more fields; improve search; search multiple columns

<!-- made by _build/build.py, edits here are lost -->
