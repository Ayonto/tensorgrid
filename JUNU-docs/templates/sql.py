"""Run one SQL query on the database this terminal uses, and print the rows.

Run it from the backend folder:

    cd G:\\Tensorgrid\\backend
    python ..\\JUNU-docs\\templates\\sql.py "SELECT id, gpu_model, status FROM nodes LIMIT 5"
    python ..\\JUNU-docs\\templates\\sql.py tables          # every table with its number of rows
    python ..\\JUNU-docs\\templates\\sql.py columns jobs    # the columns of one table

It only reads. Add --write for UPDATE, DELETE or DROP; it then asks you first.
"""
import os
import sys

sys.path.insert(0, os.getcwd())
sys.stdout.reconfigure(encoding="utf-8")
try:
    from sqlalchemy import inspect, text
    from database import engine
except ModuleNotFoundError as exc:
    sys.exit(f"Run this from the backend folder:  cd G:\\Tensorgrid\\backend   ({exc})")

args = [a for a in sys.argv[1:] if a != "--write"]
write = "--write" in sys.argv
if not args:
    sys.exit(__doc__)
where = "local practice file" if engine.dialect.name == "sqlite" else "HOSTED database (shared with the live site)"
print(f"[{where}]")

SECRET = ("token", "key", "password", "secret")      # never print these on a shared screen


def show(result):
    names = list(result.keys())
    rows = [["(hidden)" if v and any(s in n.lower() for s in SECRET) else "" if v is None else str(v)[:40]
             for n, v in zip(names, row)] for row in result.fetchmany(50)]
    width = [max(len(x) for x in column) for column in zip(names, *rows)]
    for line in [names, ["-" * w for w in width], *rows]:
        print("  ".join(x.ljust(w) for x, w in zip(line, width)))
    print(f"{len(rows)} row(s) shown" + (", there may be more" if len(rows) == 50 else ""))


if args[0] == "tables":
    with engine.connect() as db:
        for name in sorted(inspect(engine).get_table_names()):
            print(f"{name:32}", db.execute(text(f"SELECT COUNT(*) FROM `{name}`")).scalar())
elif args[0] == "columns" and len(args) == 2:
    for c in inspect(engine).get_columns(args[1]):
        print(f"{c['name']:26}{str(c['type']):18}{'' if c['nullable'] else 'NOT NULL'}")
else:
    query = args[0].strip().rstrip(";")
    if ";" in query:
        sys.exit("Write one query at a time.")
    reads = query.split(None, 1)[0].lower() in ("select", "show", "describe", "explain")
    if not reads and not write:
        sys.exit("This would change data. Add --write if you really want that.")
    if not reads and input(f"Run this on the {where}?\n  {query}\nType yes: ").strip().lower() != "yes":
        sys.exit("Nothing was changed.")
    with engine.begin() as db:
        result = db.execute(text(query))
        show(result) if result.returns_rows else print(f"Done. {result.rowcount} row(s) changed.")
