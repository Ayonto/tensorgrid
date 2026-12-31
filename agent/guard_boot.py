"""F3 · Runs INSIDE the job's Python process, before any of the job's code.

    python -I guard_boot.py <workspace> <blocked-log> <budget> <script> [args...]

Installs a PEP 578 audit hook that sees file/folder operations, SQLite databases,
native file functions requested through ctypes and attempts to start another
program, and blocks anything that leaves the workspace.

Readable but never writable: the Python installation, this file, and a short list
of public system locations that ML libraries read while loading (fonts, CPU and
memory limits). None of them hold the host's personal files.

Only real attempts count as violations. Each one is written to <blocked-log>; at
<budget> attempts the job is stopped with exit code 86. When a *library* looks for
an optional tool (a compiler, wmic) it is refused, but the job is not blamed for it.

Python worker processes (DataLoader num_workers, joblib n_jobs) are allowed, and
each one is started under this same guard.
"""
import builtins
import importlib.util
import json
import os
import re
import runpy
import signal
import sys
import types

STOP_EXIT_CODE = 86
CHILD = "--tensorgrid-child"

# Functions defined below resolve builtins here, so a job that replaces
# builtins.isinstance (for example) does not change the guard's decisions.
__builtins__ = dict(vars(builtins))

# event -> positions of the path arguments to check
PATH_EVENTS = {
    "open": (0,), "os.listdir": (0,), "os.scandir": (0,), "os.chdir": (0,),
    "os.mkdir": (0,), "os.rmdir": (0,), "os.remove": (0,), "os.rename": (0, 1),
    "os.chmod": (0,), "os.truncate": (0,), "os.utime": (0,), "os.chown": (0,),
    "os.symlink": (0, 1), "os.link": (0, 1), "shutil.rmtree": (0,),
    "shutil.copyfile": (0, 1), "shutil.copytree": (0, 1), "shutil.move": (0, 1),
    "_winapi.CreateJunction": (0, 1), "sqlite3.connect": (0,), "_winapi.CreateFile": (0,),
}
READ_EVENTS = {"os.listdir", "os.scandir", "os.chdir"}
COPY_EVENTS = {"shutil.copyfile", "shutil.copytree"}      # the first path is only read
SPAWN_EVENTS = {"subprocess.Popen", "os.system", "os.exec", "os.posix_spawn", "os.spawn",
                "os.startfile", "os.forkpty", "_winapi.CreateProcess"}
REGISTRY_EVENTS = {"winreg.CreateKey", "winreg.DeleteKey", "winreg.DeleteValue", "winreg.SetValue",
                   "winreg.SaveKey", "winreg.LoadKey"}
INSPECTION_EVENTS = {"gc.get_objects", "gc.get_referrers", "gc.get_referents"}   # could reach this hook
WRITE_FLAGS = os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_APPEND | os.O_TRUNC
SQLITE_ATTACH = 24

# Native functions that open files or start programs. Libraries use ctypes for DLL
# loading, consoles and memory information, which stay available.
NATIVE = re.compile(
    r"(nt|zw)?(create|open|read|write|delete|copy|move|replace|find(first|next))file(2|ex|transacted|withprogress)?[aw]?"
    r"|create(symbolic|hard)link(transacted)?[aw]?|(create|remove)directory(ex)?[aw]?"
    r"|_?_?w?f?open(64|at|_s)?|freopen(_s)?|_?w?f?sopen(_s)?|_w?popen|popen|_l(open|creat|read|write)"
    r"|create(process|processasuser|processwithlogon|processwithtoken)[aw]?|winexec|shellexecute(ex)?[aw]?"
    r"|_?w?system|_?w?(exec|spawn)[lv]p?e?|posix_spawnp?|v?fork|syscall|getprocaddress|dlsym"
    r"|_py_w?fopen(_obj)?|py_?run.*|_py_open.*", re.I)


def _private_os():
    """A copy of os and os.path that job code cannot monkeypatch."""
    private = types.ModuleType("os")
    vars(private).update(vars(os))
    spec = importlib.util.find_spec(os.path.__name__)
    paths = types.ModuleType(spec.name)
    vars(paths)["__builtins__"] = dict(vars(builtins))
    exec(spec.loader.get_code(spec.name), vars(paths))
    paths.os, private.path = private, paths
    return private


def _public_locations(private):
    """System folders and files that are safe to read, and that libraries do read."""
    if private.name == "nt":
        windows = private.environ.get("SYSTEMROOT", r"C:\Windows")
        programs = private.path.splitdrive(windows)[0] + "\\Program Files\\"
        found = [windows + "\\Fonts", programs + "NVIDIA Corporation", programs + "NVIDIA GPU Computing Toolkit"]
    else:
        found = ["/sys", "/proc/cpuinfo", "/proc/meminfo", "/proc/stat", "/proc/version", "/proc/filesystems",
                 "/proc/loadavg", "/proc/driver/nvidia", "/proc/sys/kernel", "/proc/sys/vm",
                 "/dev/zero", "/dev/random", "/dev/urandom",
                 "/usr/share/fonts", "/usr/local/share/fonts", "/usr/share/zoneinfo", "/usr/share/misc",
                 "/etc/localtime", "/etc/timezone", "/etc/mime.types", "/etc/os-release", "/usr/lib/os-release",
                 "/etc/fonts", "/etc/ssl", "/etc/pki", "/etc/ld.so.cache", "/etc/ld.so.conf", "/etc/nsswitch.conf",
                 "/etc/resolv.conf", "/etc/hosts", "/etc/OpenCL"]
    return found


def build_guard(root_arg, log_path, budget, start_worker=None):
    """Return the audit hook. Its state lives in closures, not in reachable module globals."""
    private = _private_os()
    path = private.path
    getframe, dumps, environ_cwd = sys._getframe, json.dumps, private.getcwd
    exe_paths = {path.normcase(p) for p in (sys.executable, getattr(sys, "_base_executable", None)) if p}
    path_events, read_events, copy_events = dict(PATH_EVENTS), frozenset(READ_EVENTS), frozenset(COPY_EVENTS)
    spawn_events, registry_events = frozenset(SPAWN_EVENTS), frozenset(REGISTRY_EVENTS)
    inspection_events, native = frozenset(INSPECTION_EVENTS), NATIVE.fullmatch
    write_flags, stop_code, attach, windows = WRITE_FLAGS, STOP_EXIT_CODE, SQLITE_ATTACH, private.name == "nt"
    encoding, stdout = sys.getfilesystemencoding(), sys.stdout

    def real(p):
        return path.normcase(path.realpath(p))

    root = real(root_arg)
    venv = path.join(root, ".venv")
    this_file = real(__file__)
    ctypes_folder = path.join(path.dirname(real(json.__file__)), "").replace("json", "ctypes")
    python = tuple({real(p) for p in (sys.prefix, sys.base_prefix, sys.exec_prefix, sys.base_exec_prefix)})
    readable = (*python, this_file, *{real(p) for p in _public_locations(private)})
    user_fonts = re.compile(r"[a-z]:\\users\\[^\\]+\\appdata\\local\\microsoft\\windows\\fonts(\\.*)?").fullmatch
    log = private.open(log_path, private.O_WRONLY | private.O_CREAT | private.O_APPEND)   # before the hook
    count = 0

    def inside(p, roots):
        for r in roots:
            try:
                if path.commonpath([p, r]) == r:
                    return True
            except ValueError:
                pass
        return False

    def asked_by_library():
        """True when library code, not the job's own files, decided to do this."""
        frame = getframe(2)
        while frame is not None:
            name = frame.f_code.co_filename
            frame = frame.f_back
            if name.startswith("<frozen "):
                continue
            full = real(name)
            if full == this_file or path.basename(full) in ("subprocess.py", "os.py"):
                continue
            if full.startswith(ctypes_folder):
                continue
            return inside(full, (venv,)) or (inside(full, python) and not inside(full, (root,)))
        return False

    def block(operation, raw, reason):
        nonlocal count
        count += 1
        entry = dumps({"operation": operation[:30], "attempted_path": (raw or operation)[:500], "reason": reason})
        private.write(log, entry.encode() + b"\n")
        private.write(2, f"[TensorGrid] blocked ({reason}): {raw}\n".encode("utf-8", "replace"))
        if count >= budget:
            try:
                stdout.flush()
            except Exception:
                pass
            private.write(2, f"\n[TensorGrid] job stopped: {count} blocked access attempts.\n".encode())
            private._exit(stop_code)
        raise PermissionError(f"[TensorGrid sandbox] blocked ({reason}): {raw}")

    def is_write(event, args, position):
        if event in read_events or (event in copy_events and position == 0):
            return False
        if event == "open":
            mode, flags = (args[1] if len(args) > 1 else None), (args[2] if len(args) > 2 else 0)
            if isinstance(mode, str):
                return any(c in mode for c in "wax+")
            return bool((flags or 0) & write_flags)
        return True

    def text(raw):
        if raw is None:
            return "."
        if not isinstance(raw, (str, bytes)):
            raw = private.fspath(raw) if hasattr(raw, "__fspath__") else str(raw)
        if isinstance(raw, bytes):
            raw = raw.decode(encoding, "surrogateescape")
        return str.__add__("", raw)                 # a plain str, never a subclass with its own methods

    def check_path(event, raw, write):
        raw = text(raw)
        slashed = raw.replace("\\", "/")
        if raw.lower() in ("nul", "/dev/null"):
            return
        full = real(path.join(environ_cwd(), raw))
        if inside(full, (root,)):
            return
        if not write:
            if inside(full, readable) or (windows and user_fonts(full)):
                return
            if not windows and inside(full, (f"/proc/{private.getpid()}",)):
                return                               # this process, also after a fork
            if windows and slashed.startswith(("/sys/", "/proc/", "/etc/")):
                # Libraries probe Linux system files on every platform. Windows has none.
                raise FileNotFoundError(2, "No such file or directory", raw)
        if ".." in slashed.split("/"):
            reason = "path uses '..' to leave the workspace"
        elif path.isabs(raw) or path.splitdrive(raw)[0] or slashed.startswith("/"):
            reason = "absolute path outside the workspace"
        else:
            reason = "link escapes the workspace"
        block(event.split(".")[-1], raw, reason)

    def check_database(raw):
        raw = text(raw)
        if raw.lower().startswith("file:"):
            from urllib.parse import unquote
            raw, _, query = raw[5:].partition("?")
            raw = unquote(raw.partition("#")[0])
            if "mode=memory" in query:
                return
            if raw.startswith("//"):
                raw = "/" + raw[2:].partition("/")[2]
            if windows and re.match(r"/[a-zA-Z]:", raw):
                raw = raw[1:]
        if raw and raw != ":memory:":
            check_path("sqlite3.connect", raw, True)

    def authorize(action, name, *_):
        """ATTACH and VACUUM INTO open further databases without an audit event."""
        if action == attach and name != "":
            if name is None:                         # a bound parameter: the path is not visible here
                return 1
            try:
                check_database(name)
            except OSError:
                return 1
        return 0

    def guard_sqlite():
        try:
            import sqlite3
        except ImportError:
            return None
        original = sqlite3.connect

        def connect(*args, **kwargs):
            connection = original(*args, **kwargs)
            connection.set_authorizer(authorize)
            return connection

        sqlite3.connect = sqlite3.dbapi2.connect = connect
        return connect.__code__

    sqlite_connect = guard_sqlite()

    def called_from(code):
        frame = getframe(2)
        while frame is not None:
            if frame.f_code is code:
                return True
            frame = frame.f_back
        return False

    def hook(event, args):
        if event in spawn_events:
            # Some Python versions report a wrong command line here, so trust only our own caller.
            if (event == "_winapi.CreateProcess" and getframe(1).f_code is start_worker
                    and args[0] and path.normcase(text(args[0])) in exe_paths):
                return                               # a Python worker, running under this guard
            command = args[0] if args else event
            if command is None and len(args) > 1:
                command = args[1]
            if isinstance(command, (list, tuple)):
                command = " ".join(str(part) for part in command)
            reason = "starting other programs is not allowed"
            if asked_by_library():
                raise PermissionError(f"[TensorGrid sandbox] {reason}: {command}")
            block(event, text(command), reason)
        if event in registry_events:
            block(event, event, "changing the Windows registry is not allowed")
        if event in inspection_events:
            raise PermissionError(f"[TensorGrid sandbox] {event} is not available")
        if event == "ctypes.dlsym" or event == "ctypes.dlsym/handle":
            name = args[1]
            name = name.decode("ascii", "replace") if isinstance(name, bytes) else str(name)
            if native(name) and not asked_by_library():
                block("ctypes", name, "native file and process functions are not allowed")
            return
        if event == "sqlite3.connect":
            check_database(args[0])
            if not called_from(sqlite_connect):
                raise PermissionError("[TensorGrid sandbox] open databases with sqlite3.connect()")
            return
        if event == "_winapi.CreateFile" and text(args[0]).startswith("\\\\.\\pipe\\"):
            return                                   # how Python talks to its own workers
        for i in path_events.get(event, ()):
            if i < len(args) and not isinstance(args[i], int):      # an int is an already-open file
                check_path(event, args[i], is_write(event, args, i))

    return hook


def _worker_arguments(args, prefix):
    """[python, flags..., "-c", code, rest...] -> the same worker, booted through this file."""
    args = [os.fsdecode(a) for a in args]
    if "-c" not in args or not all(a.startswith("-") or args[i] == "-X" for i, a in enumerate(args[1:args.index("-c")])):
        raise PermissionError("[TensorGrid sandbox] starting other programs is not allowed: " + " ".join(args))
    return [*prefix, CHILD, *args[args.index("-c") + 1:]]


def _guard_posix_workers(prefix):
    """Plain forks inherit the hook. Spawned workers and fork servers start a new Python."""
    try:
        import _posixsubprocess
    except ImportError:
        return
    fork_exec = _posixsubprocess.fork_exec

    def guarded_fork_exec(args, executables, *rest):
        return fork_exec(_worker_arguments(args, prefix), [os.fsencode(prefix[0])], *rest)

    _posixsubprocess.fork_exec = guarded_fork_exec


def _guard_python_workers(prefix):
    """Rewrite `python -c <code>`, used by multiprocessing and joblib, to boot through this file."""
    try:
        import _winapi
    except ImportError:
        return _guard_posix_workers(prefix)
    command_prefix = " ".join(f'"{part}"' for part in prefix)
    create_process = _winapi.CreateProcess
    worker = re.compile(r'"[^"]*"(?: "-[^"]*"| "[a-z_0-9=]+")* "-c" ("[^"]*"(?: "[^"]*")*)').fullmatch

    def start_worker(application, code, *rest):
        return create_process(application, f'{command_prefix} "{CHILD}" {code}', *rest)

    def start_process(application, command, *rest):
        match = worker(command) if isinstance(command, str) else None
        if match:
            return start_worker(application, match[1], *rest)
        return create_process(application, command, *rest)      # the hook refuses this

    _winapi.CreateProcess = start_process
    return start_worker.__code__


def _show_error(kind, error, trace):
    """Print the job's own traceback, without the guard's frames at either end."""
    here = _show_error.__code__.co_filename

    def ours(t):
        return t.tb_frame.f_code.co_filename in (here, "<frozen runpy>", runpy.__file__)

    first = trace
    while first is not None and ours(first):
        first = first.tb_next
    last = first
    while last is not None and last.tb_next is not None:
        if last.tb_next.tb_frame.f_code.co_filename == here:
            last.tb_next = None
        last = last.tb_next
    sys.__excepthook__(kind, error.with_traceback(first), first)


def main():
    root, log_path, budget, script, *args = sys.argv[1:]
    if hasattr(signal, "SIGBREAK"):
        signal.signal(signal.SIGBREAK, signal.default_int_handler)
    # -S prevents wheel .pth startup code from running before the F3 hook. Python
    # before 3.14 also needs the venv prefix restored explicitly when -S is used.
    venv = os.path.join(root, ".venv")
    if os.path.normcase(os.path.abspath(sys.executable)).startswith(os.path.normcase(venv + os.sep)):
        sys.prefix = sys.exec_prefix = venv
        version = f"python{sys.version_info.major}.{sys.version_info.minor}"
        lib = "Lib" if os.name == "nt" else os.path.join("lib", version)
        sys.path.append(os.path.join(venv, lib, "site-packages"))
    # The job runs from its own folder: its script dir first on sys.path, never the agent's.
    sys.path[:] = [p for p in sys.path if os.path.normcase(p) != os.path.normcase(os.path.dirname(__file__))]
    sys.path.insert(0, root)
    prefix = [sys.executable, "-I", "-S", "-B", "-u", "-X", "utf8", os.path.abspath(__file__), root, log_path, budget]
    hook = build_guard(root, log_path, int(budget), _guard_python_workers(prefix))
    if script == CHILD:
        code, *args = args
        sys.argv = ["-c", *args]
        run = compile(code, "<python worker>", "exec")
        namespace = vars(sys.modules["__main__"])
        sys.addaudithook(hook)
        del hook
        exec(run, namespace)
        return
    sys.argv = [script, *args]
    sys.path.insert(0, os.path.dirname(script))
    sys.excepthook = _show_error
    sys.addaudithook(hook)
    del hook
    runpy.run_path(script, run_name="__main__")


if __name__ == "__main__":
    main()
