"""Hardware comparisons. Every writer first locks the node, including the booking paths."""
import math
import re
from datetime import datetime

from models import NodeVerification

SPEC_FIELDS = ("gpu_model", "vram_gb", "cpu_model", "cpu_cores", "system_ram_gb", "storage", "python_versions")
INVENTORY_FIELDS = {"cpu_model", "cpu_cores", "storage_gb", "python_versions"}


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


def _capacity(text):
    """Compare total capacity only. Existing listings can include a drive type."""
    match = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*([gmt]i?b)(?:\s+(?:nvme|ssd|hdd|sata|m\.2))*\s*",
                         text, flags=re.I)
    if not match:
        return None
    units = {"mb": .001, "gb": 1, "tb": 1000, "mib": 2**20 / 1e9, "gib": 2**30 / 1e9, "tib": 2**40 / 1e9}
    return float(match[1]) * units[match[2].lower()]


def _matches(field, advertised, actual):
    if field in ("gpu_model", "cpu_model"):
        return _model(advertised, field == "gpu_model") == _model(actual, field == "gpu_model")
    if field in ("vram_gb", "system_ram_gb"):
        # Registration uses whole GiB. Drivers/OS can reserve some memory.
        return math.isclose(advertised, actual, abs_tol=.5, rel_tol=.02)
    if field == "storage":
        if not advertised:
            return True  # Optional at registration. The worker still has to measure it.
        capacity = _capacity(advertised)
        return bool(capacity and math.isclose(capacity, actual, rel_tol=.01, abs_tol=.01))
    if field == "python_versions":
        return bool(advertised) and set(advertised).issubset(actual)
    return advertised == actual


def _record(db, node, status, reason, detected=None, mismatches=None):
    specs = registered(node)
    previous = node.verification
    if previous:
        if (previous.status == status and previous.reason == reason and
                previous.registered == specs and previous.detected == detected):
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
                  system_ram_gb=report.ram_total_gb, storage=report.storage_gb,
                  python_versions=report.python_versions)
    if (not all(actual.values()) or not _model(actual["gpu_model"], True) or
            not _model(actual["cpu_model"])):
        return _record(db, node, "pending", "incomplete", actual)
    mismatches = [field for field, value in registered(node).items()
                  if not _matches(field, value, actual[field])]
    return _record(db, node, "mismatch" if mismatches else "verified", "report", actual, mismatches)


def check_out(check):
    return {key: getattr(check, key) for key in (
        "id", "checked_at", "status", "reason", "registered", "detected", "mismatched_fields"
    )}
