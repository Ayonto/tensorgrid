"""Applies every recipe to a clean copy of the project, runs backend tests, builds the page and uses it in Chrome.

python check_recipes.py <clean project copy with frontend/node_modules and a git commit> [recipe ids...]
Never point this at the real project folder: it resets files.
"""
import json, os, queue, shutil, subprocess, sys, tempfile, threading, time, urllib.request
from pathlib import Path
import recipes as R

BASE = Path(sys.argv[1]).resolve()
ONLY = sys.argv[2:]
TEMPLATES = R.HERE.parent / "templates"
WORK = BASE.parent / "slots"
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
SLOTS = 4
ME_DOCS = R.HERE.parent.name
if (BASE / ME_DOCS).exists() or (BASE / "backend/.env").exists():
    sys.exit("This looks like the real project. Use a clean copy.")
ENV = {**os.environ, "DATABASE_URL": "sqlite:///./practice.db", "DB_SSL": "false", "DEV_LOGIN": "true",
       "GEMINI_API_KEY": "", "PYTHONDONTWRITEBYTECODE": "1", "PYTHONUTF8": "1"}
ME = json.loads((R.HERE / "member.json").read_text(encoding="utf-8"))
TESTS, NAMES = ME["tests"], ME["fixtures"]


def sh(args, cwd, timeout=240, **kw):
    return subprocess.run(args, cwd=cwd, env=ENV, capture_output=True, text=True, encoding="utf-8", errors="replace",
                          timeout=timeout, **kw)


def wait(url, seconds=40):
    end = time.time() + seconds
    while time.time() < end:
        try:
            urllib.request.urlopen(url, timeout=2).read()
            return True
        except Exception:
            time.sleep(.25)
    return False


def wait_for_reports(file):
    import sqlite3
    with sqlite3.connect(file) as con:
        before = con.execute("SELECT MAX(id) FROM node_telemetry").fetchone()[0] or 0
    end = time.time() + 30
    while time.time() < end:
        with sqlite3.connect(file) as con:
            if con.execute("SELECT MAX(id) FROM node_telemetry").fetchone()[0] > before:
                return
        time.sleep(.2)
    raise RuntimeError("demo_data.py --live sent no reports")


def check(r, slot, n, db, debug_port):
    sh(["git", "checkout", "-q", "."], slot)
    sh(["git", "clean", "-fdqx", "-e", "node_modules"], slot)
    bad = R.apply(r, slot)
    if bad:
        return bad
    back, front = slot / "backend", slot / "frontend"
    tests = None                                     # runs beside the page check
    shutil.copy(db, back / "practice.db")
    for e in r["edits"]:
        if e["kind"] == "run" and "add_column.py" in e["code"]:
            import shlex
            words = shlex.split(e["code"].split("add_column.py", 1)[1])
            p = sh([sys.executable, str(TEMPLATES / "add_column.py"), *words, "--yes"], back)
            if p.returncode:
                bad.append("add_column: " + p.stdout + p.stderr)
    if any(e["file"] and e["file"].startswith("backend") for e in r["edits"]):
        names = [] if not r.get("test") else ["test_recipe.py"]
        if r.get("test"):
            head = "".join(f"import {m} as _m\nglobals().update({{k: v for k, v in vars(_m).items() if not k.startswith(('test_', '__'))}})\n"
                           for m in NAMES.get(r["feature"], ["test_f8_jobs"]))
            (back / "tests/test_recipe.py").write_text("from datetime import datetime, timedelta\nfrom models import *\n" + head + "\n" + r["test"], encoding="utf-8")
        old = [t + ".py" for t in TESTS[r["feature"]].split() if t + ".py" not in r["skip"]]
        # Test databases are thrown away, so waiting for the disk is not needed.
        with open(back / "tests/conftest.py", "a", encoding="utf-8") as f:
            f.write("""\n\nfrom sqlalchemy import event
@event.listens_for(engine, "connect")
def _fast(con, _):
    con.execute("PRAGMA synchronous=OFF")
""")
        tests = subprocess.Popen([sys.executable, "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider", *["tests/" + t for t in names + old],
                                  *[f"--deselect=tests/{t}" for t in r["skip"] if "::" in t and not t.startswith("agent/")]],
                                 cwd=back, env=ENV, stdout=open(slot / "pytest.log", "w", encoding="utf-8"), stderr=subprocess.STDOUT)
    elif r.get("test"):
        bad.append("has a backend test but no backend edit")
    if any((e["file"] or "").startswith("agent") for e in r["edits"]):
        if r.get("agenttest"):
            (slot / "agent/test_recipe.py").write_text("from test_sandbox import *\nfrom test_sandbox import host, job_script\n"
                                                       "globals().pop('test_it', None)\n" + r["agenttest"], encoding="utf-8")
        changed = " ".join(e["file"] or "" for e in r["edits"])
        old = ["test_sandbox.py"] if "sandbox" in changed or "guard" in changed else ["test_agent.py"]
        p = sh([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", *(["test_recipe.py::test_it"] if r.get("agenttest") else []), *old,
                *["--deselect=" + t[6:] for t in r["skip"] if t.startswith("agent/")]], slot / "agent")
        if p.returncode:
            bad.append("agent tests:\n" + p.stdout[-2000:])
    if any(e["file"] and e["file"].startswith("frontend") for e in r["edits"]) or r["page"]:
        vite = ["node", "node_modules/vite/bin/vite.js"]
        p = sh([*vite, "build", "--outDir", str(slot / "out")], front)
        if p.returncode:
            tests and tests.wait(400)
            return bad + ["vite build:\n" + p.stderr[-1500:]]
        if any("transcript" in (e["file"] or "") for e in r["edits"]):
            p = sh(["node", "--test", "tests/studio.test.js"], front)
            if p.returncode:
                bad.append("studio tests:\n" + p.stdout[-1500:])
        if r["page"]:
            cfg = (front / "vite.config.js").read_text(encoding="utf-8")
            (front / "vite.config.js").write_text(cfg.replace("5173", str(5300 + n)).replace("8000", str(8300 + n))
                .replace("plugins: [react()],", f"plugins: [react()], cacheDir: '../.vite',"), encoding="utf-8")
            quiet = dict(stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=ENV)
            log = open(slot / "server.log", "w")
            # The GPUs must report before the backend starts, or it ends the practice rental.
            procs = [subprocess.Popen([sys.executable, str(TEMPLATES / "demo_data.py"), "--live"], cwd=back, **quiet)]
            try:
                wait_for_reports(back / "practice.db")
                procs.append(subprocess.Popen([sys.executable, "-m", "uvicorn", "practice_drive:app", "--app-dir", str(TEMPLATES),
                                               "--port", str(8300 + n)], cwd=back, env=ENV, stdout=log, stderr=log))
                wait(f"http://127.0.0.1:{8300 + n}/health")
                procs.append(subprocess.Popen([*vite, "--host", "127.0.0.1"], cwd=front, **quiet))
                wait(f"http://127.0.0.1:{5300 + n}/")
                time.sleep(2)
                arg = dict(port=debug_port, base=f"http://127.0.0.1:{5300 + n}", js=r.get("js"), mock=r.get("mock"),
                           shot=str(BASE.parent / "shots" / (r["id"] + ".png")), **r["page"])
                p = sh(["node", str(R.HERE / "page_check.mjs"), json.dumps(arg)], R.HERE, 120)
                got = json.loads(p.stdout) if p.stdout.strip() else dict(ok=False, fail=p.stderr[-800:])
                if not got["ok"]:
                    bad.append("page: " + json.dumps(got, ensure_ascii=False)[:2200])
            finally:
                for x in procs:
                    x.terminate()
                for x in procs:
                    x.wait(10)
                log.close()
            tail = (slot / "server.log").read_text(errors="replace")
            if "Traceback" in tail:
                bad.append("server error:\n" + tail[tail.index("Traceback"):][-1500:])
    if tests and tests.wait(400):
        bad.append("pytest:\n" + (slot / "pytest.log").read_text(encoding="utf-8", errors="replace")[-2500:])
    return bad


def main():
    todo = [r for r in R.load() if not ONLY or r["id"] in ONLY]
    (BASE.parent / "shots").mkdir(exist_ok=True)
    WORK.mkdir(exist_ok=True)
    slots = []
    for i in range(min(SLOTS, len(todo))):
        s = WORK / f"s{i}"
        if not s.exists():
            subprocess.run(["git", "clone", "-q", str(BASE), str(s)], check=True)
            subprocess.run(["cmd", "/c", "mklink", "/J", str(s / "frontend/node_modules"), str(BASE / "frontend/node_modules")],
                           check=True, stdout=subprocess.DEVNULL)
        slots.append(s)
    sh(["git", "checkout", "-q", "."], slots[0])
    db = WORK / "practice.db"
    db.unlink(missing_ok=True)
    (slots[0] / "backend/practice.db").unlink(missing_ok=True)
    p = sh([sys.executable, str(TEMPLATES / "demo_data.py")], slots[0] / "backend")
    if p.returncode:
        sys.exit(p.stdout + p.stderr)
    shutil.copy(slots[0] / "backend/practice.db", db)
    profile = tempfile.mkdtemp(dir=WORK)
    chrome = subprocess.Popen([CHROME, "--headless=new", "--remote-debugging-port=9333", f"--user-data-dir={profile}", "--no-first-run",
                               "--remote-allow-origins=*", "about:blank"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    wait("http://127.0.0.1:9333/json/version")
    jobs, failed = queue.Queue(), []
    for r in todo:
        jobs.put(r)

    def worker(n):
        while True:
            try:
                r = jobs.get_nowait()
            except queue.Empty:
                return
            t = time.time()
            try:
                bad = check(r, slots[n], n, db, 9333)
            except Exception as e:
                bad = [repr(e)]
            print(f"{'FAIL' if bad else 'ok  '} {r['id']} {time.time() - t:.0f}s", *[b + "\n" for b in bad], flush=True)
            if bad:
                failed.append(r["id"])

    threads = [threading.Thread(target=worker, args=(n,)) for n in range(len(slots))]
    [t.start() for t in threads]
    [t.join() for t in threads]
    chrome.terminate()
    print(f"\n{len(todo) - len(failed)} of {len(todo)} recipes work. Failed: {' '.join(failed) or 'none'}")
    sys.exit(bool(failed))


if __name__ == "__main__":
    main()
