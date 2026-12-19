"""Inventory for the node's worker. Never send a hostname, path or serial number."""
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys
import tempfile

import psutil


def _command(args):
    try:
        result = subprocess.run(args, capture_output=True, text=True, timeout=2, errors="replace")
        return result.stdout.strip() if result.returncode == 0 else ""
    except (OSError, subprocess.SubprocessError):
        return ""


def cpu_model():
    system = platform.system()
    try:
        if system == "Windows":
            import winreg
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                                r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as key:
                return winreg.QueryValueEx(key, "ProcessorNameString")[0].strip()
        if system == "Darwin":
            return _command(["sysctl", "-n", "machdep.cpu.brand_string"]) or None
        with open("/proc/cpuinfo", encoding="utf-8", errors="replace") as stream:
            for line in stream:
                name, _, value = line.partition(":")
                if name.strip() in {"model name", "Hardware"} and value.strip():
                    return value.strip()
    except OSError:
        pass
    return None  # An architecture string is not a CPU model.


def volume_gb(work_dir):
    # The agent may be started before its work directory exists.
    path = Path(work_dir or tempfile.gettempdir()).expanduser().resolve()
    while not path.exists() and path != path.parent:
        path = path.parent
    return round(psutil.disk_usage(str(path)).total / 1_000_000_000, 2) or None


def available_python():
    """Probe the same named Python executables and Windows launcher used by execution.py."""
    current = f"{sys.version_info.major}.{sys.version_info.minor}"
    versions = {current}
    launcher = shutil.which("py") if os.name == "nt" else None
    registered = set(re.findall(r"(?<!\d)3\.\d{1,2}(?!\d)", _command([launcher, "-0p"]))) if launcher else set()
    # Use local versioned commands only, never paths supplied by a listing.
    candidates = set(registered)
    pattern = re.compile(r"python(3\.\d{1,2})" + (r"\.exe" if os.name == "nt" else ""), re.I)
    for folder in set(os.get_exec_path()):
        try:
            with os.scandir(folder) as entries:
                for item in entries:
                    if match := pattern.fullmatch(item.name):
                        candidates.add(match[1])
        except OSError:
            continue
    for version in sorted(candidates - {current}):
        binary = shutil.which("python" + version)
        if binary:
            command = [binary]
        elif version in registered:
            command = [launcher, "-" + version]
        else:
            continue
        result = _command([*command, "-I", "-S", "-c",
                           "import sys;print('%d.%d'%sys.version_info[:2])"])
        if result == version:
            versions.add(version)
    return sorted(versions, key=lambda v: int(v.split(".")[1]))


def inventory(work_dir):
    data = {}
    for name, probe in (("cpu_model", cpu_model), ("cpu_cores", lambda: psutil.cpu_count(logical=False)),
                        ("storage_gb", lambda: volume_gb(work_dir)), ("python_versions", available_python)):
        try:
            data[name] = probe()
        except (OSError, ValueError, RuntimeError, psutil.Error):
            data[name] = None
    return data
