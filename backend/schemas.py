"""Request and response models for the TensorGrid API."""
from typing import Literal
import re
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator


# ───────────────────────── F1 · Nodes ─────────────────────────
def _python_versions(v: list[str] | None) -> list[str] | None:
    if v is None:
        return None
    clean = {x.strip() for x in v}
    if not clean or any(not re.fullmatch(r"3\.\d{1,2}", x) for x in clean):
        raise ValueError("Python versions must look like 3.10, 3.11 … (at least one).")
    return sorted(clean, key=lambda x: int(x.split(".")[1]))


def _work_path(v: str | None) -> str | None:
    """A full folder path on the host's machine, which may run Windows or Linux."""
    if v is None:
        return None
    v = v.strip().strip('"').strip()               # Explorer's "Copy as path" adds quotes
    windows = re.match(r"[A-Za-z]:(?=[\\/]|$)", v)
    if not windows and not v.startswith("/"):
        raise ValueError("Enter a full folder path, such as D:\\TensorGrid or /srv/tensorgrid.")
    parts = [p for p in re.split(r"[\\/]" if windows else "/", v[2:] if windows else v) if p]
    if ".." in parts or "." in parts:
        raise ValueError("The training folder cannot contain '.' or '..'.")
    if any(ord(c) < 32 for c in v):
        raise ValueError("The training folder contains characters that are not allowed.")
    if windows:
        if any(re.search(r'[<>:"|?*]', p) or p != p.strip() or p.endswith(".") for p in parts):
            raise ValueError("The training folder contains characters that Windows does not allow.")
        v = v[0].upper() + ":\\" + "\\".join(parts)
        if len(v) > 60:
            raise ValueError("Use a training folder of at most 60 characters. Longer paths break "
                             "package installation on Windows.")
        return v
    return "/" + "/".join(parts)


class NodeCreate(BaseModel):
    gpu_model: str = Field(min_length=2, max_length=100)
    vram_gb: int = Field(gt=0, le=256)
    cpu_model: str = Field(min_length=2, max_length=100)
    cpu_cores: int = Field(gt=0, le=512)
    system_ram_gb: int = Field(gt=0, le=4096)
    work_path: str = Field(min_length=1, max_length=255, description="Folder on the host where jobs run")
    free_disk_gb: int = Field(gt=0, le=1_000_000, description="Free space offered on that folder's drive")
    python_versions: list[str] = Field(min_length=1, max_length=10)
    hourly_rate: Decimal = Field(gt=0, le=100000, decimal_places=2, description="BDT per hour")
    temperature_limit_c: int | None = Field(default=None, ge=50, le=100)
    accept_new_rentals: bool = True
    auto_accept: bool = True

    _py = field_validator("python_versions")(_python_versions)
    _path = field_validator("work_path")(_work_path)


class NodeUpdate(BaseModel):
    gpu_model: str | None = Field(default=None, min_length=2, max_length=100)
    vram_gb: int | None = Field(default=None, gt=0, le=256)
    cpu_model: str | None = Field(default=None, min_length=2, max_length=100)
    cpu_cores: int | None = Field(default=None, gt=0, le=512)
    system_ram_gb: int | None = Field(default=None, gt=0, le=4096)
    work_path: str | None = Field(default=None, min_length=1, max_length=255)
    free_disk_gb: int | None = Field(default=None, gt=0, le=1_000_000)
    python_versions: list[str] | None = Field(default=None, min_length=1, max_length=10)
    hourly_rate: Decimal | None = Field(default=None, gt=0, le=100000, decimal_places=2)
    temperature_limit_c: int | None = Field(default=None, ge=50, le=100)
    accept_new_rentals: bool | None = None
    auto_accept: bool | None = None

    _py = field_validator("python_versions")(_python_versions)
    _path = field_validator("work_path")(_work_path)


class NodePublic(BaseModel):
    id: int
    host_id: int
    host_name: str | None = None
    gpu_model: str
    vram_gb: int
    cpu_model: str
    cpu_cores: int
    system_ram_gb: int
    free_disk_gb: int | None = None
    python_versions: list[str]
    hourly_rate: float
    temperature_limit_c: int | None = None
    accept_new_rentals: bool
    auto_accept: bool
    rental_available: bool
    verification_status: Literal["pending", "verified", "mismatch"]
    status: str
    cuda_version: str | None = None
    driver_version: str | None = None
    sessions_count: int
    interrupted_count: int
    host_reliability: float | None = None   # % of the host's sessions not interrupted
    host_sessions: int = 0
    created_at: datetime | None = None


class NodeOwner(NodePublic):
    """Node view for its host — adds the private worker-agent key and training folder."""
    agent_api_key: str | None = None
    work_path: str | None = None


# ───────────────────────── F8 · Jobs ─────────────────────────
class QueueSettings(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    paused: bool | None = None
    pause_on_failure: bool | None = None
    min_remaining_minutes: int | None = Field(default=None, ge=0, le=1440)

    @model_validator(mode="after")
    def nonempty_changes(self):
        if not self.model_fields_set or any(getattr(self, name) is None for name in self.model_fields_set):
            raise ValueError("Provide a queue setting and its new value.")
        return self


class QueueOrder(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    expected_order: list[int]
    job_ids: list[int]


class JobCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, from_attributes=True)

    rental_id: int = Field(gt=0)
    name: str = Field(min_length=1, max_length=120)
    workspace_drive_folder: str = Field(min_length=1, max_length=128)
    entry_command: str = Field(min_length=1, max_length=300)
    arguments: str | None = Field(default=None, max_length=500)
    python_version: str = Field(pattern=r"^3\.\d{1,2}$")
    dependency_file: str | None = Field(default=None, min_length=1, max_length=100)
    output_dir: str = Field(default="outputs", min_length=1, max_length=120)
    checkpoint_dir: str = Field(default="checkpoints", min_length=1, max_length=120)
    as_draft: bool = False


class JobOut(BaseModel):
    id: int
    rental_id: int | None = None
    user_id: int
    name: str
    node_gpu_model: str | None = None
    workspace_drive_folder: str | None = None
    entry_command: str
    arguments: str | None = None
    python_version: str | None = None
    dependency_file: str | None = None
    output_dir: str | None = None
    checkpoint_dir: str | None = None
    status: str
    billed_cost: float
    duration_seconds: int
    created_at: datetime | None = None
    started_at: datetime | None = None
    finished_at: datetime | None = None
    stop_requested: bool = False
    exit_code: int | None = None
    message: str | None = None
    workspace_id: int | None = None


class LogChunk(BaseModel):
    sequence: int = Field(ge=1, le=2147483647)
    stream: Literal["stdout", "stderr", "worker"]
    content: str = Field(min_length=1, max_length=15000)

# ───────────────────────── F7 · Wallet ─────────────────────────
class WalletOut(BaseModel):
    user_id: int
    balance: float
    reserved: float
    currency: str
    spent_this_month: float = 0
    host_earnings: float = 0
    available_earnings: float = 0
    sandbox_configured: bool


class AddFunds(BaseModel):
    amount: Decimal = Field(ge=10, le=500000, decimal_places=2, description="Sandbox BDT")


class BillingAction(BaseModel):
    request_id: str | None = Field(default=None, pattern=r"^[a-zA-Z0-9_-]{1,64}$")


class Withdraw(BillingAction):
    amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2)


class TransactionOut(BaseModel):
    id: int
    type: str
    amount: float
    balance_after: float
    status: str
    reference: str | None = None
    rental_id: int | None = None
    gateway_ref: str | None = None
    created_at: datetime | None = None


# ───────────────────────── F11 · Rentals ─────────────────────────
class RentalCreate(BillingAction):
    node_id: int
    hours: int = Field(ge=1, le=35_000_000, strict=True, description="Whole hours only")
    start_mode: Literal["now", "scheduled"] = "now"
    expected_rate: Decimal | None = Field(default=None, gt=0, decimal_places=2)
    expected_auto_accept: bool | None = None


class ExtendRental(BillingAction):
    hours: int = Field(ge=1, le=35_000_000, strict=True)
    expected_hours: int | None = Field(default=None, ge=1)


class CompleteRental(BaseModel):
    # Usage is measured by the server. Reject old clients that try to set it.
    model_config = ConfigDict(extra="forbid")


class RefundCharge(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    reason: str = Field(min_length=1, max_length=120)


class PricingUpdate(BaseModel):
    hourly_rate: Decimal | None = Field(default=None, gt=0, le=100000, decimal_places=2)
    accept_new_rentals: bool | None = None
    auto_accept: bool | None = None


class RentalNoticeOut(BaseModel):
    id: int
    rental_id: int
    node_id: int
    gpu_model: str
    for_host: bool
    event: str
    unstarted_count: int = 0
    hours: int
    locked_rate: float
    amount: float
    created_at: datetime
    read: bool


class RentalOut(BaseModel):
    id: int
    node_id: int
    node_gpu_model: str | None = None
    host_name: str | None = None
    renter_id: int
    renter_name: str | None = None
    estimated_cost: float | None = None
    hours: int
    locked_rate: float
    max_cost: float
    status: str
    start_mode: str
    started_at: datetime | None = None
    ends_at: datetime | None = None
    used_minutes: int
    actual_cost: float
    created_at: datetime | None = None

# ───────────────────────── F2 · Accounts ─────────────────────────
class AccountCreate(BaseModel):
    """Stands in for the Google OAuth callback that provisions a user."""
    email: EmailStr
    full_name: str
    avatar_url: str | None = None
    google_sub: str | None = None


PAYOUT_METHODS = ("bKash", "Nagad", "Bank transfer")


def _clean_phone(v: str | None) -> str | None:
    """Accept Bangladeshi mobile numbers like 01712345678 / +880 1712-345678."""
    if v is None or not v.strip():
        return None
    digits = re.sub(r"[\s\-()]", "", v)
    if not re.fullmatch(r"(\+?880|0)1[3-9]\d{8}", digits):
        raise ValueError("Enter a valid Bangladeshi mobile number, e.g. 01712345678.")
    return v.strip()


class ProfileUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=150)
    phone: str | None = Field(default=None, max_length=30)
    home_address: str | None = Field(default=None, max_length=300)
    avatar_url: str | None = Field(default=None, max_length=500)

    _phone = field_validator("phone")(_clean_phone)


class BecomeHost(BaseModel):
    legal_name: str = Field(min_length=2, max_length=150)
    national_id: str
    phone: str = Field(max_length=30)
    home_address: str = Field(min_length=5, max_length=300)
    date_of_birth: str | None = Field(default=None, max_length=20)
    nid_photo_url: str | None = Field(default=None, max_length=500)
    payout_method: str                 # bKash | Nagad | Bank transfer
    payout_account: str = Field(min_length=5, max_length=60)

    _phone = field_validator("phone")(_clean_phone)

    @field_validator("national_id")
    @classmethod
    def _nid(cls, v: str) -> str:
        v = v.replace(" ", "")
        if not re.fullmatch(r"\d{10}|\d{13}|\d{17}", v):
            raise ValueError("National ID must be 10, 13 or 17 digits.")
        return v

    @field_validator("payout_method")
    @classmethod
    def _payout(cls, v: str) -> str:
        if v not in PAYOUT_METHODS:
            raise ValueError(f"Payout method must be one of: {', '.join(PAYOUT_METHODS)}.")
        return v


class UserOut(BaseModel):
    id: int
    email: str
    full_name: str
    avatar_url: str | None = None
    phone: str | None = None
    home_address: str | None = None
    date_of_birth: str | None = None
    is_researcher: bool
    is_host: bool
    is_admin: bool
    status: str
    google_linked: bool = False
    wallet_balance: float | None = None
    created_at: datetime | None = None


class SessionOut(BaseModel):
    id: int
    method: str
    user_agent: str | None = None
    ip_address: str | None = None
    created_at: datetime | None = None
    last_seen_at: datetime | None = None
    is_current: bool


class CapabilitiesOut(BaseModel):
    user_id: int
    is_researcher: bool
    is_host: bool
    is_admin: bool
    status: str
    active_capabilities: list[str]


class HostRequestOut(BaseModel):
    id: int
    user_id: int
    legal_name: str
    national_id_masked: str
    phone: str | None = None
    home_address: str | None = None
    payout_method: str
    payout_account: str
    status: str
    reject_reason: str | None = None
    submitted_at: datetime | None = None
    reviewed_at: datetime | None = None
    reviewed_by: int | None = None


# ───────────────────────── F12 · Admin ─────────────────────────
class CapabilitiesUpdate(BaseModel):
    """Only an administrator may change these (F2)."""
    is_host: bool | None = None
    is_admin: bool | None = None


class RejectRequest(BaseModel):
    reason: str = Field(min_length=1)


class ComplaintCreate(BaseModel):
    subject: str = Field(min_length=1, max_length=200, pattern=r"\S")
    body: str | None = Field(default=None, max_length=10000)
    type: Literal["billing", "host", "specs", "drive", "other"] = "other"
    about_user_id: int | None = Field(default=None, gt=0)
    about_node_id: int | None = Field(default=None, gt=0)


class ComplaintOut(BaseModel):
    id: int
    from_user_id: int
    about_user_id: int | None = None
    about_node_id: int | None = None
    subject: str
    body: str | None = None
    type: str
    status: str
    created_at: datetime | None = None
    resolved_at: datetime | None = None

class HeartbeatIn(BaseModel):
    """One status report from a node's worker agent."""
    gpu_util_pct: float = Field(ge=0, le=100)
    vram_used_gb: float = Field(ge=0, le=1024)
    vram_total_gb: float = Field(gt=0, le=1024)
    gpu_temp_c: float = Field(ge=-20, le=150)
    cpu_util_pct: float = Field(ge=0, le=100)
    ram_used_gb: float = Field(ge=0, le=8192)
    ram_total_gb: float = Field(gt=0, le=8192)
    simulated: bool = Field(description="true when no supported GPU was found and GPU values are simulated")
    gpu_name: str | None = Field(default=None, max_length=100)
    # Older agents may continue sending telemetry, but cannot verify a listing.
    cpu_model: str | None = Field(default=None, max_length=200)
    cpu_cores: int | None = Field(default=None, ge=1, le=4096, strict=True)
    work_path: str | None = Field(default=None, max_length=255)
    work_path_error: str | None = Field(default=None, max_length=200)
    free_disk_gb: float | None = Field(default=None, ge=0, le=1_000_000_000, allow_inf_nan=False)
    python_versions: list[str] | None = Field(default=None, max_length=64)

    cuda_version: str | None = Field(default=None, max_length=20)
    driver_version: str | None = Field(default=None, max_length=40)

    _inventory_versions = field_validator("python_versions")(_python_versions)

    @model_validator(mode="after")
    def flag_simulation(self):
        # Keep telemetry, billing and verification consistent if the label and flag disagree.
        if (self.gpu_name or "").strip().casefold().startswith("simulated"):
            self.simulated = True
        return self


class JobFinishIn(BaseModel):
    status: Literal["completed", "failed", "stopped", "interrupted"]
    exit_code: int | None = None
    message: str | None = Field(default=None, max_length=500)


# ───────────────────────── F4 · Resource estimation ─────────────────────────
class EstimateRequest(BaseModel):
    """What the researcher tells us about the run they are planning."""
    model_config = ConfigDict(protected_namespaces=())

    model_name: str = Field(min_length=2, max_length=120, description="e.g. ResNet-50, Llama 3 8B")
    architecture: Literal["transformer", "cnn", "diffusion", "rnn", "other"] = "transformer"
    task: Literal["training", "fine_tuning", "lora", "inference"] = "fine_tuning"
    parameters_millions: float = Field(gt=0, le=2_000_000, description="Model size in millions of parameters")
    precision: Literal["fp32", "fp16", "bf16", "int8", "int4"] = "fp16"
    batch_size: int = Field(ge=1, le=4096)
    sequence_length: int | None = Field(default=None, ge=1, le=1_000_000, description="Tokens per sample")
    image_size: int | None = Field(default=None, ge=8, le=8192, description="Pixels per side")
    optimizer: Literal["adamw", "adam", "sgd", "adafactor", "none"] = "adamw"
    gradient_checkpointing: bool = False
    notes: str | None = Field(default=None, max_length=300)

    @field_validator("model_name", "notes")
    @classmethod
    def _strip(cls, v: str | None) -> str | None:
        v = v.strip() if v else v
        return v or None

    @model_validator(mode="after")
    def _check(self):
        if not self.model_name:
            raise ValueError("Enter the model name.")
        if self.architecture in ("transformer", "rnn") and self.sequence_length is None:
            raise ValueError("Enter the sequence length (tokens per sample) for this architecture.")
        if self.architecture in ("cnn", "diffusion") and self.image_size is None:
            raise ValueError("Enter the image size (pixels per side) for this architecture.")
        if self.task == "inference":
            self.optimizer = "none"
        elif self.optimizer == "none":
            raise ValueError("Choose the optimizer used for training.")
        return self


class EstimateBreakdown(BaseModel):
    weights_gb: float
    gradients_gb: float
    optimizer_gb: float
    activations_gb: float


class EstimateOut(BaseModel):
    advisory: bool = True
    vram_gb: float
    system_ram_gb: float
    suggested_min_vram_gb: int
    breakdown: EstimateBreakdown
    confidence: Literal["low", "medium", "high"]
    assumptions: list[str]
    model: str


# ───────────────────────── F6 · Drive workspaces ─────────────────────────
class DriveConnect(BaseModel):
    code: str = Field(min_length=1, max_length=4096)
    redirect_uri: str = Field(min_length=1, max_length=300)


class WorkspaceCreate(BaseModel):
    folder_id: str = Field(min_length=1, max_length=128)
    name: str | None = Field(default=None, min_length=1, max_length=120)


class WorkspaceMarks(BaseModel):
    script_file_id: str | None = Field(default=None, min_length=1, max_length=128)
    config_file_id: str | None = Field(default=None, min_length=1, max_length=128)
