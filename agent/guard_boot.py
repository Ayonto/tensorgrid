"""F3 · Runs INSIDE the job's Python process, before any of the job's code.

    python -I guard_boot.py <workspace> <blocked-log> <budget> <script> [args...]

Installs a PEP 578 audit hook that sees every file/folder operation and every
attempt to start another program, and blocks anything that leaves the
workspace. The Python installation itself stays readable (imports need it) but
never writable. Each blocked attempt is written to <blocked-log>; when the job
reaches <budget> blocked attempts it is stopped with exit code 86.
"""
import json
import os
import runpy
import signal
import sys

STOP_EXIT_CODE = 86

root_arg, log_path, budget_arg, script, *script_args = sys.argv[1:]
ROOT = os.path.normcase(os.path.realpath(root_arg))
BUDGET = int(budget_arg)
READ_ONLY = {os.path.normcase(os.path.realpath(p))
             for p in {sys.prefix, sys.base_prefix, sys.exec_prefix, sys.base_exec_prefix}}

# event -> positions of the path arguments to check
PATH_EVENTS = {
    "open": (0,), "os.listdir": (0,), "os.scandir": (0,), "os.chdir": (0,),
    "os.mkdir": (0,), "os.rmdir": (0,), "os.remove": (0,), "os.rename": (0, 1),
    "os.chmod": (0,), "os.truncate": (0,), "os.utime": (0,), "os.chown": (0,),
    "os.symlink": (0, 1), "os.link": (0, 1), "shutil.rmtree": (0,),
    "shutil.copyfile": (0, 1), "shutil.copytree": (0, 1), "shutil.move": (0, 1),
    "_winapi.CreateJunction": (0, 1),
}
READ_EVENTS = {"os.listdir", "os.scandir", "os.chdir"}
SPAWN_EVENTS = {"subprocess.Popen", "os.system", "os.exec", "os.posix_spawn", "os.spawn",
                "os.startfile", "os.fork", "os.forkpty", "_winapi.CreateProcess"}
WRITE_FLAGS = os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_APPEND | os.O_TRUNC

_log = open(log_path, "a", encoding="utf-8")      # opened BEFORE the hook is installed
_count = 0


def _inside(path: str, roots) -> bool:
    for r in roots:
        try:
            if os.path.commonpath([path, r]) == r:
                return True
        except ValueError:
            pass
    return False


def _reason(raw: str) -> str:
    if ".." in raw.replace("\\", "/").split("/"):
        return "path uses '..' to leave the workspace"
    if os.path.isabs(raw) or os.path.splitdrive(raw)[0]:
        return "absolute path outside the workspace"
    return "link escapes the workspace"


def _block(operation: str, raw: str, reason: str):
    global _count
    _count += 1
    _log.write(json.dumps({"operation": operation, "attempted_path": raw[:500], "reason": reason}) + "\n")
    _log.flush()
    if _count >= BUDGET:
        sys.stdout.flush()
        sys.stderr.write(f"\n[TensorGrid] job stopped: {_count} blocked access attempts.\n")
        sys.stderr.flush()
        os._exit(STOP_EXIT_CODE)
    raise PermissionError(f"[TensorGrid sandbox] blocked ({reason}): {raw}")


def _is_write(event: str, args) -> bool:
    if event in READ_EVENTS:
        return False
    if event == "open":
        mode, flags = (args[1] if len(args) > 1 else None), (args[2] if len(args) > 2 else 0)
        if isinstance(mode, str):
            return any(c in mode for c in "wax+")
        return bool((flags or 0) & WRITE_FLAGS)
    return True


def _hook(event: str, args):
    if event in SPAWN_EVENTS:
        cmd = args[0] if args else event
        _block(event, str(cmd), "starting other programs is not allowed")
    positions = PATH_EVENTS.get(event)
    if positions is None:
        return
    write = _is_write(event, args)
    for i in positions:
        if i >= len(args):
            continue
        raw = args[i]
        if raw is None:
            raw = "."
        if isinstance(raw, int):         # already-open file descriptor
            continue
        raw = os.fsdecode(raw) if isinstance(raw, (bytes, os.PathLike)) else str(raw)
        full = os.path.normcase(os.path.realpath(os.path.join(os.getcwd(), raw)))
        if _inside(full, (ROOT,)):
            continue
        if not write and _inside(full, READ_ONLY):
            continue                       # reading the Python installation (imports) is fine
        _block(event.split(".")[-1], raw, _reason(raw))


# The job runs from its own folder: its script dir first on sys.path, never the agent's.
sys.argv = [script, *script_args]
if hasattr(signal, "SIGBREAK"):
    signal.signal(signal.SIGBREAK, signal.default_int_handler)
# -S prevents wheel .pth startup code from running before the F3 hook. Python
# before 3.14 also needs the venv prefix restored explicitly when -S is used.
venv = os.path.join(root_arg, ".venv")
if os.path.normcase(os.path.abspath(sys.executable)).startswith(os.path.normcase(venv + os.sep)):
    sys.prefix = sys.exec_prefix = venv
    version = f"python{sys.version_info.major}.{sys.version_info.minor}"
    lib = "Lib" if os.name == "nt" else os.path.join("lib", version)
    sys.path.append(os.path.join(venv, lib, "site-packages"))
sys.path.insert(0, root_arg)
sys.path.insert(0, os.path.dirname(script))
sys.addaudithook(_hook)
runpy.run_path(script, run_name="__main__")
