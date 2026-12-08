"""Tests for the F5 worker agent.   Run:  cd agent && python -m pytest -q

The platform is replaced by an in-memory fake; jobs really run in the F3 sandbox.
"""
import os
import sys
import textwrap

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import metrics  # noqa: E402
from agent import ApiError, JobError, parse_entry, run_job, upload_results  # noqa: E402
from sandbox import JobWorkspace  # noqa: E402
from test_sandbox import make_link  # noqa: E402


# ── hardware readings ──
def test_no_gpu_means_simulated_and_labelled(monkeypatch):
    monkeypatch.setattr(metrics, "read_nvidia", lambda: None)
    report = metrics.Sampler(seed=1).read()
    assert report["simulated"] is True and report["gpu_name"] == "Simulated GPU"
    assert report["cuda_version"] is None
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

    def files(self, job_id):
        return {"script_path": self.script_path, "config_path": self.config_path, "skipped": ["Notes"],
                "files": [{"id": i, "path": p, "size": len(d), "signature": f"sig-{i}"}
                          for i, (p, d) in self.store.items()]}

    def file_bytes(self, job_id, file_id, signature):
        assert signature == f"sig-{file_id}"
        return self.store[file_id][1]

    def upload(self, job_id, path, data):
        self.uploads[path] = data
        return {"id": len(self.uploads)}

    def violation(self, job_id, v):
        self.violations.append(v)
        return {}

    def finish(self, job_id, status, exit_code):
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


def test_failing_script_is_reported_as_failed(tmp_path):
    p = FakePlatform({"train.py": b"raise SystemExit(3)"}, config_path=None)
    status, _ = run(p, tmp_path)
    assert status == "failed" and p.finished == ("failed", 3)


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
    assert status == "completed"
    assert not (tmp_path / "work" / "escape.py").exists()
    assert any("not copied" in s and "escape.py" in s for s in lines)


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
