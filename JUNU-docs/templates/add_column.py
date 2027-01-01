"""Add ONE new column to an existing table. SQLAlchemy's create_all() makes new tables
but never changes an old table, so a new column needs this step.

Run it from the backend folder:

    cd G:\\Tensorgrid\\backend
    python ..\\JUNU-docs\\templates\\add_column.py nodes location "VARCHAR(100)"
    python ..\\JUNU-docs\\templates\\add_column.py jobs max_minutes INTEGER

Common types: VARCHAR(100) · TEXT · INTEGER · FLOAT · DECIMAL(12,2) · BOOLEAN · DATETIME
The column always allows NULL, so old rows and the live website keep working.
"""
import os
import re
import sys

sys.path.insert(0, os.getcwd())
try:
    from sqlalchemy import inspect, text
    from database import engine
except ModuleNotFoundError as exc:
    sys.exit(f"Run this from the backend folder:  cd G:\\Tensorgrid\\backend   ({exc})")

args = [a for a in sys.argv[1:] if a != "--yes"]
if len(args) != 3:
    sys.exit(__doc__)
table, column, kind = args
if not (re.fullmatch(r"\w+", table) and re.fullmatch(r"\w+", column) and re.fullmatch(r"[A-Za-z]+(\(\d+(,\s*\d+)?\))?", kind)):
    sys.exit("Check the table, column and type. Example: nodes location \"VARCHAR(100)\"")
if table not in inspect(engine).get_table_names():
    sys.exit(f"There is no table called {table}.")
if column in [c["name"] for c in inspect(engine).get_columns(table)]:
    sys.exit(f"{table}.{column} already exists. Nothing to do.")

where = "the local practice file" if engine.dialect.name == "sqlite" else "the HOSTED database (shared with the live site)"
print(f"This adds {table}.{column} {kind} NULL to {where}.")
if "--yes" not in sys.argv and input("Type yes to continue: ").strip().lower() != "yes":
    sys.exit("Nothing was changed.")
with engine.begin() as db:
    db.execute(text(f"ALTER TABLE {table} ADD COLUMN {column} {kind} NULL"))
print("Done. Restart the backend.")
