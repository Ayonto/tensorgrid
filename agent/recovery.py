"""Keep only an unsynchronized checkpoint across a worker outage or restart."""
import hashlib
import json
import os
from pathlib import Path
import re
from contextlib import contextmanager

from sandbox import JobWorkspace, PathViolation, _is_link, is_inside


@contextmanager
def worker_directory(base, api, key):
    """Isolate agents sharing a host. Do not clean another live agent's job files."""
    # Keep the name short: installed packages have long paths and Windows allows 260 characters.
    identity = hashlib.sha256((api.rstrip("/") + "\0" + key).encode()).hexdigest()[:10]
    folder = Path(base).resolve() / ("tg-" + identity)
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    if _is_link(folder) or _is_link(folder / ".lock"):
        raise OSError("The worker directory and lock cannot be links.")
    with (folder / ".lock").open("a+b") as lock:
        lock.seek(0)
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield folder


class RecoveryCopy:
    def __init__(self, ws):
        self.ws = ws
        self.marker = ws.base / f"pending-{ws.job_id}.json"
        self.data = ws.base / f"pending-{ws.job_id}.bin"

    def write(self, state):
        temp = self.marker.with_suffix(".tmp")
        temp.unlink(missing_ok=True)
        with temp.open("x", encoding="utf-8") as stream:
            json.dump(state, stream)
            stream.flush()
            os.fsync(stream.fileno())
        temp.replace(self.marker)

    def start(self, folder, manifest):
        # Never recover a staged input or the previous worker's resume file.
        inputs = [f["path"] for f in manifest["files"] if f["path"].casefold().startswith(folder.casefold() + "/")]
        self.write({"folder": folder, "inputs": inputs})

    def discard(self):
        self.data.unlink(missing_ok=True)
        self.marker.unlink(missing_ok=True)

    def capture(self):
        if _is_link(self.marker) or _is_link(self.data) or _is_link(self.ws.root):
            raise OSError("Unsafe recovery path")
        state = json.loads(self.marker.read_text(encoding="utf-8"))
        if self.data.exists():
            if not self.data.is_file() or self.data.stat().st_nlink != 1:
                raise OSError("Invalid recovery copy")
            return state["remote"]
        folder = state["folder"]
        ignored = {name.casefold() for name in state["inputs"]}
        root = self.ws.resolve(folder, "upload")
        newest = None
        for directory, dirs, files in os.walk(root):
            dirs[:] = [d for d in dirs if not _is_link(os.path.join(directory, d))]
            for name in files:
                path = Path(directory) / name
                if (path.relative_to(self.ws.root).as_posix().casefold() in ignored
                        or _is_link(path) or not is_inside(path, self.ws.root) or not path.is_file()):
                    continue
                stat = path.stat()
                if stat.st_nlink == 1 and stat.st_size and (not newest or stat.st_mtime_ns > newest[0]):
                    newest = stat.st_mtime_ns, path
        if not newest:
            self.discard()
            return None
        path = newest[1]
        state["remote"] = folder + "/recovered/" + path.name
        self.write(state)
        # Same volume, so even a large checkpoint needs no second disk allocation.
        path.replace(self.data)
        # After capture the queue only needs the destination checkpoint path.
        self.write({"remote": state["remote"]})
        return state["remote"]


def recover_pending(api, base, say):
    for marker in Path(base).glob("pending-*.json"):
        match = re.fullmatch(r"pending-(\d+)\.json", marker.name)
        if not match:
            continue
        jid = int(match[1])
        copy = RecoveryCopy(JobWorkspace(base, jid))
        try:
            path = copy.capture()
            if not path:
                continue
            # Remove the training inputs now, before any slow network transfer.
            copy.ws.cleanup()
            api.recover(jid, path, copy.data)
            copy.discard()
            say(f"Job {jid} recovery checkpoint synchronized.")
        except (OSError, ValueError, KeyError, PathViolation) as exc:
            say(f"Job {jid} checkpoint recovery will retry: {exc}")
