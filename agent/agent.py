"""F5 · TensorGrid worker agent — runs on the host's machine  (Member-2)

    pip install -r requirements.txt
    python agent.py --key <node key>                              # platform API at http://localhost:8000
    python agent.py --key <node key> --api http://localhost:5173/api
    python agent.py --key <node key> --simulate                   # no GPU: simulated, labelled values
    python agent.py --key <node key> --once                       # send one report and exit

The node key is on the host's Telemetry page (and My Nodes).

Jobs run only in the training folder the host entered for the node on the website.

Every few seconds the agent reports GPU / VRAM / CPU / RAM usage and GPU
temperature; the platform turns these into the node's state (online / busy /
throttled / offline). When a job is queued on the node the agent:
  1. creates the job's isolated folder (F3 sandbox)
  2. copies the workspace files from the researcher's Google Drive into it (F6)
  3. runs the training script under the F3 guard and reports blocked accesses
  4. uploads the job's output and checkpoint folders to the researcher's Drive (F6)
  5. reports how the job ended — the folder is deleted in every case
Ctrl+C stops the agent; the node goes offline after a few missed reports.
"""
import argparse
import getpass
import json
import os
import re
import shlex
import shutil
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from execution import Cancelled, Control, JobError, prepare
from hardware import prepare_work_path
from metrics import Sampler, read_nvidia
from recovery import RecoveryCopy, recover_pending, worker_directory
from sandbox import JobWorkspace, PathViolation, _is_link, cleanup_stale, is_inside

class ApiError(Exception):
    def __init__(self, status: int, detail: str):
        super().__init__(f"{status}: {detail}")
        self.status, self.detail = status, detail


class Platform:
    """The TensorGrid API, seen from a node (every call carries X-Agent-Key)."""

    def __init__(self, api: str, key: str, timeout: float = 60):
        self.api, self.key, self.timeout = api.rstrip("/"), key, timeout

    def _call(self, method: str, path: str, body=None, raw=None, params=None,
              timeout=None, destination=None, check=None):
        url = self.api + path + (f"?{urllib.parse.urlencode(params)}" if params else "")
        headers = {"X-Agent-Key": self.key}
        data = raw
        if body is not None:
            data, headers["Content-Type"] = json.dumps(body).encode(), "application/json"
        elif raw is not None:
            headers["Content-Type"] = "application/octet-stream"
            headers["Content-Length"] = str(os.fstat(raw.fileno()).st_size)
        req = urllib.request.Request(url, data=data, method=method, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=timeout or self.timeout) as r:
                if destination is not None:
                    with destination.open("xb") as target:
                        while chunk := r.read(1024 * 1024):
                            check()
                            target.write(chunk)
                    return
                payload = r.read()
                is_json = r.headers.get("Content-Type", "").startswith("application/json")
                return json.loads(payload) if is_json else payload
        except urllib.error.HTTPError as e:
            text = e.read().decode(errors="replace")
            try:
                detail = json.loads(text).get("detail", text)
            except ValueError:
                detail = text
            raise ApiError(e.code, str(detail)) from None

    def heartbeat(self, report: dict) -> dict:
        return self._call("POST", "/agent/heartbeat", body=report)

    def config(self) -> dict:
        return self._call("GET", "/agent/config")

    def next_job(self) -> dict | None:
        return self._call("GET", "/agent/jobs/next", params={"protocol": 2})["job"]

    def files(self, job_id: int) -> dict:
        return self._call("GET", f"/agent/jobs/{job_id}/files")

    def download(self, job_id, item, destination, check):
        file_id = urllib.parse.quote(item["id"], safe="")
        self._call("GET", f"/agent/jobs/{job_id}/files/{file_id}", params={"signature": item["signature"]},
                   destination=destination, check=check)
        if destination.stat().st_size != item["size"]:
            raise JobError(f"Workspace file changed during download: {item['path']}. Submit again.")

    def upload(self, job_id: int, path: str, source: Path) -> dict:
        with source.open("rb") as data:
            return self._call("POST", f"/agent/jobs/{job_id}/outputs", raw=data, params={"path": path}, timeout=600)

    def recover(self, job_id, path, source):
        try:
            with source.open("rb") as data:
                self._call("POST", f"/agent/jobs/{job_id}/outputs", raw=data,
                           params={"path": path, "recovery": "true"}, timeout=600)
        except ApiError as exc:
            if exc.status != 410:  # Already received, or the researcher has chosen another checkpoint.
                raise OSError(exc.detail) from exc

    def control(self, job_id):
        return self._call("POST", f"/agent/jobs/{job_id}/control", timeout=4)

    def append_log(self, job_id, sequence, stream, content):
        return self._call("POST", f"/agent/jobs/{job_id}/logs", timeout=5,
                          body={"stream": stream, "content": content, "sequence": sequence})

    def violation(self, job_id: int, v: dict) -> dict:
        return self._call("POST", "/agent/violations", body={**v, "job_id": job_id})

    def finish(self, job_id, status, exit_code, message):
        return self._call("POST", f"/agent/jobs/{job_id}/finish",
                          body={"status": status, "exit_code": exit_code, "message": message})


def retry(operation, *args):
    for attempt in range(3):
        try:
            return operation(*args)
        except (OSError, ApiError) as exc:
            if attempt == 2 or (isinstance(exc, ApiError) and exc.status < 500):
                raise
            time.sleep(0.5 * (attempt + 1))


def log(msg: str) -> None:
    print(f"{time.strftime('%H:%M:%S')}  {msg}", flush=True)


# ─────────────── running one job ───────────────
def parse_entry(entry: str | None, arguments: str | None, marked_script: str | None) -> tuple[str, list[str]]:
    """'python train.py --epochs 3' -> ('train.py', ['--epochs', '3', *arguments])."""
    tokens = shlex.split(entry or "")
    if tokens and re.fullmatch(r"python(3(\.\d+)?)?(\.exe)?", os.path.basename(tokens[0]).lower()):
        tokens = tokens[1:]
    if not tokens:
        if not marked_script:
            raise JobError("no training script: set an entry command or mark the script in the workspace")
        tokens = [marked_script]
    if not tokens[0].lower().endswith(".py"):
        raise JobError("the entry command must run a Python script, e.g. 'python train.py'")
    return tokens[0], tokens[1:] + shlex.split(arguments or "")


def upload_results(api: Platform, ws: JobWorkspace, job_id: int, folders: list[str], say=log, *, skip=None) -> int:
    """Upload every regular file in the job's output folders. Links are never followed."""
    sent = 0
    failures = []
    for folder in folders:
        base = ws.resolve(folder, "upload")
        if not base.is_dir():
            continue
        uploads = []
        for dirpath, dirnames, filenames in os.walk(base, followlinks=False):
            dirnames[:] = [d for d in dirnames if not _is_link(os.path.join(dirpath, d))]
            for name in filenames:
                full = os.path.join(dirpath, name)
                rel = Path(full).relative_to(ws.root).as_posix()
                if _is_link(full) or not is_inside(full, ws.root):
                    say(f"  not uploaded (link): {rel}")
                    continue
                if not os.path.isfile(full):
                    continue
                try:
                    stat = os.stat(full)
                    if stat.st_nlink != 1 or (skip and skip.get(Path(full)) == (stat.st_mtime_ns, stat.st_size)):
                        continue
                    uploads.append((stat.st_mtime_ns, rel, Path(full)))
                except OSError as exc:
                    failures.append(f"{rel}: {exc}")
        # Drive creation order should reflect checkpoint age, not directory order.
        for _, rel, path in sorted(uploads):
            try:
                retry(api.upload, job_id, rel, path)
                sent += 1
            except (ApiError, OSError) as exc:
                failures.append(f"{rel}: {exc}")
    if failures:
        raise JobError(f"Drive synchronization failed for {len(failures)} file(s). {failures[0]}")
    return sent


def _stage(api, job_id, ws, check, say):
    manifest = api.files(job_id)
    for item in manifest["files"]:
        check()
        path = item["path"]
        target = ws.resolve(path, "download")
        if target.relative_to(ws.root).parts[0].casefold() in (".tmp", ".venv"):
            raise JobError("The workspace contains reserved runtime directories.")
        target.parent.mkdir(parents=True, exist_ok=True)
        api.download(job_id, item, target, check)
    skipped = len(manifest.get("skipped", []))
    say(f"  copied {len(manifest['files'])} workspace file(s) from Google Drive"
        + (f", {skipped} Google Docs file(s) skipped" if skipped else ""))
    return manifest


def sync_checkpoints(api, ws, jid, folder, seen, say):
    """Save stable versions under distinct Drive paths, including overwritten filenames."""
    base = ws.resolve(folder, "upload")
    candidates = []
    for root, dirs, files in os.walk(base):
        dirs[:] = [d for d in dirs if not _is_link(os.path.join(root, d))]
        for name in files:
            path = Path(root) / name
            if _is_link(path) or not is_inside(path, ws.root) or not path.is_file():
                continue
            stat = path.stat()
            version = (stat.st_mtime_ns, stat.st_size)
            if stat.st_nlink == 1 and stat.st_size and seen.get(path) != version and time.time() - stat.st_mtime >= 5:
                candidates.append((version, path))
    for version, path in sorted(candidates):
        try:
            with tempfile.TemporaryDirectory(dir=ws.base, prefix=f'job-{jid}-sync-') as tmp:
                snapshot = Path(tmp) / "snapshot"
                if _is_link(path) or not is_inside(path, ws.root):
                    continue
                shutil.copyfile(path, snapshot)
                current = path.stat()
                if (current.st_mtime_ns, current.st_size) != version:
                    continue
                remote = f"{folder}/snapshots/{version[0]}/{path.relative_to(base).as_posix()}"
                api.upload(jid, remote, snapshot)
                seen[path] = version
        except (OSError, ApiError) as exc:
            say(f"Checkpoint sync will retry: {exc}")


def _execute(api, job, ws, control, emit, say, timeout):
    jid = job["id"]
    control.check()
    manifest = _stage(api, jid, ws, control.check, say)
    script, args = parse_entry(job["entry_command"], job.get("arguments"), manifest.get("script_path"))
    if not ws.resolve(script, "run").is_file():
        raise JobError(f"{script} is not in the workspace")
    folders = [job["output_dir"], job["checkpoint_dir"]]
    for folder in folders:
        ws.resolve(folder, "mkdir").mkdir(parents=True, exist_ok=True)
    env = {"TG_JOB_ID": jid, "TG_OUTPUT_DIR": folders[0], "TG_CHECKPOINT_DIR": folders[1]}
    if manifest.get("resume_path"):
        env["TG_RESUME_CHECKPOINT"] = manifest["resume_path"]
    if manifest.get("config_path"):
        env["TG_CONFIG_FILE"] = manifest["config_path"]
    recovery = RecoveryCopy(ws)
    recovery.start(folders[1], manifest)
    staged = {}
    for item in manifest["files"]:
        if item["path"].casefold().startswith(folders[1].casefold() + "/"):
            path = ws.resolve(item["path"], "upload")
            stat = path.stat()
            staged[path] = (stat.st_mtime_ns, stat.st_size)
    try:
        python = prepare(ws, job["python_version"], job.get("dependency_file"), control.check, emit)
        emit("worker", f"Running {script}\n")
        done = threading.Event()
        seen = staged.copy()

        def monitor():
            while not done.wait(15):
                try:
                    sync_checkpoints(api, ws, jid, folders[1], seen, say)
                except (OSError, PathViolation) as exc:
                    say(f"Checkpoint scan will retry: {exc}")

        watcher = threading.Thread(target=monitor, daemon=True)
        watcher.start()
        try:
            result = ws.run_python(script, args, timeout, python, env, check=control.check, emit=emit)
        finally:
            done.set()
            watcher.join()
        code = result.returncode
        status = "completed" if code == 0 else "failed"
        message = None if code == 0 else f"Python exited with code {code}."
        # A training script can independently exit with the F3 guard's exit code.
        if result.stopped and ws.should_stop:
            status = "stopped"
            last = ws.violations[-1]
            message = f"Stopped after repeated workspace violations. Last one: {last['attempted_path']} ({last['reason']})."
    except Cancelled as exc:
        status, code, message = exc.status, None, str(exc)
    finally:
        # The process has exited and its writers are closed. Keep the assignment
        # open while synchronizing even when it ended because of cancellation.
        try:
            count = upload_results(api, ws, jid, folders, say, skip=staged)
            recovery.discard()
            say(f"  saved {count} result file(s) to Google Drive")
        except (OSError, ApiError, PathViolation, JobError, KeyboardInterrupt) as exc:
            recovery.capture()
            if isinstance(exc, KeyboardInterrupt):
                raise
            if control.action == "interrupted" or time.monotonic() - control.last_seen > 15:
                raise Cancelled("interrupted", "Worker lost contact during result synchronization.") from exc
            raise JobError(f"Drive synchronization failed: {exc}") from exc
    return status, code, message


def run_job(api: Platform, job: dict, work_dir: str | Path, say=log, timeout=None) -> str:
    """Execute a claimed job and acknowledge its final state only after synchronization."""
    jid = job["id"]
    status, code, message = "failed", None, None
    shutting_down = False
    sequence = 0
    log_lock = threading.Lock()

    def emit(stream, text):
        nonlocal sequence
        with log_lock:
            sequence += 1
            retry(api.append_log, jid, sequence, stream, text)

    say(f"job {jid} '{job['name']}' started")
    try:
        with Control(api, job) as control, JobWorkspace(work_dir, jid) as ws:
            try:
                status, code, message = _execute(api, job, ws, control, emit, say, timeout)
            finally:
                for violation in ws.violations:
                    api.violation(jid, violation)
    except Cancelled as exc:
        status, message = exc.status, str(exc)
    except KeyboardInterrupt:
        shutting_down = True
        status, message = "interrupted", "Worker shut down."
    except Exception as exc:
        status, message = "failed", str(exc) or type(exc).__name__
    if message:
        say(f"  {message}")
        message = message[:500]
    try:
        status = retry(api.finish, jid, status, code, message)["status"]
    except (ApiError, OSError) as exc:
        say(f"  could not report the result: {exc}")
    say(f"job {jid} ended: {status}")
    if shutting_down:
        raise KeyboardInterrupt
    return status


def heartbeats(api: Platform, sampler: Sampler, every: list, stop: threading.Event,
               sample_now: threading.Event | None = None) -> None:
    last = None
    while not stop.is_set():
        try:
            r = api.heartbeat(sampler.read())
            every[0] = r.get("report_every_seconds", every[0])
            sampler.set_simulated_vram(r.get("vram_gb"))
            moved = r.get("work_path", sampler.work_path) != sampler.work_path
            if moved:
                sampler.work_path = r["work_path"]
                log(f"training folder is now {sampler.work_path}")
            state = (r["status"], r.get("verification_status"), r.get("mismatched_fields"))
            if state != last:
                info = f", hardware {state[1]}" if state[1] else ""
                if state[2]:
                    info += " (" + ", ".join(state[2]) + ")"
                log(f"node #{r['node_id']} is {r['status']}{info}")
                last = state
            if moved:
                continue                       # report the new folder and its free space right away
        except ApiError as e:
            log(f"report refused: {e.detail}")
            if e.status == 401:
                stop.set()
                return
        except OSError as e:
            log(f"platform unreachable ({getattr(e, 'reason', e)}); retrying")
        if sample_now is None:
            stop.wait(every[0])
        else:
            sample_now.wait(every[0])
            sample_now.clear()


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--key", default=os.getenv("TG_AGENT_KEY"), help="the node's worker-agent key")
    ap.add_argument("--prompt-key", action="store_true", help="read the node key without echoing it")
    ap.add_argument("--api", default=os.getenv("TG_API", "http://localhost:8000"), help="TensorGrid API URL")
    ap.add_argument("--work-dir", help=argparse.SUPPRESS)      # replaced by the folder set on the website
    ap.add_argument("--simulate", action="store_true", help="simulate GPU values (labelled as simulated)")
    ap.add_argument("--no-jobs", action="store_true", help="only report telemetry, never take jobs")
    ap.add_argument("--once", action="store_true", help="send one report, print it and exit")
    args = ap.parse_args(argv)
    if args.prompt_key:
        args.key = getpass.getpass("Node API key: ").strip()
    if not args.key:
        ap.error("--key is required (copy it from Telemetry or My Nodes)")

    if args.work_dir:
        log("--work-dir is ignored. Set the training folder on the website: My Nodes > Edit.")

    api, sampler = Platform(args.api, args.key), Sampler(simulate=args.simulate)
    if args.once:
        try:
            sampler.work_path = api.config()["work_path"]
        except ApiError as e:
            print(f"refused: {e.detail}")
            return 1
        report = sampler.read()
        print(json.dumps(report, indent=2))
        try:
            print(json.dumps(api.heartbeat(report), indent=2))
        except ApiError as e:
            print(f"refused: {e.detail}")
            return 1
        return 0

    try:
        return serve(api, sampler, args)
    except KeyboardInterrupt:
        log("stopping")
        return 0


def serve(api, sampler, args):
    log(f"TensorGrid agent -> {args.api}  ({'simulated GPU' if sampler.simulate else 'reading this machine'})")
    stop, every, sample_now = threading.Event(), [10], threading.Event()
    problem = None
    while True:                                # the first report must already name the right folder
        try:
            sampler.work_path = api.config()["work_path"]
            break
        except (ApiError, OSError) as exc:
            if isinstance(exc, ApiError) and exc.status == 401:
                log(f"refused: {exc.detail}")
                return 1
            if str(exc) != problem:
                problem = str(exc)
                log(f"could not read this node's settings ({problem}); retrying")
            time.sleep(5)
    threading.Thread(target=heartbeats, args=(api, sampler, every, stop, sample_now), daemon=True).start()

    problem = None
    while not stop.is_set():
        chosen, opened = sampler.work_path, False
        try:
            folder = prepare_work_path(chosen)
            with worker_directory(folder, args.api, args.key) as base:
                opened, problem = True, None
                log(f"training folder: {folder}")
                take_jobs(api, sampler, args, base, chosen, stop, every, sample_now)
        except (ValueError, OSError) as exc:
            if isinstance(exc, OSError) and not opened:
                log(f"Another worker for this node is already using {chosen}: {exc}")
                return 1
            if str(exc) != problem:
                problem = str(exc)
                log(f"no jobs will run: {problem}")
            stop.wait(every[0])
    return 1                                   # the loop only ends by itself when the key is refused


def take_jobs(api, sampler, args, folder, chosen, stop, every, sample_now):
    """Run queued jobs in `folder` until the agent stops or the host picks another folder."""
    # A crash can leave a checkpoint in the old sandbox. Rescue it before cleanup.
    recover_pending(api, folder, log)
    removed = cleanup_stale(folder)
    if removed:
        log(f"removed {len(removed)} leftover job folder(s) from an earlier run")
    retry_at = time.monotonic() + 30
    check_next = False
    while not stop.wait(0 if check_next else every[0]):
        check_next = False
        if time.monotonic() >= retry_at:
            recover_pending(api, folder, log)
            retry_at = time.monotonic() + 30
        if sampler.work_path != chosen:
            if list(folder.glob("pending-*.json")):
                continue                       # deliver the last checkpoint before leaving this folder
            return
        if args.no_jobs or args.simulate or not read_nvidia():
            continue
        try:
            job = api.next_job()
        except (ApiError, OSError):
            continue                           # the heartbeat thread already reports connection problems
        if job:
            # Short jobs can finish before the next scheduled F5 heartbeat.
            sampler.training = True
            sample_now.set()
            try:
                run_job(api, job, folder)
            finally:
                sampler.training = False
            # Recheck the server queue immediately after sync. It may now be paused or closed.
            check_next = True


if __name__ == "__main__":
    sys.exit(main())
