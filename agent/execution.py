"""F8 process supervision. Commands are argument lists and never go through a shell."""
import codecs
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import sys
import threading
import time

import psutil
from packaging.requirements import InvalidRequirement, Requirement


class JobError(Exception):
    """The worker cannot carry out the run specification."""


class Cancelled(Exception):
    def __init__(self, status, reason):
        super().__init__(reason)
        self.status = status


class Control:
    """Keep checking the rental even during slow transfers, setup and final sync."""

    def __init__(self, api, job):
        self.api = api
        self.job_id = job["id"]
        self.closed = threading.Event()
        self.action = None
        self.deadline = time.monotonic() + job["remaining_seconds"]
        self.last_seen = time.monotonic()
        self.thread = threading.Thread(target=self._watch, daemon=True)

    def _refresh(self):
        sent = time.monotonic()
        response = self.api.control(self.job_id)
        self.last_seen = sent
        self.deadline = sent + response["remaining_seconds"]
        if response["action"]:
            self.action = response["action"]

    def _watch(self):
        while not self.closed.is_set():
            remaining = self.deadline - time.monotonic()
            interval = 1 if self.action or remaining <= 0 else min(1, max(0.1, remaining / 2))
            if self.closed.wait(interval):
                break
            try:
                self._refresh()
            except Exception:
                # A short network outage is recoverable. The local deadline still applies.
                continue

    def __enter__(self):
        self._refresh()
        self.thread.start()
        return self

    def __exit__(self, *exc):
        self.closed.set()
        self.thread.join(timeout=5)

    def check(self):
        if self.action == "stopped":
            raise Cancelled("stopped", "Stop requested.")
        if self.action or time.monotonic() >= self.deadline:
            raise Cancelled("interrupted", "The rental ended or the worker became unavailable.")
        if time.monotonic() - self.last_seen > 15:
            raise Cancelled("interrupted", "Lost contact with the job server.")


def _interrupt(process):
    """Give the training script a chance to flush files, then reap its process tree."""
    if process.poll() is not None:
        return
    try:
        children = psutil.Process(process.pid).children(recursive=True)
    except psutil.NoSuchProcess:
        children = []
    try:
        if os.name == "nt":
            process.send_signal(signal.CTRL_BREAK_EVENT)
        else:
            os.killpg(process.pid, signal.SIGINT)
        process.wait(timeout=3)
    except (OSError, subprocess.TimeoutExpired):
        pass
    for child in reversed(children):
        try:
            child.kill()
        except psutil.NoSuchProcess:
            pass
    if process.poll() is None:
        process.kill()
    process.wait()


class _ProcessTree:
    """Make sure no worker process outlives the job, even if its parent already exited."""

    def __init__(self, process):
        self.process, self.job = process, None
        if os.name != "nt":
            return
        import ctypes
        from ctypes import wintypes
        self.kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        self.kernel.CreateJobObjectW.restype = wintypes.HANDLE
        self.kernel.CreateJobObjectW.argtypes = [ctypes.c_void_p, wintypes.LPCWSTR]
        self.kernel.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
        self.kernel.SetInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p,
                                                        wintypes.DWORD]
        self.kernel.TerminateJobObject.argtypes = [wintypes.HANDLE, wintypes.UINT]
        self.kernel.CloseHandle.argtypes = [wintypes.HANDLE]
        self.job = self.kernel.CreateJobObjectW(None, None)
        if self.job:
            # JOBOBJECT_EXTENDED_LIMIT_INFORMATION with KILL_ON_JOB_CLOSE: training also ends
            # when the agent itself is killed.
            size = 144 if ctypes.sizeof(ctypes.c_void_p) == 8 else 112
            limits = ctypes.create_string_buffer(size)
            ctypes.c_uint32.from_buffer(limits, 16).value = 0x2000
            self.kernel.SetInformationJobObject(self.job, 9, limits, size)
            self.kernel.AssignProcessToJobObject(self.job, int(process._handle))

    def close(self):
        if self.job:
            self.kernel.TerminateJobObject(self.job, 1)
            self.kernel.CloseHandle(self.job)
            self.job = None
        elif os.name != "nt":
            try:
                os.killpg(self.process.pid, signal.SIGKILL)
            except (ProcessLookupError, PermissionError):
                pass


def supervise(command, cwd, env, check, emit, timeout=None):
    """Drain both pipes independently so a blocked log upload cannot delay cancellation."""
    check()
    started = time.monotonic()
    process = subprocess.Popen(
        command, cwd=cwd, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        creationflags=subprocess.CREATE_NEW_PROCESS_GROUP if os.name == "nt" else 0,
        start_new_session=os.name != "nt",
    )
    tree = _ProcessTree(process)
    failures = []
    pending = {"stdout": "", "stderr": ""}
    lock = threading.Lock()
    done = threading.Event()

    def write(stream, data, flush=False):
        with lock:
            text = pending[stream] + data
            while len(text) >= 12000:
                emit(stream, text[:12000])
                text = text[12000:]
            end = len(text) if flush else max(text.rfind("\n"), text.rfind("\r")) + 1
            if end:
                emit(stream, text[:end])
            pending[stream] = text[end:]

    def flush_partial():
        # A progress message can be flushed by the script without a newline.
        # Keep network writes off the thread enforcing the rental deadline.
        try:
            while not done.wait(0.25):
                for stream in pending:
                    write(stream, "", flush=True)
        except Exception as exc:
            failures.append(exc)

    def drain(pipe, stream):
        decoder = codecs.getincrementaldecoder("utf-8")("replace")
        try:
            with pipe:
                while chunk := pipe.read1(8192):
                    write(stream, decoder.decode(chunk))
                write(stream, decoder.decode(b"", final=True), flush=True)
        except Exception as exc:
            failures.append(exc)

    readers = [threading.Thread(target=drain, args=(pipe, name), daemon=True)
               for pipe, name in ((process.stdout, "stdout"), (process.stderr, "stderr"))]
    readers.append(threading.Thread(target=flush_partial, daemon=True))
    for reader in readers:
        reader.start()
    try:
        while process.poll() is None:
            check()
            if failures:
                raise failures[0]
            if timeout is not None and time.monotonic() - started >= timeout:
                raise Cancelled("interrupted", "The job reached its time limit.")
            time.sleep(0.1)
    finally:
        done.set()
        _interrupt(process)
        tree.close()                 # before joining: a leftover worker would keep the pipes open
        for reader in readers:
            reader.join()
    if failures:
        raise failures[0]
    return process.returncode


def _interpreter(version):
    if not re.fullmatch(r"3\.\d{1,2}", version):
        raise JobError("Invalid Python version.")
    if version == f"{sys.version_info.major}.{sys.version_info.minor}":
        return sys.executable
    command = shutil.which("python" + version)
    launcher = shutil.which("py") if os.name == "nt" else None
    if not command and not launcher:
        raise JobError(f"Python {version} is not installed on this node.")
    probe = [command] if command else [launcher, "-" + version]
    result = subprocess.run([*probe, "-I", "-S", "-c",
                             "import sys; print('%d.%d' % sys.version_info[:2]); print(sys.executable)"],
                            capture_output=True, text=True, timeout=10)
    lines = result.stdout.splitlines()
    if result.returncode or len(lines) != 2 or lines[0] != version:
        raise JobError(f"Python {version} is not installed on this node.")
    return lines[1]


def _requirements(path):
    """Only install named wheels. Never run build scripts or interpret pip options from Drive.

    The one exception is PyTorch's own package index, which has the CUDA builds:
    on Windows the PyPI build of torch cannot use the GPU.
    """
    packages, indexes = [], []
    for number, raw in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        if option := re.fullmatch(r"(?:-i|--index-url|--extra-index-url)(?:\s+|=)(\S+)", line):
            url = option[1].rstrip("/")
            if re.fullmatch(r"https://download\.pytorch\.org/whl(/[a-z0-9.]+)?", url):
                indexes += ["--extra-index-url", url]
            elif url != "https://pypi.org/simple":
                raise JobError(f"Invalid dependency index on line {number}. "
                               "Only https://download.pytorch.org/whl/... is supported.")
            continue
        try:
            package = Requirement(line)
        except InvalidRequirement:
            raise JobError(f"Invalid dependency on line {number}. Use one pip package per line.")
        if package.url:
            raise JobError(f"Dependency URLs are not supported (line {number}).")
        packages.append(str(package))
    return packages, indexes


def prepare(ws, version, dependency_file, check, emit):
    interpreter = _interpreter(version)
    root = ws.root / ".venv"
    tmp = str(ws.root / ".tmp")
    env = {"TEMP": tmp, "TMP": tmp, "TMPDIR": tmp, "HOME": tmp, "USERPROFILE": tmp,
           "PATH": str(Path(interpreter).parent)}
    if os.name == "nt":
        env["SYSTEMROOT"] = os.environ["SYSTEMROOT"]
    emit("worker", f"Preparing Python {version}\n")
    # Never run pip in the researcher's working directory, or inherit the host's credentials.
    create = [interpreter, "-I", "-m", "venv", "--without-pip", str(root)]
    if supervise(create, tmp, env, check, emit):
        raise JobError(f"Could not create the Python {version} environment.")
    python = root / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    if dependency_file:
        packages, indexes = _requirements(ws.resolve(dependency_file, "dependencies"))
        if packages:
            if os.name == "nt" and not indexes and any(Requirement(p).name.lower() == "torch" for p in packages):
                emit("worker", "Note: this installs the CPU-only build of PyTorch. To train on the GPU, add a line "
                               "such as --index-url https://download.pytorch.org/whl/<cuda version> "
                               f"to {dependency_file} (see pytorch.org/get-started).\n")
            install = [sys.executable, "-I", "-m", "pip", "--isolated", "--python", str(python),
                       "--disable-pip-version-check", "install", "--no-input", "--no-cache-dir",
                       "--only-binary=:all:", "--no-compile", *indexes, *packages]
            if supervise(install, tmp, env, check, emit):
                raise JobError("Dependency installation failed. Check the package versions and available wheels.")
    return str(python)
