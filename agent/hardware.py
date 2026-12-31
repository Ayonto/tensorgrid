"""Inventory for the node's worker. Never send a hostname or serial number.

The only path reported is the training folder the host entered for this node.
"""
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


def prepare_work_path(work_path):
    """Create the folder the host chose, or raise ValueError with a reason the host can act on."""
    if not work_path:
        raise ValueError("No training folder is set for this node")
    folder = Path(work_path)
    if not folder.is_absolute():
        raise ValueError("This is not a full path on this computer")
    if not Path(folder.anchor).exists():
        raise ValueError(f"Drive {folder.anchor} was not found on this computer")
    try:
        folder.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryFile(dir=folder):
            pass
    except OSError as exc:
        raise ValueError(f"The training folder cannot be used: {exc.strerror or exc}") from exc
    return folder


def free_disk_gb(folder):
    """Free space on the drive that holds the training folder, in the units Windows and df -h show."""
    return round(psutil.disk_usage(str(folder)).free / 2**30, 1)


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


def disk(work_path):
    try:
        folder = prepare_work_path(work_path)
        return {"work_path": work_path, "work_path_error": None, "free_disk_gb": free_disk_gb(folder)}
    except (ValueError, OSError) as exc:
        return {"work_path": work_path, "work_path_error": str(exc)[:200], "free_disk_gb": None}


def inventory():
    data = {}
    for name, probe in (("cpu_model", cpu_model), ("cpu_cores", lambda: psutil.cpu_count(logical=False)),
                        ("python_versions", available_python)):
        try:
            data[name] = probe()
        except (OSError, ValueError, RuntimeError, psutil.Error):
            data[name] = None
    return data
