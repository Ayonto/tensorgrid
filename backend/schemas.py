"""Pydantic request/response models for Member-1 (F1 nodes, F4 estimation, F8 jobs)."""
import re
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


# ───────────────────────── F1 · Nodes ─────────────────────────
def _python_versions(v: list[str] | None) -> list[str] | None:
    if v is None:
        return None
    clean = {x.strip() for x in v}
    if not clean or any(not re.fullmatch(r"3\.\d{1,2}", x) for x in clean):
        raise ValueError("Python versions must look like 3.10, 3.11 … (at least one).")
    return sorted(clean, key=lambda x: int(x.split(".")[1]))


class NodeCreate(BaseModel):
    gpu_model: str = Field(min_length=2, max_length=100)
    vram_gb: int = Field(gt=0, le=256)
    cpu_model: str = Field(min_length=2, max_length=100)
    cpu_cores: int = Field(gt=0, le=512)
    system_ram_gb: int = Field(gt=0, le=4096)
    storage: str | None = Field(default=None, max_length=100)
    python_versions: list[str] = Field(min_length=1, max_length=10)
    hourly_rate: float = Field(gt=0, le=100000, description="BDT per hour")
    temperature_limit_c: int | None = Field(default=None, ge=50, le=100)
    accept_new_rentals: bool = True

    _py = field_validator("python_versions")(_python_versions)


class NodeUpdate(BaseModel):
    gpu_model: str | None = Field(default=None, min_length=2, max_length=100)
    vram_gb: int | None = Field(default=None, gt=0, le=256)
    cpu_model: str | None = Field(default=None, min_length=2, max_length=100)
    cpu_cores: int | None = Field(default=None, gt=0, le=512)
    system_ram_gb: int | None = Field(default=None, gt=0, le=4096)
    storage: str | None = Field(default=None, max_length=100)
    python_versions: list[str] | None = Field(default=None, min_length=1, max_length=10)
    hourly_rate: float | None = Field(default=None, gt=0, le=100000)
    temperature_limit_c: int | None = Field(default=None, ge=50, le=100)
    accept_new_rentals: bool | None = None

    _py = field_validator("python_versions")(_python_versions)


class NodePublic(BaseModel):
    id: int
    host_id: int
    host_name: str | None = None
    gpu_model: str
    vram_gb: int
    cpu_model: str
    cpu_cores: int
    system_ram_gb: int
    storage: str | None = None
    python_versions: list[str]
    hourly_rate: float
    temperature_limit_c: int | None = None
    accept_new_rentals: bool
    status: str
    cuda_version: str | None = None
    driver_version: str | None = None
    sessions_count: int
    interrupted_count: int
    host_reliability: float | None = None   # % of the host's sessions not interrupted
    host_sessions: int = 0
    created_at: datetime | None = None


class NodeOwner(NodePublic):
    """Node view for its host — adds the private worker-agent key."""
    agent_api_key: str | None = None


# ───────────────────────── F8 · Jobs ─────────────────────────
class JobCreate(BaseModel):
    rental_id: int
    name: str
    workspace_drive_folder: str | None = None
    entry_command: str
    arguments: str | None = None
    python_version: str | None = None
    dependency_file: str | None = None
    output_dir: str = "outputs"
    checkpoint_dir: str = "checkpoints"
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
