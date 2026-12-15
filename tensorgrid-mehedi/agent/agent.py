"""F5 · TensorGrid worker agent — runs on the host's machine  (Member-2)

    pip install -r requirements.txt
    python agent.py --key <node key>                              # platform API at http://localhost:8000
    python agent.py --key <node key> --api http://localhost:5173/api
    python agent.py --key <node key> --simulate                   # no GPU: simulated, labelled values
    python agent.py --key <node key> --once                       # send one report and exit

The node key is on the host's Telemetry page (and My Nodes).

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
import json
import os
import re
import shlex
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from metrics import Sampler
from sandbox import JobWorkspace, PathViolation, _is_link, cleanup_stale, is_inside

MAX_UPLOAD_MB = 100           # same limit as the platform
JOB_TIMEOUT_HOURS = 24


class ApiError(Exception):
    def __init__(self, status: int, detail: str):
        super().__init__(f"{status}: {detail}")
        self.status, self.detail = status, detail


class JobError(Exception):
    """The job cannot run as specified (missing script, bad entry command…)."""


class Platform:
    """The TensorGrid API, seen from a node (every call carries X-Agent-Key)."""

    def __init__(self, api: str, key: str, timeout: float = 60):
        self.api, self.key, self.timeout = api.rstrip("/"), key, timeout

    def _call(self, method: str, path: str, body=None, raw: bytes | None = None, params: dict | None = None):
        url = self.api + path + (f"?{urllib.parse.urlencode(params)}" if params else "")
        headers = {"X-Agent-Key": self.key}
        data = raw
        if body is not None:
            data, headers["Content-Type"] = json.dumps(body).encode(), "application/json"
        elif raw is not None:
            headers["Content-Type"] = "application/octet-stream"
        req = urllib.request.Request(url, data=data, method=method, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as r:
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

    def next_job(self) -> dict | None:
        return self._call("GET", "/agent/jobs/next")["job"]

    def files(self, job_id: int) -> dict:
        return self._call("GET", f"/agent/jobs/{job_id}/files")

    def file_bytes(self, job_id: int, file_id: str, signature: str) -> bytes:
        return self._call("GET", f"/agent/jobs/{job_id}/files/{urllib.parse.quote(file_id)}",
                          params={"signature": signature})

    def upload(self, job_id: int, path: str, data: bytes) -> dict:
        return self._call("POST", f"/agent/jobs/{job_id}/outputs", raw=data, params={"path": path})

    def violation(self, job_id: int, v: dict) -> dict:
        return self._call("POST", "/agent/violations", body={**v, "job_id": job_id})

    def finish(self, job_id: int, status: str, exit_code: int | None) -> dict:
        return self._call("POST", f"/agent/jobs/{job_id}/finish", body={"status": status, "exit_code": exit_code})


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


def upload_results(api: Platform, ws: JobWorkspace, job_id: int, folders: list[str], say=log) -> int:
    """Upload every regular file in the job's output folders. Links are never followed."""
    sent = 0
    for folder in folders:
        base = ws.resolve(folder, "upload")
        if not base.is_dir():
            continue
        for dirpath, dirnames, filenames in os.walk(base, followlinks=False):
            dirnames[:] = [d for d in dirnames if not _is_link(os.path.join(dirpath, d))]
            for name in filenames:
                full = os.path.join(dirpath, name)
                rel = Path(full).relative_to(ws.root).as_posix()
                if _is_link(full) or not is_inside(full, ws.root):
                    say(f"  not uploaded (link): {rel}")
                    continue
                if os.path.getsize(full) > MAX_UPLOAD_MB * 1024 * 1024:
                    say(f"  not uploaded (over {MAX_UPLOAD_MB} MB): {rel}")
                    continue
                api.upload(job_id, rel, Path(full).read_bytes())
                sent += 1
    return sent


def run_job(api: Platform, job: dict, work_dir: str | Path, say=log,
            timeout: float | None = JOB_TIMEOUT_HOURS * 3600) -> str:
    """Run one job end to end; returns the final status reported to the platform."""
    jid, status, code = job["id"], "failed", None
    say(f"job {jid} '{job['name']}' started")
    try:
        with JobWorkspace(work_dir, jid) as ws:
            say(f"  isolated folder: {ws.root}")
            manifest = {"script_path": None, "config_path": None, "files": [], "skipped": []}
            if job.get("has_workspace"):
                manifest = api.files(jid)
                copied = 0
                for f in manifest["files"]:
                    try:
                        ws.write_file(f["path"], api.file_bytes(jid, f["id"], f["signature"]))
                        copied += 1
                    except PathViolation as e:
                        say(f"  not copied ({e.reason}): {f['path']}")
                say(f"  copied {copied} workspace file(s) from Google Drive"
                    + (f", {len(manifest['skipped'])} Google Docs file(s) skipped" if manifest.get("skipped") else ""))
            script, args = parse_entry(job.get("entry_command"), job.get("arguments"), manifest.get("script_path"))
            if not ws.resolve(script, "run").is_file():
                raise JobError(f"{script} is not in the workspace")
            folders = [job.get("output_dir") or "outputs", job.get("checkpoint_dir") or "checkpoints"]
            for d in folders:
                ws.resolve(d, "mkdir").mkdir(parents=True, exist_ok=True)
            env = {"TG_JOB_ID": jid, "TG_OUTPUT_DIR": folders[0], "TG_CHECKPOINT_DIR": folders[1]}
            if manifest.get("config_path"):
                env["TG_CONFIG_FILE"] = manifest["config_path"]

            say(f"  running: python {' '.join([script, *args])}")
            result = ws.run_python(script, args, timeout=timeout, env=env)
            for line in result.stdout.strip().splitlines()[-10:]:
                say(f"  | {line}")
            if result.returncode not in (0, 86) and result.stderr.strip():
                say(f"  ! {result.stderr.strip().splitlines()[-1]}")
            for v in result.blocked:
                api.violation(jid, v)
            if result.blocked:
                say(f"  {len(result.blocked)} blocked file access(es) reported")
            say(f"  saved {upload_results(api, ws, jid, folders, say)} result file(s) to Google Drive")
            code = result.returncode
            status = "stopped" if result.stopped else ("completed" if code == 0 else "failed")
        say(f"  folder removed: {not ws.root.exists()}")
    except (JobError, PathViolation) as e:
        say(f"  cannot run: {e}")
    except ApiError as e:
        say(f"  platform refused: {e.detail}")
    except Exception as e:  # noqa: BLE001 — any crash still ends the job cleanly
        say(f"  agent error: {e!r}")
    try:
        status = api.finish(jid, status, code)["status"]
    except (ApiError, OSError) as e:
        say(f"  could not report the result: {e}")
    say(f"job {jid} ended: {status}")
    return status


# ─────────────── the agent loop ───────────────
def heartbeats(api: Platform, sampler: Sampler, every: list, stop: threading.Event) -> None:
    last = None
    while True:
        try:
            r = api.heartbeat(sampler.read())
            every[0] = r.get("report_every_seconds", every[0])
            sampler.set_simulated_vram(r.get("vram_gb"))
            if r["status"] != last:
                log(f"node #{r['node_id']} is {r['status']}")
                last = r["status"]
        except ApiError as e:
            log(f"report refused: {e.detail}")
            if e.status == 401:
                stop.set()
                return
        except OSError as e:
            log(f"platform unreachable ({getattr(e, 'reason', e)}); retrying")
        if stop.wait(every[0]):
            return


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--key", default=os.getenv("TG_AGENT_KEY"), help="the node's worker-agent key")
    ap.add_argument("--api", default=os.getenv("TG_API", "http://localhost:8000"), help="TensorGrid API URL")
    ap.add_argument("--work-dir", default=str(Path(tempfile.gettempdir()) / "tensorgrid-agent"),
                    help="where isolated job folders are created")
    ap.add_argument("--simulate", action="store_true", help="simulate GPU values (labelled as simulated)")
    ap.add_argument("--no-jobs", action="store_true", help="only report telemetry, never take jobs")
    ap.add_argument("--once", action="store_true", help="send one report, print it and exit")
    args = ap.parse_args(argv)
    if not args.key:
        ap.error("--key is required (copy it from Telemetry or My Nodes)")

    api, sampler = Platform(args.api, args.key), Sampler(simulate=args.simulate)
    if args.once:
        report = sampler.read()
        print(json.dumps(report, indent=2))
        try:
            print(json.dumps(api.heartbeat(report), indent=2))
        except ApiError as e:
            print(f"refused: {e.detail}")
            return 1
        return 0

    removed = cleanup_stale(args.work_dir)
    log(f"TensorGrid agent -> {args.api}  ({'simulated GPU' if sampler.simulate else 'reading this machine'})")
    if removed:
        log(f"removed {len(removed)} leftover job folder(s) from an earlier run")
    stop, every = threading.Event(), [10]
    threading.Thread(target=heartbeats, args=(api, sampler, every, stop), daemon=True).start()
    try:
        while not stop.wait(every[0]):
            if args.no_jobs:
                continue
            try:
                job = api.next_job()
            except (ApiError, OSError):
                continue                       # the heartbeat thread already reports connection problems
            if job:
                run_job(api, job, args.work_dir)
    except KeyboardInterrupt:
        log("stopping")
        return 0
    return 1                                   # the loop only ends by itself when the key is refused


if __name__ == "__main__":
    sys.exit(main())
