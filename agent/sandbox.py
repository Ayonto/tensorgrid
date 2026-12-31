"""F3 · Secure Workspace Isolation & Host File-System Protection  (Member-2)

Host-side half of Feature 3, used by the worker agent (Module 2) whenever it
runs a job:

    with JobWorkspace(base_dir, job_id) as ws:        # 1. folder created first
        ws.write_file("train.py", code)               # 2. job files placed inside it
        result = ws.run_python("train.py", ["--epochs", "3"])
    # 3. folder + everything in it deleted (also on stop / crash / Ctrl+C)

* Every path the platform handles for a job goes through `resolve()`, which
  rejects "..", absolute paths and links that lead outside the folder.
* The job's own Python code runs under `guard_boot.py`, an audit hook that
  blocks file access outside the folder and starting other programs. Python
  worker processes are allowed and run under the same guard.
* Every blocked attempt is recorded; after MAX_VIOLATIONS the job is stopped.

Limits (honest): the guard runs inside the job's own process. It covers Python
file access, SQLite and native file functions reached through ctypes. Compiled
code that a job brings along could still bypass it, and file names and sizes
outside the folder can be looked up. A production agent would add OS-level
isolation (a separate low-privilege user or container) on top of this.
"""
import json
import ntpath
import os
import stat
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

from execution import supervise

MAX_VIOLATIONS = 3          # same limit the platform uses (backend/routers/workspace.py)
STOP_EXIT_CODE = 86         # exit code guard_boot.py uses when it stops a job
GUARD = Path(__file__).with_name("guard_boot.py")


class PathViolation(Exception):
    def __init__(self, path: str, reason: str):
        super().__init__(f"{reason}: {path}")
        self.path, self.reason = path, reason


class _LimitReached(Exception):
    """The job and its worker processes together used up the allowed attempts."""


@dataclass
class RunResult:
    returncode: int
    stdout: str
    stderr: str
    blocked: list = field(default_factory=list)

    @property
    def stopped(self) -> bool:
        return self.returncode == STOP_EXIT_CODE


def _norm(p: str | os.PathLike) -> str:
    return os.path.normcase(os.path.realpath(p))


def is_inside(path: str | os.PathLike, root: str | os.PathLike) -> bool:
    """True if `path` (after following links) is `root` or somewhere below it."""
    p, r = _norm(path), _norm(root)
    try:
        return os.path.commonpath([p, r]) == r
    except ValueError:          # different drives on Windows
        return False


def textual_reason(path: str) -> str | None:
    """Rules that need no disk access: absolute paths and '..' are never allowed."""
    if not path or "\x00" in path:
        return "empty or invalid path"
    if os.path.isabs(path) or path.startswith(("/", "\\")) or ntpath.splitdrive(path)[0]:
        return "absolute path outside the workspace"
    if ".." in path.replace("\\", "/").split("/"):
        return "path uses '..' to leave the workspace"
    return None


def _is_link(p: str) -> bool:
    if os.name == "nt":
        # Python 3.10/3.11 have no os.path.isjunction.
        try:
            return bool(os.lstat(p).st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT)
        except FileNotFoundError:
            return False
    return os.path.islink(p)


def _remove_link(path):
    try:
        os.unlink(path)
    except OSError:
        os.rmdir(path)  # Windows directory junction


def _remove_tree(path: str) -> None:
    """Delete a folder WITHOUT following links out of it (a link is removed, not its target)."""
    if _is_link(path):
        _remove_link(path)
        return
    for entry in os.scandir(path):
        if _is_link(entry.path):
            _remove_link(entry.path)
        elif entry.is_dir(follow_symlinks=False):
            _remove_tree(entry.path)
        else:
            os.chmod(entry.path, stat.S_IWRITE)  # read-only files can't be unlinked on Windows
            os.unlink(entry.path)
    os.rmdir(path)


class JobWorkspace:
    """One isolated folder for one job: <base_dir>/job-<id>."""

    def __init__(self, base_dir: str | os.PathLike, job_id, max_violations: int = MAX_VIOLATIONS):
        self.base = Path(base_dir).resolve()
        self.job_id = job_id
        self.root = self.base / f"job-{job_id}"
        # the blocked-access log lives OUTSIDE the folder so the job cannot tamper with it
        self.log = self.base / f"job-{job_id}.blocked.jsonl"
        self.max_violations = max_violations
        self.violations: list[dict] = []

    # ── lifecycle ──
    def create(self) -> Path:
        self.base.mkdir(parents=True, exist_ok=True)
        if self.root.exists():                 # leftovers from an earlier crash
            _remove_tree(str(self.root))
        self.root.mkdir()
        (self.root / ".tmp").mkdir()
        return self.root

    def cleanup(self) -> None:
        if self.root.exists():
            _remove_tree(str(self.root))
        self.log.unlink(missing_ok=True)

    def __enter__(self) -> "JobWorkspace":
        self.create()
        return self

    def __exit__(self, *exc) -> bool:
        self.cleanup()          # runs on success, failure, stop and KeyboardInterrupt alike
        return False

    # ── path checks ──
    @property
    def should_stop(self) -> bool:
        return len(self.violations) >= self.max_violations

    def _block(self, operation: str, path: str, reason: str):
        self.violations.append({"operation": operation, "attempted_path": str(path), "reason": reason})
        raise PathViolation(str(path), reason)

    def resolve(self, path: str, operation: str = "resolve") -> Path:
        """Turn a job-relative path into a real path inside the workspace, or refuse."""
        reason = textual_reason(str(path))
        if reason is None:
            full = self.root / path
            if not is_inside(full, self.root):
                reason = "link escapes the workspace"
        if reason:
            self._block(operation, str(path), reason)
        return Path(os.path.realpath(self.root / path))

    def write_file(self, rel: str, data: str | bytes) -> Path:
        target = self.resolve(rel, "write")
        target.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(data, str):
            target.write_text(data, encoding="utf-8")
        else:
            target.write_bytes(data)
        return target

    def read_file(self, rel: str) -> bytes:
        return self.resolve(rel, "read").read_bytes()

    # ── running the job ──
    def run_python(self, script: str, args: list[str] | tuple = (), timeout: float | None = None,
                   python: str = sys.executable, env: dict | None = None, *, check=lambda: None,
                   emit=None) -> RunResult:
        entry = self.resolve(script, "run")
        if self.should_stop:
            return RunResult(STOP_EXIT_CODE, "", "job stopped before start: too many blocked accesses")
        budget = self.max_violations - len(self.violations)
        tmp = str(self.root / ".tmp")
        env = {
            **{str(k): str(v) for k, v in (env or {}).items()},
            "PATH": os.path.dirname(python),
            "TEMP": tmp, "TMP": tmp, "TMPDIR": tmp, "HOME": tmp, "USERPROFILE": tmp,
            "APPDATA": tmp, "LOCALAPPDATA": tmp, "USERNAME": "tensorgrid", "USER": "tensorgrid",
            "CUDA_CACHE_PATH": tmp, "CUDA_VISIBLE_DEVICES": "0",
        }
        if os.name == "nt":
            env["SYSTEMROOT"] = os.environ.get("SYSTEMROOT", r"C:\Windows")
        self.log.unlink(missing_ok=True)
        captured = {"stdout": [], "stderr": []}
        if emit is None:
            def emit(stream, text):
                captured[stream].append(text)
        seen, reached = 0, None

        def check_limit():
            # Each worker process counts its own attempts. The shared log has the total.
            nonlocal seen, reached
            check()
            size = os.path.getsize(self.log) if self.log.exists() else 0
            if size != seen:
                seen = size
                if reached is None and self.log.read_bytes().count(b"\n") >= budget:
                    reached = time.monotonic()
            if reached is not None and time.monotonic() - reached > 2:   # it normally exits by itself
                raise _LimitReached

        command = [python, "-I", "-S", "-B", "-u", "-X", "utf8", str(GUARD), str(self.root),
                   str(self.log), str(budget), str(entry), *args]
        blocked = []
        try:
            code = supervise(command, self.root, env, check_limit, emit, timeout)
        except _LimitReached:
            code = STOP_EXIT_CODE
        finally:
            # Cancellation raises out of supervise. Collect any F3 events before cleanup.
            if self.log.exists():
                for line in self.log.read_text(encoding="utf-8").splitlines():
                    try:
                        blocked.append(json.loads(line))
                    except json.JSONDecodeError:
                        continue  # forced termination can leave a partial final line
            self.violations.extend(blocked)
        if len(blocked) >= budget:
            code = STOP_EXIT_CODE
        return RunResult(code, "".join(captured["stdout"]), "".join(captured["stderr"]), blocked)


def cleanup_stale(base_dir: str | os.PathLike) -> list[str]:
    """Remove job folders left behind by a crash or power cut (agent start-up)."""
    base = Path(base_dir)
    removed = []
    if base.is_dir():
        for entry in base.iterdir():
            if entry.name.startswith("job-"):
                if _is_link(str(entry)):
                    _remove_link(entry)
                elif entry.is_dir():
                    _remove_tree(str(entry))
                else:
                    entry.unlink()
                removed.append(entry.name)
    return removed
