"""Builds ../index.html and ../md from guide.md and recipes/*.txt.   python build.py
Stops if a FIND text is not exactly once in the project, or if a link leads nowhere.
"""
import html, json, os, re, sys
from pathlib import Path
import markdown
import build_md
import recipes as R

ROOT = R.HERE.parent.parent
GROUPS = {"F1": "F1 Marketplace and Nodes", "F4": "F4 AI Estimation", "F8": "F8 Job Submission",
          "F9": "F9 Training Studio", "General": "Any feature", "Queue": "Job Queue (Junaed, SRS 2)",
          "Verification": "Hardware Verification (Junaed, SRS 12)"}
MINE = ["nodes", "node_verifications", "node_training_disks", "node_booking_policies", "jobs", "job_runs", "job_logs",
        "job_outputs", "rental_queues", "job_queue_entries", "rentals", "node_telemetry", "users"]
problems = []


def tables():
    os.environ.update(DATABASE_URL="sqlite://", DB_SSL="false")
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(ROOT / "backend"))
    import models
    out = []
    for name in MINE:
        t = models.Base.metadata.tables[name]
        cols = []
        for c in t.columns:
            extra = ["**key**"] * c.primary_key + [f"→ `{k.target_fullname}`" for k in c.foreign_keys] + \
                    (["required"] if not c.nullable and not c.primary_key else [])
            cols.append(f"| `{c.name}` | {str(c.type).replace('VARCHAR', 'String').title() if 'VARCHAR' in str(c.type) else c.type} | {' '.join(extra)} |")
        out.append(f"## `{name}`\n\n| Column | Type | |\n|---|---|---|\n" + "\n".join(cols))
    return "\n\n".join(out)


pages, titles = [], {}
for block in re.split(r"(?m)^%%page ", (R.HERE / "guide.md").read_text(encoding="utf-8"))[1:]:
    head, body = block.split("\n", 1)
    pid, title, group, words = [x.strip() for x in head.split("|")]
    pages.append(dict(id=pid, title=title, group=group, words=words, body=body))
rs = sorted(R.load(), key=lambda r: list(GROUPS).index(r["feature"]))     # my features first
for p in pages + rs:
    if p["id"] in titles:
        problems.append("Two pages are called " + p["id"])
    titles[p["id"]] = p["title"]


def md(text, page):
    def link(m):
        if m[1] not in titles:
            problems.append(f"{page}: link to unknown page {m[1]}")
            return m[1]
        return f'<a href="#{m[1]}">{html.escape(titles[m[1]])}</a>'

    out = markdown.markdown(text, extensions=["tables", "fenced_code", "sane_lists"])
    parts = re.split(r"(<pre>.*?</pre>)", out, flags=re.S)
    # "\\|" is only needed inside a Markdown table. Nobody should type it.
    parts = [x if x.startswith("<pre>") else re.sub(r"<code>.*?</code>", lambda m: m[0].replace("\\|", "|"), x) for x in parts]
    parts = [x if x.startswith("<pre>") else re.sub(r"\[\[([\w-]+)\]\]", link, x) for x in parts]
    out = "".join(parts).replace("<table>", '<div class="scroll"><table>').replace("</table>", "</table></div>")
    out = re.sub(r"<pre><code[^>]*>(.*?)</code></pre>", lambda m: code_box(html.unescape(m[1]).rstrip("\n")), out, flags=re.S)
    return re.sub(r"<li>\[ \] ", '<li class="todo"><input type="checkbox" aria-label="Done"> ', out)


def code_box(code, copy=None, label=""):
    return (f'<div class="code">{f"<span>{label}</span>" if label else ""}<button class="copy" type="button">Copy</button>'
            f'<pre tabindex="0">{html.escape(code)}</pre>'
            + (f'<textarea hidden>{html.escape(chr(10) + copy if copy.startswith(chr(10)) else copy)}</textarea>' if copy and copy != code else "") + "</div>")


shared = {}
for r in rs:
    for e in r["edits"]:
        if e["kind"] == "replace":
            shared.setdefault((e["file"], e["find"]), set()).add(r["id"])

HOW = {"after": ("Add below", "Put the cursor at the end of the last found line and paste."),
       "before": ("Add above", "Put the cursor at the very start of the first found line and paste."),
       "replace": ("Replace", "Select the whole found text and paste over it.")}


def recipe_html(r):
    out = [f"<p>{md(r.get('what', ''), r['id'])[3:]}" if r.get("what") else ""]
    files = list(dict.fromkeys(e["file"] for e in r["edits"] if e["file"]))
    out.append('<div class="files"><b>Files</b>' + "".join(
        f'<button type="button" class="file" data-copy="{html.escape(f)}" title="Copy the path for Ctrl+P">{html.escape(f)}</button>' for f in files) + "</div>")
    n, last = 0, None
    for e in r["edits"]:
        n += 1
        if e["file"] and e["file"] != last:
            out.append(f'<h2 class="path">{html.escape(e["file"])}</h2>')
        last = e["file"] or last
        out.append(f'<section class="edit"><label class="head"><input type="checkbox" aria-label="Step {n} done"><i>{n}</i>'
                   f'<strong>{html.escape(e["step"] or "")}</strong></label>')
        if e["kind"] == "run":
            # One command per line: PowerShell on Windows has no "&&".
            cmd = "\n".join(x.strip() for x in e["code"].split(" ; "))
            out.append(code_box(cmd, label="Run in a terminal"))
            out.append('<p class="hint">The script says which database it will change, then asks you. In a practice terminal that is the practice file.</p>')
        elif e["kind"] == "new":
            if (ROOT / e["file"]).exists():
                problems.append(f"{r['id']}: {e['file']} already exists in the project")
            out.append(code_box(e["code"], e["code"] + "\n", "New file"))
        else:
            src = (ROOT / e["file"]).read_text(encoding="utf-8")
            first = [x for x in r["edits"] if x["file"] == e["file"]][0] is e
            count = src.count(e["find"])
            if count != 1:
                problems.append(f"{r['id']}: FIND is {count} times in {e['file']}: {e['find'][:70]!r}")
                line = 0
            else:
                line = src[:src.index(e["find"])].count("\n") + 1
            name, how = HOW[e["kind"]]
            out.append(code_box(e["find"], label=f"Find · near line {line}"))
            copy = {"after": "\n" + e["code"], "before": e["code"] + "\n", "replace": e["code"]}[e["kind"]]
            out.append(f'<p class="hint">{how}</p>' + code_box(e["code"].strip("\n"), copy, name))
            if e["kind"] == "replace" and len(shared[(e["file"], e["find"])]) > 1:
                out.append('<p class="hint">Other recipes change this line too. If you already changed it, keep both changes.</p>')
        out.append("</section>")
    for key, name in (("check", "Check it"), ("tip", "Change it for another question"), ("say", "How to explain it")):
        if r.get(key):
            text = re.sub(r"\n(?=\S)", "\n\n", r[key])
            out.append(f'<section class="{key}"><h2>{name}</h2>{md(text, r["id"])}</section>')
    if r["skip"]:
        out.append('<p class="hint">This changes old behaviour on purpose, so some old automatic tests can fail afterwards: '
                   + ", ".join(f"<code>{x}</code>" for x in r["skip"]) + ".</p>")
    if any(e["file"] == "backend/models.py" for e in r["edits"]):
        out.append('<section class="warn"><h2>Database</h2><p>Restart the backend after changing <code>models.py</code>. On the hosted '
                   'database this adds a table or column that your team and the live website share. Practise with the '
                   '<a href="#run">practice database</a> first.</p></section>')
    return "".join(out)


items = []
for p in pages:
    body = md(p["body"].replace("%%TABLES%%", tables() if "%%TABLES%%" in p["body"] else ""), p["id"])
    items.append(dict(id=p["id"], title=p["title"], group=p["group"], kind="guide", layers=[], words=p["words"], html=body))
for r in rs:
    items.append(dict(id=r["id"], title=r["title"], group=GROUPS[r["feature"]], kind="recipe", feature=r["feature"],
                      layers=r["layers"], words="; ".join(r["ask"]), html=recipe_html(r)))

for m in re.finditer(r"`((?:backend|frontend)/[\w./-]+\.\w+)`", (R.HERE / "guide.md").read_text(encoding="utf-8")):
    if not (ROOT / m[1]).exists() and m[1] not in ("backend/.env", "backend/practice.db"):
        problems.append("guide.md names a missing file: " + m[1])
if problems:
    sys.exit("\n".join(problems))

page = (R.HERE / "page.html").read_text(encoding="utf-8")
articles = "".join(
    f'<article id="p-{i["id"]}" hidden data-id="{i["id"]}"><p class="crumb">{html.escape(i["group"])}'
    + "".join(f'<span class="tag">{x}</span>' for x in i["layers"]) + f'</p><h1>{html.escape(i["title"])}</h1>{i["html"]}</article>'
    for i in items)
index = [{k: i[k] for k in ("id", "title", "group", "kind", "layers", "words")} for i in items]
page = page.replace("/*INDEX*/[]", json.dumps(index, ensure_ascii=False).replace("</", "<\\/")).replace("<!--ARTICLES-->", articles)
(R.HERE.parent / "index.html").write_text(page, encoding="utf-8", newline="\n")
print(f"index.html: {len(rs)} recipes, {len(pages)} guide pages, {len(page) // 1024} KB")
made = build_md.write(pages, rs, GROUPS, tables())
print(f"md: {made} files")
