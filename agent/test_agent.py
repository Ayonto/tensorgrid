"""Tests for the F5 worker agent.   Run:  cd agent && python -m pytest -q

The platform is replaced by an in-memory fake; jobs really run in the F3 sandbox.
"""
import os
import sys
import textwrap
import threading

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import metrics  # noqa: E402
from agent import ApiError, JobError, heartbeats, parse_entry, run_job, upload_results  # noqa: E402
from sandbox import JobWorkspace  # noqa: E402
from test_sandbox import make_link  # noqa: E402


# ── hardware readings ──
def test_worker_can_request_a_report_before_next_interval():
    sample_now, stop, received = threading.Event(), threading.Event(), threading.Event()
    reports = []

    class Reports:
        def heartbeat(self, report):
            reports.append(report)
            received.set()
            return {"status": "busy", "node_id": 1}

    thread = threading.Thread(target=heartbeats, args=(Reports(), metrics.Sampler(simulate=True),
                                                       [60], stop, sample_now), daemon=True)
    thread.start()
    try:
        assert received.wait(2)
        received.clear()
        sample_now.set()
        assert received.wait(2)
        assert len(reports) == 2
    finally:
        stop.set()
        sample_now.set()
        thread.join(timeout=2)


def test_no_gpu_means_simulated_and_labelled(monkeypatch):
    monkeypatch.setattr(metrics, "read_nvidia", lambda: None)
    report = metrics.Sampler(seed=1).read()
    assert report["simulated"] is True and report["gpu_name"] == "Simulated GPU"
    assert report["cuda_version"] is None
    assert "cpu_model" not in report and "python_versions" not in report
    assert 0 <= report["gpu_util_pct"] <= 100 and report["vram_used_gb"] <= report["vram_total_gb"]


def test_real_gpu_readings_are_not_labelled_simulated(monkeypatch):
    if metrics.psutil is None:
        pytest.skip("psutil not installed")
    monkeypatch.setattr(metrics, "read_nvidia", lambda: {
        "gpu_name": "NVIDIA GeForce RTX 3060", "gpu_util_pct": 37.0, "vram_used_gb": 2.0, "vram_total_gb": 12.0,
        "gpu_temp_c": 55.0, "driver_version": "551.86"})
    report = metrics.Sampler().read()
    assert report["simulated"] is False and report["gpu_temp_c"] == 55.0
    assert 0 < report["ram_total_gb"] and 0 <= report["cpu_util_pct"] <= 100


def test_forced_simulation_ignores_the_gpu(monkeypatch):
    monkeypatch.setattr(metrics, "read_nvidia", lambda: pytest.fail("GPU must not be read"))
    sampler = metrics.Sampler(simulate=True, seed=2)
    sampler.set_simulated_vram(12)
    report = sampler.read()
    assert report["simulated"] is True and report["vram_total_gb"] == 12
    assert "storage_gb" not in report and "cpu_cores" not in report


def test_real_report_includes_current_inventory_and_training_disk(monkeypatch, tmp_path):
    import hardware
    from types import SimpleNamespace

    monkeypatch.setattr(metrics, "_run", lambda args: "RTX 3060, 37, 2048, 12288, 55, 551.86\n")
    monkeypatch.setattr(hardware, "cpu_model", lambda: "Ryzen 9 5900X")
    monkeypatch.setattr(hardware.psutil, "cpu_count", lambda logical: 24 if logical else 12)
    free = [100]

    def disk(path):
        assert os.path.samefile(path, tmp_path / "future" / "jobs")
        return SimpleNamespace(free=free[0] * 2**30)
    monkeypatch.setattr(hardware.psutil, "disk_usage", disk)
    monkeypatch.setattr(hardware, "available_python", lambda: ["3.11", "3.13"])
    chosen = str(tmp_path / "future" / "jobs")
    sampler = metrics.Sampler(work_path=chosen)
    report = sampler.read()
    assert not report["simulated"] and report["gpu_name"] == "RTX 3060"
    assert report["cpu_cores"] == 12 and report["cpu_model"] == "Ryzen 9 5900X"
    assert report["free_disk_gb"] == 100 and report["work_path"] == chosen and report["python_versions"] == ["3.11", "3.13"]
    monkeypatch.setattr(hardware, "cpu_model", lambda: "Ryzen 9 7900X")
    assert sampler.read()["cpu_model"] == "Ryzen 9 7900X"
    # A running job uses up space. The report keeps the reading from before it started.
    free[0], sampler.training = 60, True
    assert sampler.read()["free_disk_gb"] == 100
    sampler.training = False
    assert sampler.read()["free_disk_gb"] == 60
    monkeypatch.setattr(hardware.psutil, "disk_usage", lambda path: (_ for _ in ()).throw(OSError("unplugged")))
    report = sampler.read()
    assert report["free_disk_gb"] is None and "unplugged" in report["work_path_error"]


def test_training_folder_problems_are_explained(tmp_path):
    from hardware import disk, prepare_work_path
    taken = tmp_path / "file.txt"
    taken.write_text("x")
    missing_drive = next((f"{c}:\\jobs" for c in "QWYZ" if not os.path.exists(f"{c}:\\")), None)
    cases = [(None, "No training folder"), ("jobs", "not a full path"), (str(taken), "cannot be used")]
    if os.name == "nt":
        cases += [("/srv/jobs", "not a full path"), (missing_drive, "was not found")]
    for path, reason in cases:
        report = disk(path)
        assert reason in report["work_path_error"] and report["free_disk_gb"] is None, path
    assert prepare_work_path(str(tmp_path / "new" / "jobs")).is_dir()
    assert disk(str(tmp_path))["free_disk_gb"] > 0


def test_worker_uses_only_the_chosen_folder_and_follows_a_change(tmp_path, monkeypatch):
    import argparse
    import agent as worker
    first, second = tmp_path / "first", tmp_path / "second"
    used = []

    class Api:
        path = str(first)
        jobs = 0

        def config(self):
            return {"work_path": self.path}

        def heartbeat(self, report):
            return {"status": "online", "node_id": 1, "report_every_seconds": 0.05, "work_path": self.path}

        def next_job(self):
            self.jobs += 1
            return {"id": self.jobs, "name": "job"} if self.jobs <= 2 else None

    def fake_run(api, job, folder):
        used.append(folder.parent)
        api.path = str(second)
        if len(used) == 2:
            raise KeyboardInterrupt

    api = Api()
    monkeypatch.setattr(worker, "read_nvidia", lambda: {"gpu_name": "x"})
    monkeypatch.setattr(worker, "run_job", fake_run)
    sampler = metrics.Sampler(simulate=True)
    # The first job switches the folder on the website. Queue the second once the worker has heard of it.
    real_next = api.next_job
    api.next_job = lambda: real_next() if not used or sampler.work_path == str(second) else None
    with pytest.raises(KeyboardInterrupt):
        worker.serve(api, sampler, argparse.Namespace(api="http://test", key="k", no_jobs=False, simulate=False))
    assert used == [first.resolve(), second.resolve()]


def test_python_discovery_checks_executables_and_ignores_mislabeled_versions(monkeypatch, tmp_path):
    import hardware
    current = f"{sys.version_info.major}.{sys.version_info.minor}"
    alt = "3.10" if current != "3.10" else "3.11"
    for v in (alt, "3.99"):
        (tmp_path / ("python" + v + (".exe" if os.name == "nt" else ""))).touch()
    monkeypatch.setattr(hardware.os, "get_exec_path", lambda: [str(tmp_path), str(tmp_path / "missing")])
    monkeypatch.setattr(hardware.shutil, "which", lambda name: name if name.startswith("python") else None)
    monkeypatch.setattr(hardware, "_command", lambda args: alt)
    assert set(hardware.available_python()) == {current, alt}


def test_nvidia_smi_output_is_parsed(monkeypatch):
    monkeypatch.setattr(metrics, "_run", lambda a: "NVIDIA GeForce RTX 3060, 37, 2048, 12288, 55, 551.86\n")
    assert metrics.read_nvidia() == {"gpu_name": "NVIDIA GeForce RTX 3060", "gpu_util_pct": 37.0,
                                     "vram_used_gb": 2.0, "vram_total_gb": 12.0, "gpu_temp_c": 55.0,
                                     "driver_version": "551.86"}
    monkeypatch.setattr(metrics, "_run", lambda a: "Laptop GPU, [N/A], 512, 4096, [N/A], 531.0\n")
    assert metrics.read_nvidia() is None
    monkeypatch.setattr(metrics, "_run", lambda a: None)
    assert metrics.read_nvidia() is None


@pytest.mark.parametrize("header, version", [
    ("| NVIDIA-SMI 551.86   Driver Version: 551.86   CUDA Version: 12.4 |", "12.4"),
    ("| NVIDIA-SMI 610.88   KMD Version: 610.88   CUDA UMD Version: 13.3 |", "13.3"),
])
def test_cuda_version_from_both_header_styles(monkeypatch, header, version):
    monkeypatch.setattr(metrics, "_run", lambda a: header)
    assert metrics.read_cuda_version() == version


def test_simulated_gpu_stays_plausible():
    gpu = metrics.SimulatedGpu(vram_total_gb=24, seed=3)
    for _ in range(500):
        r = gpu.read()
        assert 2 <= r["gpu_util_pct"] <= 99 and 20 < r["gpu_temp_c"] < 90 and 0 < r["vram_used_gb"] < 24


# ── entry command ──
@pytest.mark.parametrize("entry, args, marked, expected", [
    ("python train.py", None, None, ("train.py", [])),
    ("python3 src/train.py --epochs 3", "--lr 0.01", None, ("src/train.py", ["--epochs", "3", "--lr", "0.01"])),
    ("train.py", None, None, ("train.py", [])),
    ("", "--fast", "main.py", ("main.py", ["--fast"])),
])
def test_entry_command(entry, args, marked, expected):
    assert parse_entry(entry, args, marked) == expected


@pytest.mark.parametrize("entry", ["bash run.sh", "python", "rm -rf /"])
def test_entry_command_must_be_a_python_script(entry):
    with pytest.raises(JobError):
        parse_entry(entry, None, None)


# ── running a job ──
class FakePlatform:
    def __init__(self, files: dict[str, bytes], script_path="train.py", config_path="config.yaml"):
        self.store = {f"id{i}": (p, d) for i, (p, d) in enumerate(files.items())}
        self.script_path, self.config_path = script_path, config_path
        self.uploads, self.violations, self.finished = {}, [], None
        self.logs = []

    def files(self, job_id):
        return {"script_path": self.script_path, "config_path": self.config_path, "skipped": ["Notes"],
                "files": [{"id": i, "path": p, "size": len(d), "signature": f"sig-{i}"}
                          for i, (p, d) in self.store.items()]}

    def download(self, job_id, item, destination, check):
        assert item["signature"] == f"sig-{item['id']}"
        destination.write_bytes(self.store[item["id"]][1])

    def control(self, job_id):
        return {"action": None, "remaining_seconds": 60}

    def append_log(self, job_id, sequence, stream, content):
        self.logs.append((sequence, stream, content))

    def upload(self, job_id, path, data):
        self.uploads[path] = data.read_bytes()
        return {"id": len(self.uploads)}

    def violation(self, job_id, v):
        self.violations.append(v)
        return {}

    def finish(self, job_id, status, exit_code, message):
        self.message = message
        self.finished = (status, exit_code)
        return {"id": job_id, "status": status}


TRAIN = textwrap.dedent('''
    import os
    cfg = open(os.environ["TG_CONFIG_FILE"]).read().strip()
    rows = open("data/train.csv").read().splitlines()
    os.makedirs(os.path.join(os.environ["TG_OUTPUT_DIR"], "plots"), exist_ok=True)
    open(os.path.join(os.environ["TG_OUTPUT_DIR"], "metrics.txt"), "w").write(f"{cfg} rows={len(rows)}")
    open(os.path.join(os.environ["TG_OUTPUT_DIR"], "plots", "loss.csv"), "w").write("0.9,0.5")
    open(os.path.join(os.environ["TG_CHECKPOINT_DIR"], "epoch1.pt"), "wb").write(b"ckpt")
    print("done", os.environ["TG_JOB_ID"])
''')
JOB = {"id": 7, "name": "resnet", "entry_command": "python train.py", "arguments": None,
       "python_version": f"{sys.version_info.major}.{sys.version_info.minor}", "remaining_seconds": 60,
       "output_dir": "outputs", "checkpoint_dir": "checkpoints", "has_workspace": True}


def run(platform, tmp_path, job=JOB):
    lines = []
    status = run_job(platform, job, tmp_path / "work", say=lines.append, timeout=60)
    return status, lines


def test_job_runs_from_workspace_and_saves_results(tmp_path):
    p = FakePlatform({"train.py": TRAIN.encode(), "config.yaml": b"epochs: 3", "data/train.csv": b"a\nb\nc"})
    status, lines = run(p, tmp_path)
    assert status == "completed" and p.finished == ("completed", 0), lines
    assert p.uploads == {"outputs/metrics.txt": b"epochs: 3 rows=3", "outputs/plots/loss.csv": b"0.9,0.5",
                         "checkpoints/epoch1.pt": b"ckpt"}
    assert any("copied 3 workspace file(s)" in s and "1 Google Docs" in s for s in lines)
    assert not (tmp_path / "work" / "job-7").exists()          # folder removed afterwards


def test_job_that_snoops_is_stopped_and_reported(tmp_path):
    secret = tmp_path / "host-secret.txt"
    secret.write_text("private")
    snoop = f"for _ in range(5):\n    try:\n        open({str(secret)!r}).read()\n    except PermissionError:\n        pass\n"
    p = FakePlatform({"train.py": snoop.encode()}, config_path=None)
    status, _ = run(p, tmp_path)
    assert status == "stopped" and len(p.violations) == 3
    assert all(v["attempted_path"].endswith("host-secret.txt") for v in p.violations)
    assert not (tmp_path / "work" / "job-7").exists()


@pytest.mark.parametrize("exit_code", [3, 86])
def test_failing_script_is_reported_as_failed(tmp_path, exit_code):
    p = FakePlatform({"train.py": f"raise SystemExit({exit_code})".encode()}, config_path=None)
    status, _ = run(p, tmp_path)
    assert status == "failed" and p.finished == ("failed", exit_code)


def test_missing_script_fails_without_running(tmp_path):
    p = FakePlatform({"other.py": b"print(1)"}, config_path=None)
    status, lines = run(p, tmp_path)
    assert status == "failed" and p.finished == ("failed", None)
    assert any("train.py is not in the workspace" in s for s in lines)


def test_marked_script_used_when_no_entry_command(tmp_path):
    p = FakePlatform({"src/main.py": b"open('outputs/x.txt','w').write('ok')"}, script_path="src/main.py",
                     config_path=None)
    status, _ = run(p, tmp_path, {**JOB, "entry_command": ""})
    assert status == "completed" and p.uploads == {"outputs/x.txt": b"ok"}


def test_unsafe_file_paths_are_not_copied(tmp_path):
    p = FakePlatform({"train.py": b"print('hi')", "../escape.py": b"x"}, config_path=None)
    status, lines = run(p, tmp_path)
    assert status == "failed"
    assert not (tmp_path / "work" / "escape.py").exists()
    assert any("escape.py" in s for s in lines)
    assert p.violations[0]["attempted_path"] == "../escape.py"


def test_platform_refusal_ends_job_as_failed(tmp_path):
    class Refusing(FakePlatform):
        def files(self, job_id):
            raise ApiError(409, "The researcher's Google Drive is not connected.")
    p = Refusing({})
    status, lines = run(p, tmp_path)
    assert status == "failed" and any("Google Drive is not connected" in s for s in lines)


def test_links_inside_outputs_are_not_uploaded(tmp_path):
    private = tmp_path / "private"
    private.mkdir()
    (private / "secret.txt").write_text("host data")
    p = FakePlatform({})
    with JobWorkspace(tmp_path / "work", 9) as ws:
        ws.write_file("outputs/real.txt", "result")
        if not make_link(ws.root / "outputs" / "sneaky", private):
            pytest.skip("cannot create links here")
        sent = upload_results(p, ws, 9, ["outputs", "checkpoints"], say=lambda s: None)
    assert sent == 1 and list(p.uploads) == ["outputs/real.txt"]


@pytest.mark.parametrize("action", ["stopped", "interrupted"])
def test_shutdown_reaps_real_process_and_saves_both_directories(tmp_path, action):
    class Controlled(FakePlatform):
        def control(self, job_id):
            running = any("started" in text for _, _, text in self.logs)
            return {"action": action if running else None, "remaining_seconds": 30}

        def finish(self, job_id, status, exit_code, message):
            assert set(self.uploads) == {"out/data", "ckpt/weights"}
            return super().finish(job_id, status, exit_code, message)

    script = b"""
import os, sys, time
from pathlib import Path
assert Path(sys.prefix).resolve() == (Path.cwd() / '.venv').resolve()
assert sys.argv[1:] == ['--run', 'first trial']
try:
    Path('../outside').read_text()
except PermissionError:
    pass
Path(os.environ['TG_OUTPUT_DIR'], 'data').write_text('partial')
Path(os.environ['TG_CHECKPOINT_DIR'], 'weights').write_bytes(b'123')
print('started', 1, 2)
print('diagnostic', 3, 4, file=sys.stderr)
time.sleep(8)
Path('out/data').write_text('finished')
"""
    p = Controlled({"train.py": script})
    status, lines = run(p, tmp_path, {**JOB, "output_dir": "out", "checkpoint_dir": "ckpt",
                                      "arguments": '--run "first trial"'})
    assert status == action, lines
    assert any(event["attempted_path"].endswith("outside") for event in p.violations)
    assert p.uploads["out/data"] == b"partial"
    assert any(stream == "stdout" and "started 1 2" in text for _, stream, text in p.logs)
    assert any(stream == "stderr" and "diagnostic 3 4" in text for _, stream, text in p.logs)
    assert not (tmp_path / "work" / "job-7").exists()


def test_partial_progress_reaches_studio_before_process_exit(tmp_path):
    class WatchProgress(FakePlatform):
        def control(self, job_id):
            ready = "preparing dataset" in "".join(text for _, stream, text in self.logs if stream == "stdout")
            return {"action": "stopped" if ready else None, "remaining_seconds": 30}

    p = WatchProgress({"train.py": b"import time; print('preparing dataset', end='', flush=True); time.sleep(5)"})
    assert run(p, tmp_path)[0] == "stopped"


def test_extension_updates_local_deadline(tmp_path):
    class Extended(FakePlatform):
        calls = 0

        def control(self, job_id):
            self.calls += 1
            return {"action": None, "remaining_seconds": 1.2 if self.calls == 1 else 60}

    p = Extended({"train.py": b"import time; time.sleep(1.5); print('done')"})
    assert run(p, tmp_path)[0] == "completed"
    assert p.calls > 1


def test_invalid_dependency_cannot_run_install_commands(tmp_path):
    p = FakePlatform({"train.py": b"print('unexpected')", "deps.txt": b"--target ../outside"})
    status, _ = run(p, tmp_path, {**JOB, "dependency_file": "deps.txt"})
    assert status == "failed" and "dependency" in p.message
    assert not any("unexpected" in text for _, _, text in p.logs)


def test_upload_failure_is_not_success(tmp_path):
    class Refused(FakePlatform):
        def upload(self, job_id, path, data):
            raise ApiError(403, "Access refused")

    p = Refused({"train.py": b"open('outputs/model', 'w').write('trained')"})
    assert run(p, tmp_path)[0] == "failed"
    assert "synchronization failed" in p.message


def test_replacement_receives_checkpoint_and_does_not_upload_it_again(tmp_path):
    class Replacement(FakePlatform):
        def files(self, job_id):
            return {**super().files(job_id), "resume_path": "checkpoints/resume.pt"}

    script = b"""
import os
from pathlib import Path
data = Path(os.environ["TG_RESUME_CHECKPOINT"]).read_bytes()
Path("outputs/result").write_bytes(data + b"-continued")
"""
    api = Replacement({"train.py": script, "checkpoints/resume.pt": b"epoch-3"})
    assert run(api, tmp_path)[0] == "completed"
    assert api.uploads == {"outputs/result": b"epoch-3-continued"}
    assert not list((tmp_path / "work").iterdir())


def test_final_snapshots_are_ordered_by_file_time_and_exclude_unchanged_inputs(tmp_path):
    from pathlib import Path
    api = FakePlatform({})
    with JobWorkspace(tmp_path / "work", 7) as ws:
        ws.write_file("ckpt/last", b"latest")
        older = ws.write_file("ckpt/nested/first", b"earlier")
        os.utime(older, (1, 1))
        original = ws.write_file("ckpt/input", b"starting point")
        skip = {Path(original): (original.stat().st_mtime_ns, original.stat().st_size)}
        upload_results(api, ws, 7, ["ckpt"], skip=skip)
        assert list(api.uploads.values()) == [b"earlier", b"latest"]


def test_outage_retains_only_the_unsent_checkpoint_until_ack(tmp_path):
    from recovery import recover_pending

    class Disconnected(FakePlatform):
        def upload(self, job_id, path, data):
            raise ApiError(404, "Assignment closed")

        def recover(self, job_id, path, data):
            if not self.online:
                raise OSError("offline")
            self.uploads[path] = data.read_bytes()

    api = Disconnected({"train.py": b"open('checkpoints/last.pt','wb').write(b'weights')",
                        "private.csv": b"private dataset"})
    run(api, tmp_path)
    base = tmp_path / "work"
    assert {p.name for p in base.iterdir()} == {"pending-7.json", "pending-7.bin"}
    api.online = False
    recover_pending(api, base, print)
    assert (base / "pending-7.bin").read_bytes() == b"weights"
    api.online = True
    recover_pending(api, base, print)
    assert api.uploads == {"checkpoints/recovered/last.pt": b"weights"}
    assert not list(base.iterdir())


def test_startup_rescues_latest_checkpoint_and_keeps_workers_separate(tmp_path):
    from recovery import RecoveryCopy, recover_pending, worker_directory
    from sandbox import cleanup_stale
    api = FakePlatform({})
    api.recover = api.upload
    with worker_directory(tmp_path, "test", "node1") as base:
        ws = JobWorkspace(base, 7)
        ws.create()
        RecoveryCopy(ws).start("ckpt", {"files": [{"path": "ckpt/input"}]})
        old = ws.write_file("ckpt/old", b"old")
        os.utime(old, (100, 100))
        ws.write_file("ckpt/last", b"latest")
        ws.write_file("ckpt/input", b"input")
        ws.write_file("train.py", b"private")
        with worker_directory(tmp_path, "test", "node2") as other:
            assert not cleanup_stale(other) and ws.root.exists()
        with pytest.raises(OSError):
            with worker_directory(tmp_path, "test", "node1"):
                pytest.fail("Opened a second writer")
    with worker_directory(tmp_path, "test", "node1") as restarted:
        recover_pending(api, restarted, print)
        cleanup_stale(restarted)
        assert not ws.root.exists() and not list(restarted.glob("pending-*"))
        assert api.uploads == {"ckpt/recovered/last": b"latest"}


def test_live_checkpoint_versions(tmp_path):
    import time
    from agent import sync_checkpoints

    uploads = {}

    class Drive:
        def upload(self, jid, remote, snapshot):
            uploads[remote] = snapshot.read_bytes()

    with JobWorkspace(tmp_path, 7) as ws:
        path = ws.write_file("checkpoints/state.pt", b"first")
        seen = {}
        for age, data in [(30, b"first"), (30, b"first"), (10, b"later")]:
            path.write_bytes(data)
            stamp = int(time.time()) - age
            os.utime(path, (stamp, stamp))
            sync_checkpoints(Drive(), ws, 7, "checkpoints", seen, print)
        assert list(uploads.values()) == [b"first", b"later"]
    assert not ws.root.exists()


# ── the reported problem: ordinary training code must not count as a violation ──
def test_crashing_script_is_failed_with_its_own_error_and_no_violations(tmp_path):
    p = FakePlatform({"train.py": b"def step():\n    raise ValueError('bad learning rate')\nstep()\n"}, config_path=None)
    status, _ = run(p, tmp_path)
    output = "".join(text for _, stream, text in p.logs if stream == "stderr")
    assert status == "failed" and p.finished == ("failed", 1) and p.violations == []
    assert "ValueError: bad learning rate" in output and "in step" in output and "guard_boot" not in output


def test_one_uncaught_blocked_access_is_one_violation_and_a_failure(tmp_path):
    secret = tmp_path / "secret.txt"
    secret.write_text("private")
    p = FakePlatform({"train.py": f"open({str(secret)!r})".encode()}, config_path=None)
    status, _ = run(p, tmp_path)
    assert status == "failed" and len(p.violations) == 1


def test_stopped_job_says_what_was_blocked(tmp_path):
    secret = tmp_path / "secret.txt"
    snoop = f"for _ in range(4):\n    try: open({str(secret)!r})\n    except PermissionError: pass\n"
    p = FakePlatform({"train.py": snoop.encode()}, config_path=None)
    assert run(p, tmp_path)[0] == "stopped"
    assert "secret.txt" in p.message and "outside the workspace" in p.message


@pytest.mark.parametrize("text,packages,indexes", [
    ("torch\nnumpy>=2  # maths\n", ["torch", "numpy>=2"], []),
    ("--index-url https://download.pytorch.org/whl/cu130\ntorch", ["torch"],
     ["--extra-index-url", "https://download.pytorch.org/whl/cu130"]),
    ("--extra-index-url=https://download.pytorch.org/whl/cu130/\n-i https://pypi.org/simple\ntorch", ["torch"],
     ["--extra-index-url", "https://download.pytorch.org/whl/cu130"]),
])
def test_requirements(tmp_path, text, packages, indexes):
    from execution import _requirements
    (tmp_path / "r.txt").write_text(text)
    assert _requirements(tmp_path / "r.txt") == (packages, indexes)


@pytest.mark.parametrize("line", [
    "--index-url https://evil.example/simple", "--index-url http://download.pytorch.org/whl/cu130",
    "--index-url https://download.pytorch.org.evil.example/whl/cu130", "--extra-index-url https://a@evil.example/whl",
    "--index-url https://download.pytorch.org/whl/../x --target ..", "--find-links https://download.pytorch.org/whl",
    "torch @ https://evil.example/torch.whl", "-r other.txt", "-e .",
])
def test_other_sources_are_refused(tmp_path, line):
    from execution import _requirements
    (tmp_path / "r.txt").write_text(line)
    with pytest.raises(JobError):
        _requirements(tmp_path / "r.txt")
