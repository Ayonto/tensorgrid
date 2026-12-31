"""Hardware comparisons. Every writer first locks the node, including the booking paths."""
import math
import re
from datetime import datetime

from models import NodeVerification

SPEC_FIELDS = ("gpu_model", "vram_gb", "cpu_model", "cpu_cores", "system_ram_gb", "work_path",
               "free_disk_gb", "python_versions")
INVENTORY_FIELDS = {"cpu_model", "cpu_cores", "work_path", "work_path_error", "free_disk_gb", "python_versions"}


def registered(node):
    return {field: getattr(node, field) for field in SPEC_FIELDS}


def _model(raw, gpu=False):
    # Keep SKU suffixes (Ti, Super, laptop, etc.). Do not use substring matches.
    name = re.sub(r"\((?:tm|r)\)|[®™]", "", (raw or "").lower())
    if gpu:
        name = re.sub(r"^\s*(?:nvidia\s+)?(?:geforce\s+)?", "", name)
    else:
        name = re.sub(r"^\s*(?:amd|intel)\s+(?=ryzen|epyc|core|xeon)", "", name)
        name = re.sub(r"\s+(?:cpu\s+)?@\s*[\d.]+\s*ghz\s*$", "", name)
        name = re.sub(r"\s+\d+-core processor\s*$", "", name)
    name = re.sub(r"[\s_-]+", "", name)
    return "" if name in {"unknown", "n/a", "none", "unavailable"} else name


def _matches(field, advertised, actual):
    if field in ("gpu_model", "cpu_model"):
        return _model(advertised, field == "gpu_model") == _model(actual, field == "gpu_model")
    if field in ("vram_gb", "system_ram_gb"):
        # Registration uses whole GiB. Drivers/OS can reserve some memory.
        return math.isclose(advertised, actual, abs_tol=.5, rel_tol=.02)
    if field == "free_disk_gb":
        # The drive holding the training folder must have at least the promised space.
        return advertised is not None and actual is not None and actual >= advertised
    if field == "python_versions":
        return bool(advertised) and set(advertised).issubset(actual)
    return advertised == actual


def _stable(detected):
    """Free space moves all the time. Alone, it is not a new verification result."""
    return detected and {k: v for k, v in detected.items() if k != "free_disk_gb"}


def _record(db, node, status, reason, detected=None, mismatches=None):
    specs = registered(node)
    previous = node.verification
    if previous:
        if (previous.status == status and previous.reason == reason and
                previous.registered == specs and _stable(previous.detected) == _stable(detected)):
            if previous.detected != detected:
                previous.detected = detected   # keep the free space reading current
            return previous
        previous.current = None
        db.flush()  # release the unique current slot inside the node transaction
    check = NodeVerification(node_id=node.id, current=True, checked_at=datetime.utcnow(),
                             status=status, reason=reason, registered=specs, detected=detected,
                             mismatched_fields=mismatches or [])
    db.add(check)
    db.flush()
    node.verification = check
    return check


def request_check(db, node, reason="requested"):
    # A report from before an edit or request must not approve the new listing.
    return _record(db, node, "pending", reason)


def verify_report(db, node, report):
    if report.simulated:
        return _record(db, node, "pending", "simulated")
    actual = dict(gpu_model=(report.gpu_name or "").strip(), vram_gb=report.vram_total_gb,
                  cpu_model=(report.cpu_model or "").strip(), cpu_cores=report.cpu_cores,
                  system_ram_gb=report.ram_total_gb, python_versions=report.python_versions,
                  work_path=(f"Not usable: {report.work_path_error}" if report.work_path_error
                             else report.work_path),
                  free_disk_gb=report.free_disk_gb)
    # Without a usable folder there is no drive to measure. That is a mismatch, not a missing reading.
    measured = [v for k, v in actual.items() if k != "free_disk_gb"]
    if (not all(measured) or (report.free_disk_gb is None and not report.work_path_error) or not _model(actual["gpu_model"], True) or
            not _model(actual["cpu_model"])):
        return _record(db, node, "pending", "incomplete", actual)
    mismatches = [field for field, value in registered(node).items()
                  if not _matches(field, value, actual[field])]
    return _record(db, node, "mismatch" if mismatches else "verified", "report", actual, mismatches)


def check_out(check):
    return {key: getattr(check, key) for key in (
        "id", "checked_at", "status", "reason", "registered", "detected", "mismatched_fields"
    )}
