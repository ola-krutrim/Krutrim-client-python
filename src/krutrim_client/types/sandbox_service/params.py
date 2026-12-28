"""Typed request bodies. Omitted fields use service defaults."""

from __future__ import annotations

from typing import Dict, List
from typing_extensions import Literal, Required, TypedDict


class EgressParams(TypedDict, total=False):
    default_action: Required[Literal["allow", "deny", "default"]]
    allow: List[str]
    deny: List[str]


class NetworkPolicyParams(TypedDict, total=False):
    egress: EgressParams


class CreateExecParams(TypedDict, total=False):
    cmd: Required[str]
    cwd: str
    env: Dict[str, str]
    stdin: str
    user: str
    timeout_seconds: int


class ExecParams(CreateExecParams, total=False):
    stream: bool


class SandboxCreateParams(TypedDict, total=False):
    name: Required[str]
    flavor: Required[str]
    template: str
    image: str
    ttl_seconds: int
    env: Dict[str, str]
    network: NetworkPolicyParams
    start_cmd: str
    exec: CreateExecParams


class SandboxForkParams(TypedDict, total=False):
    name: str
    mode: Literal["memory", "disk"]
    ttl_seconds: int


class SnapshotCreateParams(TypedDict, total=False):
    label: str


class SnapshotRollbackParams(TypedDict, total=False):
    snapshot_id: str
    snapshot_name: str
    auto_restart: bool


class TemplateCreateParams(TypedDict, total=False):
    name: Required[str]
    image: Required[str]
    description: str


class CommandCreateParams(TypedDict, total=False):
    cmd: Required[str]
    cwd: str
    env: Dict[str, str]
    user: str
    timeout_seconds: int


class SandboxExtendParams(TypedDict):
    ttl_seconds: int


class SandboxResizeParams(TypedDict):
    flavor: str


class PortExposeParams(TypedDict, total=False):
    port: Required[int]
    access: Literal["token", "private"]


class FileStatParams(TypedDict, total=False):
    path: Required[str]
    user: str


class FileListParams(FileStatParams, total=False):
    depth: int


class FileMkdirParams(FileStatParams, total=False):
    parents: bool


class FileRemoveParams(FileStatParams, total=False):
    recursive: bool


class FileRenameParams(TypedDict, total=False):
    old_path: Required[str]
    new_path: Required[str]
    user: str


class FileChmodParams(FileStatParams, total=False):
    mode: Required[int]


class FileSearchParams(FileStatParams, total=False):
    pattern: Required[str]
    regex: bool
    case_sensitive: bool
    include: List[str]
    max_results: int


class FileReplaceParams(FileStatParams, total=False):
    old_text: Required[str]
    new_text: str
    regex: bool
    replace_all: bool


class TerminalSizeParams(TypedDict):
    cols: int
    rows: int


class ShellSessionCreateParams(TypedDict, total=False):
    name: str
    shell: List[str]
    cwd: str
    env: Dict[str, str]
    size: TerminalSizeParams
    user: str


class ShellSessionAttachParams(TypedDict, total=False):
    output_cursor: int


class SandboxMetricsParams(TypedDict, total=False):
    start_time: float
    end_time: float


class UploadCreateParams(TypedDict, total=False):
    path: Required[str]
    size_bytes: Required[int]
    sha256: str
