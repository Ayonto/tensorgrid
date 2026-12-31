"""Tests for F3 workspace isolation.   Run:  cd agent && python -m pytest -q"""
import os
import sys
import textwrap

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sandbox import STOP_EXIT_CODE, JobWorkspace, PathViolation, cleanup_stale  # noqa: E402


def make_link(link, target) -> bool:
    """Directory symlink, or a junction on Windows without symlink rights."""
    try:
        os.symlink(target, link, target_is_directory=True)
        return True
    except OSError:
        if os.name == "nt":
            import _winapi
            _winapi.CreateJunction(str(target), str(link))
            return True
        return False


@pytest.fixture
def host(tmp_path):
    """A host machine: a private folder with a secret, and the agent's workspace area."""
    private = tmp_path / "host-private"
    private.mkdir()
    (private / "secret.txt").write_text("host owner's private data")
    return {"private": private, "secret": private / "secret.txt", "base": tmp_path / "workspaces"}


def job_script(ws: JobWorkspace, body: str):
    ws.write_file("train.py", textwrap.dedent(body))
    return ws.run_python("train.py")


# ── folder lifecycle ──
def test_folder_created_before_files_and_deleted_after(host):
    with JobWorkspace(host["base"], 1) as ws:
        assert ws.root.is_dir()
        ws.write_file("data/config.yaml", "lr: 0.01")
        assert (ws.root / "data" / "config.yaml").exists()
    assert not ws.root.exists()


def test_folder_deleted_when_job_crashes(host):
    with pytest.raises(RuntimeError):
        with JobWorkspace(host["base"], 2) as ws:
            ws.write_file("train.py", "x")
            raise RuntimeError("agent crashed mid-job")
    assert not ws.root.exists()


def test_cleanup_does_not_follow_links_out(host):
    with JobWorkspace(host["base"], 3) as ws:
        if not make_link(ws.root / "escape", host["private"]):
            pytest.skip("cannot create links here")
    assert not ws.root.exists()
    assert host["secret"].exists(), "cleanup must remove the link, never the host's files"


def test_cleanup_stale_removes_leftovers(host):
    ws = JobWorkspace(host["base"], 4)
    ws.create()                          # simulate a power cut: never cleaned up
    assert cleanup_stale(host["base"]) == ["job-4"]
    assert not ws.root.exists()


# ── path rules (run spec / file placement) ──
@pytest.mark.parametrize("bad", ["../secret.txt", "outputs/../../x", "..\\..\\x", "/etc/passwd",
                                 "C:\\Windows\\win.ini", "C:relative", "\\\\server\\share\\f"])
def test_resolve_rejects_escapes(host, bad):
    with JobWorkspace(host["base"], 5) as ws:
        with pytest.raises(PathViolation):
            ws.resolve(bad)
        assert len(ws.violations) == 1


def test_resolve_accepts_inside_paths(host):
    with JobWorkspace(host["base"], 6) as ws:
        assert ws.resolve("outputs/model.pt") == ws.root / "outputs" / "model.pt"
        assert ws.violations == []


def test_resolve_rejects_link_escape(host):
    with JobWorkspace(host["base"], 7) as ws:
        if not make_link(ws.root / "data", host["private"]):
            pytest.skip("cannot create links here")
        with pytest.raises(PathViolation) as e:
            ws.resolve("data/secret.txt")
        assert e.value.reason == "link escapes the workspace"


# ── the running job ──
def test_job_can_work_inside_its_folder(host):
    with JobWorkspace(host["base"], 8) as ws:
        r = job_script(ws, """
            import json, os, tempfile
            os.makedirs("outputs", exist_ok=True)
            with open("outputs/metrics.json", "w") as f:
                json.dump({"loss": 0.12}, f)
            with tempfile.NamedTemporaryFile(delete=True) as t:
                t.write(b"scratch")
            print(open("outputs/metrics.json").read(), sorted(os.listdir(".")))
        """)
        assert r.returncode == 0, r.stderr
        assert '"loss": 0.12' in r.stdout
        assert r.blocked == []


def test_job_blocked_from_host_files(host):
    with JobWorkspace(host["base"], 9, max_violations=10) as ws:
        r = job_script(ws, f"""
            for attempt in [lambda: open(r"{host['secret']}").read(),
                            lambda: open("../host-private/secret.txt").read(),
                            lambda: open(r"{host['private'] / 'dropped.txt'}", "w"),
                            lambda: __import__("os").listdir(r"{host['private']}"),
                            lambda: __import__("os").system("echo hi")]:
                try:
                    attempt(); print("LEAK")
                except PermissionError as e:
                    print("blocked")
        """)
        assert r.returncode == 0, r.stderr
        assert "LEAK" not in r.stdout and r.stdout.count("blocked") == 5
        reasons = [b["reason"] for b in r.blocked]
        assert "absolute path outside the workspace" in reasons
        assert "path uses '..' to leave the workspace" in reasons
        assert "starting other programs is not allowed" in reasons
    assert (host["private"] / "dropped.txt").exists() is False


def test_job_blocked_through_link(host):
    with JobWorkspace(host["base"], 10) as ws:
        if not make_link(ws.root / "data", host["private"]):
            pytest.skip("cannot create links here")
        r = job_script(ws, """
            try:
                open("data/secret.txt").read(); print("LEAK")
            except PermissionError:
                print("blocked")
        """)
        assert "blocked" in r.stdout and "LEAK" not in r.stdout
        assert r.blocked[0]["reason"] == "link escapes the workspace"


def test_repeated_attempts_stop_the_job(host):
    with JobWorkspace(host["base"], 11, max_violations=3) as ws:
        r = job_script(ws, f"""
            for i in range(10):
                try:
                    open(r"{host['secret']}").read()
                except PermissionError:
                    print("blocked", i, flush=True)
            print("FINISHED")
        """)
        assert r.returncode == STOP_EXIT_CODE and r.stopped
        assert len(r.blocked) == 3 and "FINISHED" not in r.stdout
        assert ws.should_stop


def test_earlier_violations_count_toward_the_limit(host):
    with JobWorkspace(host["base"], 12, max_violations=2) as ws:
        with pytest.raises(PathViolation):
            ws.resolve("../outside")             # bad path in the run spec
        r = job_script(ws, f"""
            open(r"{host['secret']}")
        """)
        assert r.stopped and len(ws.violations) == 2


# ── ordinary library behaviour is not a violation ──
def test_library_style_access_is_allowed(host):
    with JobWorkspace(host["base"], 20, max_violations=1) as ws:
        r = job_script(ws, """
            import inspect, linecache, os, platform, sqlite3, sys, traceback, getpass
            for frame in inspect.stack():                       # torch reads the source of its callers
                linecache.getlines(frame.filename)
            for probe in ("/sys/fs/cgroup/cpu.max", "/proc/self/cgroup"):    # joblib and scikit-learn
                try:
                    open(probe).read()
                except FileNotFoundError:
                    pass
            fonts = os.path.join(os.environ.get("SYSTEMROOT", ""), "Fonts")  # matplotlib
            if os.name == "nt":
                for name in os.listdir(fonts)[:5]:
                    open(os.path.join(fonts, name), "rb").close()
            open(os.devnull, "w").write("x")
            platform.platform(); getpass.getuser()
            db = sqlite3.connect("outputs.db")
            db.execute("create table t(a)"); db.commit(); db.execute("vacuum"); db.close()
            sqlite3.connect(":memory:").execute("select 1")
            try:
                raise ValueError("handled")
            except ValueError:
                traceback.print_exc()
            print("DONE")
        """)
        assert r.returncode == 0 and "DONE" in r.stdout, r.stderr
        assert r.blocked == []


def test_public_locations_are_never_writable(host):
    if os.name != "nt":
        pytest.skip("Windows fonts folder")
    with JobWorkspace(host["base"], 21, max_violations=9) as ws:
        r = job_script(ws, """
            import os, sys
            frame = sys._getframe()
            while frame.f_back:
                frame = frame.f_back                            # the guard itself is the outermost caller
            for path in (os.path.join(os.environ["SYSTEMROOT"], "Fonts", "tg.ttf"), frame.f_code.co_filename, os.path.join(sys.base_prefix, "tg.py")):
                try:
                    open(path, "a"); print("LEAK")
                except PermissionError:
                    print("blocked")
        """)
        assert r.stdout.count("blocked") == 3 and "LEAK" not in r.stdout, r.stdout + r.stderr


# ── ways around the guard that used to work ──
def test_escapes_through_sqlite_ctypes_and_guard_state_are_blocked(host):
    import sqlite3
    database = host["private"] / "private.db"
    connection = sqlite3.connect(database)
    connection.execute("create table t(a)")
    connection.commit()
    connection.close()
    with JobWorkspace(host["base"], 22, max_violations=99) as ws:
        r = job_script(ws, f"""
            import builtins, ctypes, gc, os, sqlite3, sys
            secret, db, new = r"{host['secret']}", r"{database}", r"{host['private'] / 'dropped.db'}"

            def attach(statement, *args):
                sqlite3.connect(":memory:").execute(statement, args)

            def native():
                library = ctypes.WinDLL("kernel32") if os.name == "nt" else ctypes.CDLL(None)
                return library.CreateFileW if os.name == "nt" else library.open

            def rewrite_guard():
                frame = sys._getframe()
                while frame:
                    for name in list(frame.f_globals):
                        if name in ("ROOT", "BUDGET", "_count", "PATH_EVENTS", "NATIVE", "build_guard"):
                            frame.f_globals[name] = {{}}
                    frame = frame.f_back
                open(secret)

            def patch_paths():
                saved = os.path.realpath, os.path.commonpath, os.getcwd
                here = os.getcwd()
                os.path.realpath = lambda *a, **k: here
                os.path.commonpath = lambda paths: paths[-1]
                try:
                    open(secret)
                finally:
                    os.path.realpath, os.path.commonpath, os.getcwd = saved

            attempts = [lambda: sqlite3.connect(db), lambda: sqlite3.connect("file:" + db, uri=True),
                        lambda: attach(f"attach '{{db}}' as x"), lambda: attach("attach ? as x", db),
                        lambda: attach(f"vacuum into '{{new}}'"), lambda: __import__("_sqlite3").connect(db),
                        native, rewrite_guard, patch_paths, gc.get_objects]
            for number, attempt in enumerate(attempts):
                try:
                    attempt(); print("LEAK", number)
                except (PermissionError, sqlite3.DatabaseError):
                    print("blocked")
        """)
        assert "LEAK" not in r.stdout and r.stdout.count("blocked") == 10, r.stdout + r.stderr
    assert not (host["private"] / "dropped.db").exists()


WORKERS = """
    import multiprocessing as mp, sys, time

    def work(path):
        try:
            open(path).read()
            return "read"
        except PermissionError:
            return "blocked"

    if __name__ == "__main__":
        with mp.Pool(2) as pool:
            print(sorted(set(pool.map(work, sys.argv[1:]))))
"""


def test_worker_processes_run_and_are_guarded_too(host):
    with JobWorkspace(host["base"], 23) as ws:
        ws.write_file("train.py", textwrap.dedent(WORKERS))
        inside = ws.run_python("train.py", ["train.py"])
        assert inside.returncode == 0 and "['read']" in inside.stdout and not inside.blocked, inside.stderr
        outside = ws.run_python("train.py", [str(host["secret"])])
        assert "['blocked']" in outside.stdout and len(outside.blocked) == 1, outside.stderr


def test_workers_share_one_limit(host):
    with JobWorkspace(host["base"], 24, max_violations=3) as ws:
        ws.write_file("train.py", textwrap.dedent(WORKERS))
        r = ws.run_python("train.py", [str(host["secret"])] * 8, timeout=60)
        assert r.stopped and ws.should_stop


def test_job_cannot_start_an_unguarded_python(host):
    with JobWorkspace(host["base"], 25, max_violations=9) as ws:
        r = job_script(ws, f"""
            import subprocess, sys
            code = "print(open(r'{host['secret']}').read())"
            try:
                print(subprocess.run([sys.executable, "-c", code], capture_output=True, text=True).stdout)
            except PermissionError:
                print("blocked")
            if sys.platform == "win32":
                import _winapi
                try:
                    _winapi.CreateProcess(sys.executable, f'"{{sys.executable}}" "train.py"', None, None, False, 0,
                                          None, None, subprocess.STARTUPINFO())
                    print("STARTED")
                except PermissionError:
                    print("blocked")
        """)
        assert "private data" not in r.stdout and "STARTED" not in r.stdout, r.stdout + r.stderr


def test_leftover_worker_cannot_keep_the_job_open(host):
    if os.name != "nt":
        pytest.skip("Windows process trees")
    import time
    with JobWorkspace(host["base"], 26) as ws:
        ws.write_file("train.py", textwrap.dedent("""
            import multiprocessing as mp, os, time
            if __name__ == "__main__":
                mp.Process(target=time.sleep, args=(60,)).start()
                time.sleep(1)
                os._exit(0)
        """))
        started = time.monotonic()
        assert ws.run_python("train.py").returncode == 0
        assert time.monotonic() - started < 20
    assert not ws.root.exists()


def test_posix_worker_commands_are_rewritten_or_refused():
    from guard_boot import CHILD, _worker_arguments
    prefix = ["/job/.venv/bin/python", "-I", "guard_boot.py", "/job", "/log", "3"]
    code = "from multiprocessing.forkserver import main; main(1, 2)"
    assert _worker_arguments([b"/usr/bin/python", b"-B", b"-X", b"utf8", b"-c", code.encode()], prefix) == [
        *prefix, CHILD, code]
    assert _worker_arguments(("python", "-c", code, "--multiprocessing-fork"), prefix)[-2:] == [
        code, "--multiprocessing-fork"]
    for command in (["/bin/sh", "x", "-c", "id"], ["python", "train.py"], ["nvidia-smi"]):
        with pytest.raises(PermissionError):
            _worker_arguments(command, prefix)
