"""Reads recipes/*.txt. The same text is tested by check_recipes.py and shown by build.py.

Format:  %%recipe id | title   %%feature F1   %%layers API Backend   %%ask words; words   %%what  text
         %%file path   %%step what this edit does   %%find  code   then %%after / %%before / %%replace  code
         %%new  (a complete new file)   %%run command   %%include other-id | not path
         %%check %%tip %%say  text for the guide      %%test  pytest code   %%agenttest  pytest code for agent/   %%page path | user id | text ; text
         %%js browser check   %%mock path => json   %%skiptests old tests that are expected to change
"""
import re
from pathlib import Path

HERE = Path(__file__).parent
TEXT = {"what", "check", "tip", "say"}
CODE = {"find", "after", "before", "replace", "new", "test", "agenttest", "js", "mock"}


def parse(path):
    out, tag, arg, body = [], None, "", []

    def close():
        if tag:
            out.append((tag, arg, "\n".join(body)))

    for line in path.read_text(encoding="utf-8").split("\n"):
        m = re.match(r"%%(\w+) ?(.*)$", line)
        if m:
            close()
            tag, arg, body = m[1], m[2].strip(), []
        elif tag:
            body.append(line)
    close()

    recipes, r, file, step, find = [], None, None, None, None
    for tag, arg, body in out:
        text = body.strip("\n")
        if tag == "recipe":
            rid, title = [x.strip() for x in arg.split("|", 1)]
            r = dict(id=rid, title=title, feature="", layers=[], ask=[], edits=[], skip=[], page=None, source=path.name)
            recipes.append(r)
            file = step = find = None
        elif tag in ("feature",):
            r[tag] = arg
        elif tag == "layers":
            r[tag] = arg.split()
        elif tag == "ask":
            r[tag] = [x.strip() for x in arg.split(";") if x.strip()]
        elif tag in TEXT:
            r[tag] = (arg + "\n" + body).strip()
        elif tag == "file":
            file = arg
        elif tag == "step":
            step = arg
        elif tag == "find":
            find = text
        elif tag in ("after", "before", "replace", "new"):
            if tag != "new" and find is None:
                raise SystemExit(f"{r['id']}: %%{tag} without %%find")
            # keep blank lines at the end of inserted code; they separate functions
            code = body if tag in ("after", "before") else text
            r["edits"].append(dict(file=file, step=step, find=None if tag == "new" else find, kind=tag, code=code))
            step = find = None
        elif tag == "run":
            r["edits"].append(dict(file=None, step=None, find=None, kind="run", code=arg))
        elif tag == "include":
            r["edits"].append(dict(file=None, step=None, find=None, kind="include", code=arg))
        elif tag == "skiptests":
            r["skip"] = arg.split()
        elif tag == "page":
            p = [x.strip() for x in arg.split("|")]
            r["page"] = dict(path=p[0], user=int(p[1]), texts=[x.strip() for x in p[2].split(" ; ")])
        elif tag in ("test", "agenttest", "js", "mock"):
            r[tag] = text
        else:
            raise SystemExit(f"{path.name}: unknown %%{tag}")
        # "%%run" and "%%step" may come in either order
        if tag == "step" and r["edits"] and r["edits"][-1]["kind"] == "run" and r["edits"][-1]["step"] is None:
            r["edits"][-1]["step"], step = arg, None
    return recipes


def load():
    recipes = [r for p in sorted((HERE / "recipes").glob("*.txt")) for r in parse(p)]
    by_id = {r["id"]: r for r in recipes}
    if len(by_id) != len(recipes):
        raise SystemExit("Two recipes have the same id.")
    for r in recipes:
        full = []
        for e in r["edits"]:
            if e["kind"] != "include":
                full.append(e)
                continue
            other, _, skip = e["code"].partition("|")
            skip = skip.replace("not", "").split()
            full += [x for x in by_id[other.strip()]["edits"] if x["kind"] != "run" and x["file"] not in skip]
            r.setdefault("test", by_id[other.strip()].get("test"))
            r["page"] = r["page"] or by_id[other.strip()]["page"]
            r.setdefault("js", by_id[other.strip()].get("js"))
        r["edits"] = full
    return recipes


def apply(recipe, root):
    """Apply every edit to the project copy in `root`. Returns problems (empty = all good)."""
    problems = []
    for e in recipe["edits"]:
        if e["kind"] == "run":
            continue
        path = Path(root) / e["file"]
        if e["kind"] == "new":
            if path.exists():
                problems.append(f"{e['file']} already exists")
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(e["code"] + "\n", encoding="utf-8", newline="\n")
            continue
        src = path.read_text(encoding="utf-8")
        n = src.count(e["find"])
        if n != 1:
            problems.append(f"{e['file']}: FIND appears {n} times: {e['find'][:90]!r}")
            continue
        at = src.index(e["find"])
        end = at + len(e["find"])
        if e["kind"] == "replace":
            src = src[:at] + e["code"] + src[end:]
        elif e["kind"] == "after":
            eol = src.find("\n", end)
            eol = len(src) if eol < 0 else eol
            src = src[:eol] + "\n" + e["code"] + src[eol:]
        else:
            bol = src.rfind("\n", 0, at) + 1
            src = src[:bol] + e["code"] + "\n" + src[bol:]
        path.write_text(src, encoding="utf-8", newline="\n")
    return problems
