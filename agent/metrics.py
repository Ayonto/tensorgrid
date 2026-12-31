"""F5 · Hardware readings for the worker agent  (Member-2)

GPU values come from `nvidia-smi` (installed with every NVIDIA driver). CPU and
RAM come from psutil. When no supported GPU answers — or with --simulate — the
GPU values are generated and every report says `simulated: true`, so the
platform shows them as simulated, never as real readings.
"""
import random
import re
import shutil
import subprocess

try:
    import psutil
except ImportError:          # the agent still runs; CPU/RAM are then simulated too
    psutil = None

GPU_QUERY = "name,utilization.gpu,memory.used,memory.total,temperature.gpu,driver_version"


def _run(args: list[str]) -> str | None:
    exe = shutil.which(args[0])
    if not exe:
        return None
    try:
        out = subprocess.run([exe, *args[1:]], capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.SubprocessError):
        return None
    return out.stdout if out.returncode == 0 and out.stdout.strip() else None


def read_nvidia() -> dict | None:
    """First NVIDIA GPU's readings, or None when there is no usable NVIDIA GPU."""
    out = _run(["nvidia-smi", f"--query-gpu={GPU_QUERY}", "--format=csv,noheader,nounits"])
    if not out:
        return None
    fields = [x.strip() for x in out.strip().splitlines()[0].split(",")]
    if len(fields) != 6:
        return None
    name, util, used, total, temp, driver = fields
    try:
        return {"gpu_name": name, "gpu_util_pct": float(util), "vram_used_gb": round(float(used) / 1024, 2),
                "vram_total_gb": round(float(total) / 1024, 2), "gpu_temp_c": float(temp),
                "driver_version": driver}
    except ValueError:                      # "[N/A]" fields on some laptop GPUs
        return None


def read_cuda_version() -> str | None:
    out = _run(["nvidia-smi"])
    m = re.search(r"CUDA (?:UMD )?Version:\s*([\d.]+)", out or "")   # "CUDA Version: 12.4" on older drivers
    return m.group(1) if m else None


class SimulatedGpu:
    """A plausible GPU: utilisation drifts, temperature and VRAM follow it."""

    def __init__(self, vram_total_gb: float = 24, seed: int | None = None):
        self.rng = random.Random(seed)
        self.vram_total_gb = float(vram_total_gb)
        self.util, self.temp = 12.0, 42.0

    def read(self) -> dict:
        self.util = min(99.0, max(2.0, self.util + self.rng.uniform(-12, 12)))
        target = 36 + self.util * 0.42
        self.temp += (target - self.temp) * 0.35 + self.rng.uniform(-1.5, 1.5)
        vram = self.vram_total_gb * (0.06 + 0.8 * self.util / 100)
        return {"gpu_name": "Simulated GPU", "gpu_util_pct": round(self.util, 1),
                "vram_used_gb": round(vram, 2), "vram_total_gb": round(self.vram_total_gb, 2),
                "gpu_temp_c": round(self.temp, 1), "driver_version": None}


class Sampler:
    """Builds one heartbeat report (the body of POST /agent/heartbeat)."""

    def __init__(self, simulate: bool = False, seed: int | None = None, work_path: str | None = None):
        self.work_path = work_path           # chosen by the host on the website
        self.training = False
        self.last_disk = None
        self.simulate = simulate
        self.fake = SimulatedGpu(seed=seed)
        self.rng = random.Random(seed)
        self.cuda = None if simulate else read_cuda_version()
        if psutil:
            psutil.cpu_percent(None)        # first call primes the counter

    def set_simulated_vram(self, gb: float | None) -> None:
        """Simulate the VRAM the host listed for the node (sent back by the platform)."""
        if gb:
            self.fake.vram_total_gb = float(gb)

    def _disk(self) -> dict:
        """A running job fills the drive it was promised, so report the space from before it started."""
        from hardware import disk
        held = self.last_disk
        if not (self.training and held and held["work_path"] == self.work_path and held["free_disk_gb"]):
            held = self.last_disk = disk(self.work_path)
        return held

    def _host(self) -> tuple[float, float, float, bool]:
        if psutil is None:
            return round(self.rng.uniform(8, 35), 1), 9.5, 32.0, True
        mem = psutil.virtual_memory()
        return psutil.cpu_percent(None), round(mem.used / 2**30, 2), round(mem.total / 2**30, 2), False

    def read(self) -> dict:
        gpu = None if self.simulate else read_nvidia()
        gpu_simulated = gpu is None
        if gpu_simulated:
            gpu = self.fake.read()
        cpu, ram_used, ram_total, host_simulated = self._host()
        hardware = {}
        if not (gpu_simulated or host_simulated):
            from hardware import inventory
            hardware = {**inventory(), **self._disk()}
        return {
            **hardware,
            "gpu_util_pct": gpu["gpu_util_pct"], "vram_used_gb": gpu["vram_used_gb"],
            "vram_total_gb": max(gpu["vram_total_gb"], 0.01), "gpu_temp_c": gpu["gpu_temp_c"],
            "cpu_util_pct": cpu, "ram_used_gb": ram_used, "ram_total_gb": ram_total,
            "simulated": gpu_simulated or host_simulated, "gpu_name": gpu["gpu_name"],
            "cuda_version": None if gpu_simulated else self.cuda, "driver_version": gpu["driver_version"],
        }
