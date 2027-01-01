# See and change data with SQL

[Index](../00%20INDEX.md) · Map

`sql.py` uses the same database as the terminal it runs in, and only reads unless you add `--write`. It hides keys and tokens.

```powershell
cd G:\Tensorgrid\backend
python ..\JUNU-docs\templates\sql.py tables
python ..\JUNU-docs\templates\sql.py columns nodes
python ..\JUNU-docs\templates\sql.py "SELECT id, gpu_model, hourly_rate FROM nodes WHERE vram_gb >= 16 ORDER BY hourly_rate"
```

## Queries you may be asked for

```sql
-- jobs per status
SELECT status, COUNT(*) AS total FROM jobs GROUP BY status;

-- every node with its host's name (JOIN)
SELECT n.id, n.gpu_model, u.full_name FROM nodes n JOIN users u ON u.id = n.host_id;

-- hosts with more than one node (HAVING)
SELECT host_id, COUNT(*) AS nodes FROM nodes GROUP BY host_id HAVING COUNT(*) > 1;

-- jobs with GPU name (two JOINs)
SELECT j.name, j.status, n.gpu_model FROM jobs j
JOIN rentals r ON r.id = j.rental_id JOIN nodes n ON n.id = r.node_id;

-- nodes that were never rented (LEFT JOIN)
SELECT n.id, n.gpu_model FROM nodes n LEFT JOIN rentals r ON r.node_id = n.id WHERE r.id IS NULL;

-- nodes that cost more than the average (subquery)
SELECT gpu_model, hourly_rate FROM nodes WHERE hourly_rate > (SELECT AVG(hourly_rate) FROM nodes);

-- last 5 log pieces of job 1
SELECT sequence, stream, content FROM job_logs WHERE job_id = 1 ORDER BY sequence DESC LIMIT 5;
```

## Change the structure

```sql
ALTER TABLE nodes ADD COLUMN location VARCHAR(100) NULL;
CREATE INDEX ix_nodes_vram ON nodes (vram_gb);
DROP TABLE user_notes;
```

For a new column, use `add_column.py` instead, because it checks the names first.

**The hosted database belongs to the whole team and the live website.** A new table or a new column that allows NULL is safe. Renaming or deleting a column breaks the live website. Use the practice database for everything else.

---

Search words: sql query select join group by update delete drop table show data database viewer alter

<!-- made by _build/build.py, edits here are lost -->
