# Add new sort options (RAM, newest, most reliable)

[Index](../00%20INDEX.md) · F1 Marketplace and Nodes · API · Backend · Frontend

Three new choices in the sort dropdown. RAM and newest are sorted by the database. Reliability is calculated, so it is sorted in Python.

## backend/routers/nodes.py

### 1. Add the new orders

**Find** · [open line 30](../../../backend/routers/nodes.py#L30)

```python
    "vram_asc": Node.vram_gb.asc(),
```

**Add below** (paste at the start of the line **after** it)

```python
    "ram_desc": Node.system_ram_gb.desc(),
    "newest": Node.created_at.desc(),
    "reliable": Node.id.asc(),          # real order is applied below
```

### 2. Allow every key of SORTS in the URL

**Find** · [open line 92](../../../backend/routers/nodes.py#L92)

```python
    sort: str = Query(default="price_asc", pattern="^(price_asc|price_desc|vram_desc|vram_asc)$"),
```

**Replace it with**

```python
    sort: str = Query(default="price_asc", pattern="^(" + "|".join(SORTS) + ")$"),
```

### 3. Sort by the calculated reliability

**Find** · [open line 104](../../../backend/routers/nodes.py#L104)

```python
    rep = _host_reputation(db, {n.host_id for n in nodes})
```

**Add below** (paste at the start of the line **after** it)

```python
    if sort == "reliable":
        nodes.sort(key=lambda n: rep.get(n.host_id, (None, 0))[0] or 0, reverse=True)
```

## frontend/src/features/marketplace/Marketplace.jsx

### 4. Show them in the dropdown

**Find** · [open line 14](../../../frontend/src/features/marketplace/Marketplace.jsx#L14)

```jsx
  ['vram_asc', 'VRAM: low to high'],
```

**Add below** (paste at the start of the line **after** it)

```jsx
  ['ram_desc', 'System RAM: high to low'],
  ['newest', 'Newest first'],
  ['reliable', 'Most reliable host'],
```

## Check it

Choose "System RAM: high to low". The RTX A6000 comes first.

## Change it for another question

Any column works: `"cores_desc": Node.cpu_cores.desc()` plus one line in the frontend `SORTS` list. The key must be the same in both files.

---

Search words: sort by RAM; sort by newest; sort by reliability; sort by rating; add sorting; sort by date; order by

<!-- made by _build/build.py, edits here are lost -->
