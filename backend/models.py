"""The shared TensorGrid database schema.

Every member's project carries this same file — it defines the one agreed
database (hosted on TiDB Cloud) that the whole team shares from day one. Money
is DECIMAL(12,2) in BDT; enum-like columns use short strings documented inline.
"""
from datetime import datetime

from sqlalchemy import (
    JSON,
    BigInteger,
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from database import Base


class User(Base):
    """A person. Everyone is a Researcher; Host/Admin are added capabilities."""
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    google_sub = Column(String(255), unique=True, nullable=True)
    email = Column(String(255), unique=True, nullable=False)
    full_name = Column(String(150), nullable=False)
    avatar_url = Column(String(500), nullable=True)
    phone = Column(String(30), nullable=True)
    home_address = Column(String(300), nullable=True)
    date_of_birth = Column(String(20), nullable=True)

    is_researcher = Column(Boolean, default=True, nullable=False)
    is_host = Column(Boolean, default=False, nullable=False)
    is_admin = Column(Boolean, default=False, nullable=False)

    status = Column(String(20), default="active", nullable=False)  # active|host_review|suspended|deactivated

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    wallet = relationship("Wallet", back_populates="user", uselist=False)
    nodes = relationship("Node", back_populates="host", foreign_keys="Node.host_id")


class HostVerificationRequest(Base):
    """Submitted by a researcher who wants Host mode; reviewed by an admin."""
    __tablename__ = "host_verification_requests"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    legal_name = Column(String(150), nullable=False)
    national_id = Column(String(30), nullable=False)
    phone = Column(String(30), nullable=True)
    home_address = Column(String(300), nullable=True)
    date_of_birth = Column(String(20), nullable=True)
    nid_photo_url = Column(String(500), nullable=True)
    payout_method = Column(String(30), nullable=False)     # bKash | Nagad | Bank transfer
    payout_account = Column(String(60), nullable=False)
    status = Column(String(20), default="pending", nullable=False)  # pending|approved|rejected
    reject_reason = Column(String(300), nullable=True)
    submitted_at = Column(DateTime, default=datetime.utcnow)
    reviewed_at = Column(DateTime, nullable=True)
    reviewed_by = Column(Integer, ForeignKey("users.id"), nullable=True)


class Wallet(Base):
    """One BDT wallet per user, shared across Researcher and Host modes."""
    __tablename__ = "wallets"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True, nullable=False)
    balance = Column(Numeric(12, 2), default=0, nullable=False)    # spendable
    reserved = Column(Numeric(12, 2), default=0, nullable=False)   # held in escrow
    currency = Column(String(10), default="BDT", nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    user = relationship("User", back_populates="wallet")
    transactions = relationship("Transaction", back_populates="wallet")


class Transaction(Base):
    """Immutable ledger entry. One row per money movement."""
    __tablename__ = "transactions"

    id = Column(Integer, primary_key=True)
    wallet_id = Column(Integer, ForeignKey("wallets.id"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    type = Column(String(20), nullable=False)              # topup|escrow|charge|refund|earning|reversal|payout
    amount = Column(Numeric(12, 2), nullable=False)        # signed
    balance_after = Column(Numeric(12, 2), nullable=False)
    status = Column(String(20), default="settled", nullable=False)  # held|settled|verified|corrected
    reference = Column(String(200), nullable=True)
    rental_id = Column(Integer, nullable=True)
    gateway_ref = Column(String(100), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    wallet = relationship("Wallet", back_populates="transactions")


class SandboxPayment(Base):
    """One TensorGrid order bound to one shurjoPay order before browser checkout."""
    __tablename__ = "shurjopay_payments"

    tran_id = Column(String(30), primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    amount = Column(Numeric(12, 2), nullable=False)
    status = Column(String(20), nullable=False, default="pending")
    sp_order_id = Column(String(64), unique=True, nullable=False)
    gateway_id = Column(String(64), unique=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)


class BillingRequest(Base):
    """Deduplicate retries of user-initiated holds and withdrawals in the same commit."""
    __tablename__ = "billing_requests"

    user_id = Column(Integer, ForeignKey("users.id"), primary_key=True)
    request_id = Column(String(64), primary_key=True)


class Node(Base):
    """A compute machine a host lists on the marketplace."""
    __tablename__ = "nodes"

    id = Column(Integer, primary_key=True)
    host_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    gpu_model = Column(String(100), nullable=False)
    vram_gb = Column(Integer, nullable=False)
    cpu_model = Column(String(100), nullable=False)
    cpu_cores = Column(Integer, nullable=False)
    system_ram_gb = Column(Integer, nullable=False)
    storage = Column(String(100), nullable=True)    # old free-text label, replaced by free_disk_gb
    python_versions = Column(JSON, nullable=False, default=list)
    hourly_rate = Column(Numeric(12, 2), nullable=False)
    temperature_limit_c = Column(Integer, nullable=True)
    accept_new_rentals = Column(Boolean, default=True, nullable=False)
    status = Column(String(20), default="offline", nullable=False)  # online|busy|throttled|offline|flagged|removed
    cuda_version = Column(String(20), nullable=True)
    driver_version = Column(String(40), nullable=True)
    agent_api_key = Column(String(80), nullable=True)
    sessions_count = Column(Integer, default=0)
    interrupted_count = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    host = relationship("User", back_populates="nodes", foreign_keys=[host_id])
    booking_policy = relationship("NodeBookingPolicy", uselist=False, lazy="selectin",
                                  cascade="all, delete-orphan")
    training_disk = relationship("NodeTrainingDisk", uselist=False, lazy="selectin",
                                 cascade="all, delete-orphan")
    verification = relationship(
        "NodeVerification", uselist=False, lazy="selectin", viewonly=True,
        primaryjoin="and_(Node.id == NodeVerification.node_id, NodeVerification.current == True)",
    )

    @property
    def verification_status(self):
        return self.verification.status if self.verification else "pending"

    @property
    def auto_accept(self):
        return self.booking_policy is None or self.booking_policy.auto_accept

    @auto_accept.setter
    def auto_accept(self, enabled):
        if self.booking_policy is None:
            if not enabled:
                self.booking_policy = NodeBookingPolicy(auto_accept=False)
        else:
            self.booking_policy.auto_accept = enabled


    def _set_disk(self, field, value):
        if self.training_disk is None:
            self.training_disk = NodeTrainingDisk()
        setattr(self.training_disk, field, value)

    @property
    def work_path(self):
        return self.training_disk.work_path if self.training_disk else None

    @work_path.setter
    def work_path(self, value):
        self._set_disk("work_path", value)

    @property
    def free_disk_gb(self):
        return self.training_disk.free_disk_gb if self.training_disk else None

    @free_disk_gb.setter
    def free_disk_gb(self, value):
        self._set_disk("free_disk_gb", value)


class NodeVerification(Base):
    """One snapshot per change or explicit check. Previous rows have a NULL current marker."""
    __tablename__ = "node_verifications"
    __table_args__ = (UniqueConstraint("node_id", "current"),)

    id = Column(Integer, primary_key=True)
    node_id = Column(Integer, ForeignKey("nodes.id"), nullable=False)
    current = Column(Boolean, nullable=True)
    checked_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    status = Column(String(12), nullable=False)
    reason = Column(String(32), nullable=False)
    registered = Column(JSON, nullable=False)
    detected = Column(JSON, nullable=True)
    mismatched_fields = Column(JSON, nullable=False)


class NodeBookingPolicy(Base):
    """A missing settings row preserves the existing automatic booking behavior."""
    __tablename__ = "node_booking_policies"

    node_id = Column(Integer, ForeignKey("nodes.id"), primary_key=True)
    auto_accept = Column(Boolean, nullable=False)


class NodeTrainingDisk(Base):
    """Where jobs run on the host's machine, and how much free space the host promises there.

    A separate table, so an existing database needs no migration. A node without a row
    cannot be verified until its host fills this in.
    """
    __tablename__ = "node_training_disks"

    node_id = Column(Integer, ForeignKey("nodes.id"), primary_key=True)
    work_path = Column(String(255), nullable=True)      # private to the host
    free_disk_gb = Column(Integer, nullable=True)


class Rental(Base):
    """A researcher's reservation of a node for N whole hours at a locked rate."""
    __tablename__ = "rentals"

    id = Column(Integer, primary_key=True)
    node_id = Column(Integer, ForeignKey("nodes.id"), nullable=False)
    renter_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    hours = Column(Integer, nullable=False)
    locked_rate = Column(Numeric(12, 2), nullable=False)
    max_cost = Column(Numeric(12, 2), nullable=False)
    status = Column(String(20), default="requested", nullable=False)  # requested|active|completed|cancelled|interrupted
    start_mode = Column(String(20), default="now", nullable=False)
    started_at = Column(DateTime, nullable=True)
    ends_at = Column(DateTime, nullable=True)
    used_minutes = Column(Integer, default=0)
    actual_cost = Column(Numeric(12, 2), default=0)
    escrow_txn_id = Column(Integer, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class RentalNotice(Base):
    """Each participant can read their copy of a booking update independently."""
    __tablename__ = "rental_notices"
    __table_args__ = (UniqueConstraint("rental_id", "recipient_id", "event"),)

    id = Column(Integer, primary_key=True)
    rental_id = Column(Integer, ForeignKey("rentals.id"), nullable=False)
    recipient_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    event = Column(String(20), nullable=False)  # requested | confirmed | declined | cancelled | queue_ended
    hours = Column(Integer, nullable=False)  # preserve original terms after extensions
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    read_at = Column(DateTime, nullable=True)


class Job(Base):
    """A training run (the 'run spec') executed inside an active rental."""
    __tablename__ = "jobs"

    id = Column(Integer, primary_key=True)
    rental_id = Column(Integer, ForeignKey("rentals.id"), nullable=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    name = Column(String(120), nullable=False)
    workspace_drive_folder = Column(String(300), nullable=True)   # Google Drive folder id of a workspace (F6)
    entry_command = Column(String(300), nullable=False)
    arguments = Column(String(500), nullable=True)
    python_version = Column(String(20), nullable=True)
    dependency_file = Column(String(100), nullable=True)
    output_dir = Column(String(120), default="outputs")
    checkpoint_dir = Column(String(120), default="checkpoints")
    status = Column(String(20), default="draft", nullable=False)  # draft|queued|running|completed|interrupted|failed|stopped
    billed_cost = Column(Numeric(12, 2), default=0)
    duration_seconds = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)
    started_at = Column(DateTime, nullable=True)
    finished_at = Column(DateTime, nullable=True)


class RentalQueue(Base):
    """One control panel per rental. Missing rows use automatic FIFO dispatch."""
    __tablename__ = "rental_queues"

    rental_id = Column(Integer, ForeignKey("rentals.id"), primary_key=True, autoincrement=False)
    paused = Column(Boolean, nullable=False, default=False)
    pause_on_failure = Column(Boolean, nullable=False, default=False)
    paused_by_job_id = Column(Integer, ForeignKey("jobs.id"))
    min_remaining_minutes = Column(Integer, nullable=False, default=0)
    unstarted_count = Column(Integer, nullable=False, default=0)


class QueueEntry(Base):
    """Job.status determines membership. Older jobs without entries keep their original FIFO order."""
    __tablename__ = "job_queue_entries"

    job_id = Column(Integer, ForeignKey("jobs.id", ondelete="CASCADE"), primary_key=True, autoincrement=False)
    submitted_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    sort_rank = Column(Integer, nullable=False)


class JobRun(Base):
    """Worker ownership is exclusive until the job finishes or contact is lost."""
    __tablename__ = "job_runs"

    job_id = Column(Integer, ForeignKey("jobs.id"), primary_key=True, autoincrement=False)
    active_node_id = Column(Integer, ForeignKey("nodes.id"), unique=True)
    last_contact = Column(DateTime, nullable=False, default=datetime.utcnow)
    stop_requested = Column(Boolean, default=False, nullable=False)
    exit_code = Column(Integer)
    message = Column(String(500))


class JobLog(Base):
    """Sequence numbers make retries of a worker's log uploads idempotent."""
    __tablename__ = "job_logs"

    job_id = Column(Integer, ForeignKey("jobs.id"), primary_key=True)
    sequence = Column(Integer, primary_key=True)
    stream = Column(String(10), nullable=False)
    content = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)


class Complaint(Base):
    """An issue reported by a researcher or host; triaged by an admin."""
    __tablename__ = "complaints"

    id = Column(Integer, primary_key=True)
    from_user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    about_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    about_node_id = Column(Integer, ForeignKey("nodes.id"), nullable=True)
    subject = Column(String(200), nullable=False)
    body = Column(Text, nullable=True)
    type = Column(String(20), default="other", nullable=False)   # billing|host|specs|drive|other
    status = Column(String(20), default="open", nullable=False)  # open|in_review|resolved
    created_at = Column(DateTime, default=datetime.utcnow)
    resolved_at = Column(DateTime, nullable=True)
    resolved_by = Column(Integer, ForeignKey("users.id"), nullable=True)


class UserSession(Base):
    """One signed-in browser/device. Only a SHA-256 hash of the token is stored."""
    __tablename__ = "user_sessions"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    token_hash = Column(String(64), unique=True, nullable=False)
    method = Column(String(20), default="google", nullable=False)   # google | dev
    user_agent = Column(String(300), nullable=True)
    ip_address = Column(String(64), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    last_seen_at = Column(DateTime, default=datetime.utcnow)
    expires_at = Column(DateTime, nullable=False)
    revoked_at = Column(DateTime, nullable=True)


class WorkspaceViolation(Base):
    """F3: a file access a job tried outside its isolated folder (blocked)."""
    __tablename__ = "workspace_violations"

    id = Column(Integer, primary_key=True)
    node_id = Column(Integer, ForeignKey("nodes.id"), nullable=False, index=True)
    job_id = Column(Integer, ForeignKey("jobs.id"), nullable=True, index=True)
    operation = Column(String(30), nullable=False)       # open | listdir | remove | spawn | ...
    attempted_path = Column(String(500), nullable=False)
    reason = Column(String(200), nullable=False)
    job_stopped = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)


class NodeTelemetry(Base):
    """F5: one status report from a node's worker agent (kept for 24 hours)."""
    __tablename__ = "node_telemetry"

    id = Column(Integer, primary_key=True)
    node_id = Column(Integer, ForeignKey("nodes.id"), nullable=False, index=True)
    reported_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    gpu_util_pct = Column(Float, nullable=False)
    vram_used_gb = Column(Float, nullable=False)
    vram_total_gb = Column(Float, nullable=False)
    gpu_temp_c = Column(Float, nullable=False)
    cpu_util_pct = Column(Float, nullable=False)
    ram_used_gb = Column(Float, nullable=False)
    ram_total_gb = Column(Float, nullable=False)
    simulated = Column(Boolean, default=False, nullable=False)   # true = no supported GPU, values simulated
    gpu_name = Column(String(100), nullable=True)                 # what the agent actually detected


class DriveConnection(Base):
    """F6: a researcher's Google Drive link. The refresh token is stored encrypted."""
    __tablename__ = "drive_connections"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True, nullable=False)
    google_email = Column(String(255), nullable=True)
    refresh_token_enc = Column(Text, nullable=False)
    scopes = Column(String(500), nullable=True)
    status = Column(String(20), default="connected", nullable=False)   # connected | expired
    results_folder_id = Column(String(128), nullable=True)            # "TensorGrid results" folder in their Drive
    connected_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class Workspace(Base):
    """F6: a Google Drive folder a researcher uses as a training project."""
    __tablename__ = "workspaces"
    __table_args__ = (UniqueConstraint("user_id", "drive_folder_id", name="uq_workspace_user_folder"),)

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    name = Column(String(120), nullable=False)
    drive_folder_id = Column(String(128), nullable=False)
    drive_folder_path = Column(String(500), nullable=True)      # "My Drive / research / resnet"
    script_file_id = Column(String(128), nullable=True)
    script_path = Column(String(500), nullable=True)            # relative to the folder, e.g. "train.py"
    config_file_id = Column(String(128), nullable=True)
    config_path = Column(String(500), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class JobOutput(Base):
    """F6: a checkpoint / output file a job produced, uploaded to the researcher's Drive."""
    __tablename__ = "job_outputs"

    id = Column(Integer, primary_key=True)
    job_id = Column(Integer, ForeignKey("jobs.id"), nullable=False, index=True)
    workspace_id = Column(Integer, ForeignKey("workspaces.id"), nullable=True, index=True)
    kind = Column(String(20), nullable=False)                   # output | checkpoint
    path = Column(String(500), nullable=False)                  # e.g. "outputs/model.pt"
    size_bytes = Column(BigInteger, default=0, nullable=False)
    drive_file_id = Column(String(128), nullable=False)
    drive_link = Column(String(500), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class JobRecovery(Base):
    """The replacement job's lifecycle is the durable recovery outcome."""
    __tablename__ = "job_recoveries"

    source_id = Column(Integer, ForeignKey("jobs.id"), primary_key=True)
    checkpoint_id = Column(Integer, ForeignKey("job_outputs.id"), nullable=False)
    replacement_id = Column(Integer, ForeignKey("jobs.id"), unique=True, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)


class AdminEvent(Base):
    __tablename__ = "admin_events"

    id = Column(Integer, primary_key=True)
    admin_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    action = Column(String(120), nullable=False)
    resource = Column(String(30), nullable=False)
    target_id = Column(Integer, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
