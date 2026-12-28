"""Customer-facing sandbox response models. Times are Unix seconds unless documented otherwise."""

from __future__ import annotations

from typing import Dict, List, Optional
from typing_extensions import Literal, TypeAlias

from pydantic import Field

from ..._models import BaseModel

SandboxStatus: TypeAlias = Literal[
    "PROVISIONING",
    "ACTIVE",
    "PAUSING",
    "PAUSED",
    "RESUMING",
    "STOPPING",
    "DOWN",
    "STARTING",
    "RESIZING",
    "DELETING",
    "FAILED",
    "LOST",
    "FORKING",
    "CHECKPOINTING",
    "ROLLING_BACK",
]


class Egress(BaseModel):
    default_action: Literal["allow", "deny", "default"]
    allow: Optional[List[str]] = None
    deny: Optional[List[str]] = None


class NetworkPolicy(BaseModel):
    egress: Optional[Egress] = None


class Port(BaseModel):
    port: int
    access: Literal["token", "private"]
    created_at: float
    proxy_url: Optional[str] = None
    url: Optional[str] = None
    """Credential URL returned only when a token port is exposed. Store it securely."""


class ExecResult(BaseModel):
    krn_id: Optional[str] = None
    stdout: str
    stderr: str
    exit_code: int
    duration_ms: float
    timed_out: bool = False
    truncated: bool = False
    error: Optional[str] = None
    oom_killed: bool = False


class Sandbox(BaseModel):
    krn_id: str
    name: str
    status: SandboxStatus
    is_deleted: bool
    flavor: str
    vcpus: int
    mem_mib: int
    cpu_millis: Optional[int] = None
    disk_mib: Optional[int] = None
    template: str
    image: Optional[str] = None
    workdir: Optional[str] = None
    user: Optional[str] = None
    ttl_seconds: int
    created_at: float
    expires_at: float
    updated_at: float
    env: List[str]
    """Environment variable names only; values are never returned."""
    account_id: Optional[str] = None
    customer_id: Optional[str] = None
    region: str
    tenant: Optional[str] = None
    billing_id: Optional[str] = None
    last_operation: Optional[str] = None
    operation_id: Optional[str] = None
    last_error: Optional[str] = None
    forked_from: Optional[str] = None
    """Source sandbox KRN for a forked child; absent on non-forked sandboxes."""
    paused_at: Optional[float] = None
    """When the sandbox was paused, in Unix seconds; absent after resume or start."""
    paused_by: Optional[Literal["pause", "stop"]] = None
    """Which action paused the sandbox. Stop can pause it depending on server configuration."""
    allowed_actions: Optional[List[str]] = None
    """Actions currently allowed by the server. Missing is distinct from an empty list."""
    network: Optional[NetworkPolicy] = None
    ports: Optional[List[Port]] = None
    timing_ms: Optional[Dict[str, float]] = None
    exec: Optional[ExecResult] = None


class Snapshot(BaseModel):
    id: str
    snapshot_type: str
    state: str
    size_bytes: Optional[int]
    """Bytes on disk, or None while the size is being calculated or unavailable."""
    created_at: float
    snapshot_name: Optional[str] = None
    origin: Optional[str] = None
    label: Optional[str] = None
    retention_tier: Optional[str] = None
    failure_reason: Optional[str] = None


class FlavorSize(BaseModel):
    flavor: str
    vcpus: int
    mem_mib: int
    cpu_millis: Optional[int] = None
    disk_mib: Optional[int] = None


class ResizeSpec(BaseModel):
    from_: FlavorSize = Field(alias="from")
    to: FlavorSize
    running: bool


class Operation(BaseModel):
    id: str
    state: Literal["pending", "running", "succeeded", "failed"]
    type: str
    attempts: int
    resize: Optional[ResizeSpec] = None
    krn_id: Optional[str] = None
    template: Optional[str] = None
    error: Optional[str] = None
    account_id: Optional[str] = None
    customer_id: Optional[str] = None
    region: str
    created_at: float
    updated_at: float
    finished_at: Optional[float] = None


class Template(BaseModel):
    krn_id: str
    id: str
    default_template: bool
    custom: bool
    status: str
    description: Optional[str] = None
    version: Optional[str] = None
    min_vcpus: Optional[float] = None
    min_mem_mib: Optional[int] = None
    image: Optional[str] = None
    build_error: Optional[str] = None
    created_at: Optional[float] = None
    operation_id: Optional[str] = None


class Flavor(BaseModel):
    id: str
    name: str
    vcpus: float
    ram_gib: float
    local_disk_gib: float
    cost: float
    currency: str
    unit: str
    region: str


class Command(BaseModel):
    command_id: str
    krn_id: str
    cmd: str
    user: str
    pid: int
    status: Literal["running", "exited", "killed", "timed_out", "lost"]
    started_at: float
    cwd: Optional[str] = None
    timeout_seconds: Optional[int] = None
    exit_code: Optional[int] = None
    finished_at: Optional[float] = None
    error: Optional[str] = None
    account_id: Optional[str] = None
    customer_id: Optional[str] = None
    region: Optional[str] = None


class CommandOutput(BaseModel):
    command: Command
    stdout: str
    stderr: str
    stdout_offset: int
    stderr_offset: int
    stdout_size: int
    stderr_size: int


class SandboxStats(BaseModel):
    krn_id: str
    timestamp: float
    cpu_count: int
    cpu_used_pct: float
    cpu_busy_seconds: float
    cpu_total_seconds: float
    memory_used_mib: float
    memory_total_mib: float
    processes: int
    network_rx_bytes: int
    network_tx_bytes: int
    disk_used_mib: Optional[float] = None
    disk_available_mib: Optional[float] = None
    disk_total_mib: Optional[float] = None


class SandboxLifetimeStats(BaseModel):
    count: int
    p50: float
    p90: float
    p95: float
    p99: float
    average: float
    max: float


class SandboxLifetimePoint(BaseModel):
    krn_id: str
    name: str
    flavor: Optional[str] = None
    template: Optional[str] = None
    created_at: float
    deleted_at: float
    lifetime_seconds: float
    active_seconds: float


class SandboxQuotaUse(BaseModel):
    sandboxes: int
    vcpus: int
    mem_mib: int


class SandboxQuotaLimits(BaseModel):
    sandboxes: Optional[int] = None


class SandboxSizeLimits(BaseModel):
    vcpus: Optional[int] = None
    mem_mib: Optional[int] = None


class SandboxQuota(BaseModel):
    used: SandboxQuotaUse
    limits: Optional[SandboxQuotaLimits] = None
    per_sandbox_max: Optional[SandboxSizeLimits] = None


class SandboxMetrics(BaseModel):
    start_time: float
    end_time: float
    concurrent_sandboxes: int
    sandboxes_by_status: Dict[str, int]
    sandboxes_created: int
    sandboxes_deleted: int
    creation_rate_per_hour: float
    active_seconds: float
    lifetime_seconds: SandboxLifetimeStats
    lifetime_points: List[SandboxLifetimePoint]
    lifetime_points_truncated: bool
    quota: SandboxQuota


class FileUpload(BaseModel):
    name: str
    path: str
    size_bytes: int
    sha256: str
    type: Optional[str] = None


class UploadSession(BaseModel):
    upload_id: str
    krn_id: str
    path: str
    status: Literal["open", "completing", "completed", "aborted", "failed"]
    size_bytes: int
    part_size_bytes: int
    part_count: int
    received_parts: List[int]
    missing_parts: List[int]
    created_at: float
    expires_at: float
    sha256: Optional[str] = None
    result: Optional[FileUpload] = None
    error: Optional[str] = None


class UploadSessionList(BaseModel):
    uploads: List[UploadSession]
    total: int


class UploadPart(BaseModel):
    upload_id: str
    part: int
    size_bytes: int
    sha256: str


class FileEntry(BaseModel):
    path: str
    name: str
    file_type: str
    size_bytes: int
    mode: int
    modified_at: Optional[str] = None
    owner_uid: int
    owner_gid: int
    symlink_target: Optional[str] = None
    link_count: Optional[int] = None


class FileStatDetails(BaseModel):
    entry: FileEntry


class FileListDetails(BaseModel):
    entries: List[FileEntry]


class FileOkDetails(BaseModel):
    ok: bool


class FileSearchMatch(BaseModel):
    path: str
    line: int
    column: int
    text: str


class FileSearchDetails(BaseModel):
    matches: List[FileSearchMatch]
    truncated: bool


class FileReplaceDetails(BaseModel):
    path: str
    replacements: int


class ShellSession(BaseModel):
    session_id: str
    process_id: str
    status: str
    created_at: str
    attached: bool
    shell: str
    name: Optional[str] = None
    pid: Optional[int] = None
    cwd: Optional[str] = None


class ShellSessionListDetails(BaseModel):
    sessions: List[ShellSession]


class TerminalTicket(BaseModel):
    krn_id: str
    ticket: str
    url: str
    expires_at: str
    """RFC 3339 timestamp; unlike other service timestamps, this is a string."""


class ShellSessionTicket(TerminalTicket):
    session_id: str


class UsageInterval(BaseModel):
    flavor: str
    started_at: float
    seconds: int
    vcpus: Optional[int] = None
    mem_mib: Optional[int] = None
    stopped_at: Optional[float] = None


class UsageEvent(BaseModel):
    id: str
    operation: str
    at: float
    source: str
    billed: bool
    flavor: Optional[str] = None


class FlavorUsage(BaseModel):
    flavor: str
    seconds: int
    vcpu_seconds: int
    mem_mib_seconds: int
    vcpus: Optional[int] = None
    mem_mib: Optional[int] = None


class Usage(BaseModel):
    krn_id: str
    name: str
    account_id: str
    customer_id: str
    region: str
    metering_status: str
    running_seconds: int
    vcpu_seconds: int
    mem_mib_seconds: int
    by_flavor: List[FlavorUsage]
    intervals: List[UsageInterval]
    events: List[UsageEvent]
    closed: bool
    closed_at: Optional[float] = None
    updated_at: float
    flavor: Optional[str] = None
    running_since: Optional[float] = None


class Page(BaseModel):
    total: int
    limit: int
    offset: int


class SandboxPage(Page):
    sandboxes: List[Sandbox]


class SnapshotPage(Page):
    snapshots: List[Snapshot]


class TemplatePage(Page):
    default: str
    templates: List[Template]


class FlavorPage(Page):
    flavors: List[Flavor]


class CommandPage(Page):
    krn_id: str
    commands: List[Command]


class PortPage(Page):
    ports: List[Port]


class TemplateDeleted(BaseModel):
    id: str
    krn_id: str
    status: Literal["deleted"]


class PortClosed(BaseModel):
    krn_id: str
    port: int
    status: Literal["closed"]


class Envelope(BaseModel):
    code: str
    message: Optional[str] = None


class SandboxResponse(Envelope):
    details: Sandbox


class SnapshotResponse(Envelope):
    details: Snapshot


class SnapshotListResponse(Envelope):
    details: SnapshotPage


class SandboxListResponse(Envelope):
    details: SandboxPage


class TemplateResponse(Envelope):
    details: Template


class TemplateListResponse(Envelope):
    details: TemplatePage


class TemplateDeleteResponse(Envelope):
    details: TemplateDeleted


class FlavorListResponse(Envelope):
    details: FlavorPage


class OperationResponse(Envelope):
    details: Operation


class ExecResponse(Envelope):
    details: ExecResult


class CommandResponse(Envelope):
    details: Command


class CommandListResponse(Envelope):
    details: CommandPage


class CommandOutputResponse(Envelope):
    details: CommandOutput


class FileUploadResponse(Envelope):
    details: FileUpload


class FileStatResponse(Envelope):
    details: FileStatDetails


class FileListResponse(Envelope):
    details: FileListDetails


class FileOpResponse(Envelope):
    details: FileOkDetails


class FileSearchResponse(Envelope):
    details: FileSearchDetails


class FileReplaceResponse(Envelope):
    details: FileReplaceDetails


class ShellSessionResponse(Envelope):
    details: ShellSession


class ShellSessionListResponse(Envelope):
    details: ShellSessionListDetails


class ShellSessionTicketResponse(Envelope):
    details: ShellSessionTicket


class SandboxStatsResponse(Envelope):
    details: SandboxStats


class SandboxMetricsResponse(Envelope):
    details: SandboxMetrics


class UploadSessionResponse(Envelope):
    details: UploadSession


class UploadSessionListResponse(Envelope):
    details: UploadSessionList


class UploadPartResponse(Envelope):
    details: UploadPart


class NetworkEnforcement(BaseModel):
    status: Literal["pending", "applied", "failed"]
    applied_at: Optional[float] = None


class NetworkDetails(NetworkPolicy):
    enforcement: Optional[NetworkEnforcement] = None
    operation_id: Optional[str] = None


class NetworkResponse(Envelope):
    details: NetworkDetails


class PortResponse(Envelope):
    details: Port


class PortListResponse(Envelope):
    details: PortPage


class PortCloseResponse(Envelope):
    details: PortClosed


class TerminalTicketResponse(Envelope):
    details: TerminalTicket


class UsageResponse(Envelope):
    details: Usage


class ExecOutputEvent(BaseModel):
    type: Literal["stdout", "stderr"]
    data: str


class ExecExitEvent(BaseModel):
    type: Literal["exit"]
    exit_code: int
    timed_out: bool = False
    duration_ms: float


class ExecErrorEvent(BaseModel):
    type: Literal["error"]
    error: str
