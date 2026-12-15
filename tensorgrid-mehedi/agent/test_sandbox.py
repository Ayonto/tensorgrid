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
