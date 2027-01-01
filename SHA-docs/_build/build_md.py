"""Writes the Markdown version (../md) for VS Code. Called by build.py, from the same tested recipes."""
import re
import shutil
from urllib.parse import quote
import recipes as R

ROOT = R.HERE.parent.parent
OUT = R.HERE.parent / "md"
MARK = "<!-- made by _build/build.py, edits here are lost -->"
LANG = {"py": "python", "jsx": "jsx", "js": "js", "css": "css"}
HOW = {"after": "Add below (paste at the start of the line **after** it)", "before": "Add above (paste at the start of the found line)",
       "replace": "Replace it with"}


def write(pages, recipes, groups, tables):
    """groups: feature -> name. Returns the number of files."""
    if OUT.exists():
        # Only ever clear a folder that this script made.
        if any(MARK not in f.read_text(encoding="utf-8") for f in OUT.rglob("*") if f.is_file()):
            raise SystemExit(f"{OUT} holds a file this script did not write. Move it first.")
        shutil.rmtree(OUT)
    items = [dict(p, tag="", layers=[]) for p in pages]
    items += [dict(r, group=groups[r["feature"]], words="; ".join(r["ask"]),
                   tag="" if r["feature"] == "General" else r["feature"]) for r in recipes]
    order = list(dict.fromkeys(i["group"] for i in items))
    where = {}
    for i in items:
        name = re.sub(r"\s+", " ", re.sub(r'[()",?]', "", i["title"]).replace(":", " -").replace("/", " or ")).strip()
        where[i["id"]] = f"{order.index(i['group']) + 1} {i['group']}/{(i['tag'] + ' ' + name).strip()}.md"
    titles = {i["id"]: i["title"] for i in items}
    if len({w.lower() for w in where.values()}) != len(where):
        raise SystemExit("Two pages would get the same file name.")

    def links(text, up="../"):
        # Leave code blocks alone: [[...]] can be real code there.
        parts = re.split(r"(?ms)(^```.*?^```$)", text)
        return "".join(p if p.startswith("```") else
                       re.sub(r"\[\[([\w-]+)\]\]", lambda m: f"[{titles[m[1]]}]({up}{quote(where[m[1]])})", p) for p in parts)

    def box(code, lang=""):
        return f"```{lang}\n{code}\n```"

    def recipe(r):
        out = [r.get("what", "")]
        last = None
        for n, e in enumerate(r["edits"], 1):
            if e["file"] and e["file"] != last:
                out.append(f"## {e['file']}")
                last = e["file"]
            out.append(f"### {n}. {e['step'] or 'Change'}")
            lang = LANG.get((e["file"] or "").rsplit(".", 1)[-1], "")
            if e["kind"] == "run":
                out += ["**Run in a terminal.** The script says which database it will change, then asks you.",
                        box("\n".join(x.strip() for x in e["code"].split(" ; ")), "powershell")]
            elif e["kind"] == "new":
                out += [f"**New file** `{e['file']}`", box(e["code"], lang)]
            else:
                src = (ROOT / e["file"]).read_text(encoding="utf-8")
                line = src[:src.index(e["find"])].count("\n") + 1
                out += [f"**Find** · [open line {line}](../../../{quote(e['file'])}#L{line})", box(e["find"], lang),
                        f"**{HOW[e['kind']].split(' (')[0]}**" + (" (" + HOW[e["kind"]].split(" (", 1)[1] if "(" in HOW[e["kind"]] else ""),
                        box(e["code"], lang)]
        for key, name in (("check", "Check it"), ("tip", "Change it for another question"), ("say", "How to explain it")):
            if r.get(key):
                out += [f"## {name}", re.sub(r"\n(?=\S)", "\n\n", r[key])]
        if r["skip"]:
            out.append("This changes old behaviour on purpose, so some old automatic tests can fail afterwards: "
                       + ", ".join(f"`{x}`" for x in r["skip"]) + ".")
        if any(e["file"] == "backend/models.py" for e in r["edits"]):
            out += ["## Database", "Restart the backend after changing `models.py`. On the hosted database this adds a table or column that "
                    "your team and the live website share. Practise with the practice database first: [[run]]."]
        return "\n\n".join(out)

    def save(path, text):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text.rstrip() + f"\n\n{MARK}\n", encoding="utf-8", newline="\n")

    for i in items:
        body = recipe(i) if "edits" in i else i["body"].replace("%%TABLES%%", tables)
        if i["id"] == "start":
            first = re.search(r"(?ms)^## What to open first.*?(?=^## )", i["body"])[0]
            body = (R.HERE / "start_md.md").read_text(encoding="utf-8").replace("## Rules for pasting", first + "## Rules for pasting")
            body = body.replace("%%INDEX%%", "[00 INDEX.md](../00%20INDEX.md)")
        if i["id"] == "checklist":
            body = body.replace("It is one file and needs nothing else.", "It needs no internet.")
        info = " · ".join(["[Index](../00%20INDEX.md)", i["group"], *i["layers"]])
        save(OUT / where[i["id"]], f"# {i['title']}\n\n{info}\n\n{links(body).strip()}\n\n---\n\nSearch words: {i['words']}")

    out = ["# Index", "Press `Ctrl+F` and type one or two words, for example `filter`, `chart`, `delete`. "
           f"`Ctrl+Shift+V` shows this page with clickable links. New here? {links('[[start]]', '')}"]
    for g in order:
        out += [f"## {g}", "| Page | Changes | Search words |\n|---|---|---|\n" + "\n".join(
            f"| {links('[[' + i['id'] + ']]', '')} | {', '.join(i['layers']) or 'read only'} | {i['words'].replace('|', '/')} |"
            for i in items if i["group"] == g)]
    save(OUT / "00 INDEX.md", "\n\n".join(out))
    return len(items) + 1
