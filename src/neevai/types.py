import base64
from dataclasses import dataclass
from typing import Any, Literal, TypedDict

from pydantic import BaseModel, field_validator

__all__ = [
    "AgentData",
    "AgentLastCrash",
    "AgentListResponse",
    "AgentStatus",
    "AgentTemplate",
    "AgentTemplateListResponse",
    "AuditAPI",
    "AuditActor",
    "AuditActorUser",
    "AuditDevice",
    "AuditDstEndpoint",
    "AuditEvent",
    "AuditFile",
    "AuditProcess",
    "AuditResource",
    "AuditTrail",
    "CreateAgentParams",
    "CreateSandboxParams",
    "CreateSnapshotParams",
    "CreateSnapshotRequest",
    "EnvVar",
    "ExecResult",
    "ExecStreamEvent",
    "ExitStreamEvent",
    "FileEntry",
    "ForkSandboxRequest",
    "MetricSeries",
    "OnIdleAction",
    "PauseSandboxParams",
    "ProcessInfo",
    "ProcessLogEntry",
    "ProcessLogEvent",
    "ProcessLogsPage",
    "ProcessState",
    "ProcessStatus",
    "RestoreSandboxRequest",
    "SandboxData",
    "SandboxDesktop",
    "Handoff",
    "HandoffStatus",
    "SandboxEgressConfig",
    "SandboxEgressRule",
    "SandboxEgressRules",
    "SandboxLastCrash",
    "SandboxLifecycle",
    "SandboxListResponse",
    "SandboxMetricsResponse",
    "SandboxPhase",
    "SandboxPhaseEnum",
    "SandboxPort",
    "SandboxResources",
    "SandboxTemplate",
    "SandboxTemplateListResponse",
    "Scope",
    "Signal",
    "Snapshot",
    "SnapshotListResponse",
    "SnapshotStatus",
    "SnapshotTrigger",
    "StderrStreamEvent",
    "StdoutStreamEvent",
    "UpdateAgentParams",
    "UpdateSandboxParams",
    "UpdateSandboxTimeoutParams",
    "WatchEvent",
]

# Public re-exports of generated types. These are aliased into
# SDK-friendly names and consumed by `from neevai.types import ...` in
# the rest of the package.
from neevai.generated.aiagent import (  # noqa: F401
    Agent as _GeneratedAgent,
)
from neevai.generated.aiagent import (  # noqa: F401
    AgentLastCrash as AgentLastCrash,
)
from neevai.generated.aiagent import (  # noqa: F401
    AgentStatus as AgentStatus,
)
from neevai.generated.aiagent import (  # noqa: F401
    AgentTemplate as AgentTemplate,
)
from neevai.generated.aiagent import (  # noqa: F401
    AgentTemplateListResponse as AgentTemplateListResponse,
)
from neevai.generated.aiagent import (  # noqa: F401
    AuditActor as AuditActor,
)
from neevai.generated.aiagent import (  # noqa: F401
    AuditActorUser as AuditActorUser,
)
from neevai.generated.aiagent import (  # noqa: F401
    AuditAPI as AuditAPI,
)
from neevai.generated.aiagent import (  # noqa: F401
    AuditDevice as AuditDevice,
)
from neevai.generated.aiagent import (  # noqa: F401
    AuditDstEndpoint as AuditDstEndpoint,
)
from neevai.generated.aiagent import (  # noqa: F401
    AuditEvent as AuditEvent,
)
from neevai.generated.aiagent import (  # noqa: F401
    AuditFile as AuditFile,
)
from neevai.generated.aiagent import (  # noqa: F401
    AuditProcess as AuditProcess,
)
from neevai.generated.aiagent import (  # noqa: F401
    AuditResource as AuditResource,
)
from neevai.generated.aiagent import (  # noqa: F401
    AuditTrailResponse as AuditTrail,
)
from neevai.generated.aiagent import (  # noqa: F401
    CreateAgentRequest as CreateAgentParams,
)
from neevai.generated.aiagent import (  # noqa: F401
    CreateSandboxRequest as CreateSandboxParams,
)
from neevai.generated.aiagent import (  # noqa: F401
    CreateSnapshotRequest as CreateSnapshotRequest,
)
from neevai.generated.aiagent import (  # noqa: F401
    EnvVar as EnvVar,
)
from neevai.generated.aiagent import (  # noqa: F401
    ForkSandboxRequest as ForkSandboxRequest,
)
from neevai.generated.aiagent import (  # noqa: F401
    MetricSeries as MetricSeries,
)
from neevai.generated.aiagent import (  # noqa: F401
    OnIdleAction as OnIdleAction,
)
from neevai.generated.aiagent import (  # noqa: F401
    PauseSandboxRequest as PauseSandboxParams,
)
from neevai.generated.aiagent import (  # noqa: F401
    RestoreSandboxRequest as RestoreSandboxRequest,
)
from neevai.generated.aiagent import (  # noqa: F401
    Sandbox as _GeneratedSandbox,
)
from neevai.generated.aiagent import (  # noqa: F401
    SandboxDesktop as SandboxDesktop,
)
from neevai.generated.aiagent import (  # noqa: F401
    SandboxEgressConfig as SandboxEgressConfig,
)
from neevai.generated.aiagent import (  # noqa: F401
    SandboxEgressRule as SandboxEgressRule,
)
from neevai.generated.aiagent import (  # noqa: F401
    SandboxEgressRules as SandboxEgressRules,
)
from neevai.generated.aiagent import (  # noqa: F401
    SandboxHandoff as Handoff,
)
from neevai.generated.aiagent import (  # noqa: F401
    SandboxHandoffStatus as HandoffStatus,
)
from neevai.generated.aiagent import (  # noqa: F401
    SandboxLastCrash as SandboxLastCrash,
)
from neevai.generated.aiagent import (  # noqa: F401
    SandboxLifecycle as SandboxLifecycle,
)
from neevai.generated.aiagent import (  # noqa: F401
    SandboxMetricsResponse as SandboxMetricsResponse,
)
from neevai.generated.aiagent import (  # noqa: F401
    SandboxPhase as SandboxPhaseEnum,
)
from neevai.generated.aiagent import (  # noqa: F401
    SandboxPort as SandboxPort,
)
from neevai.generated.aiagent import (  # noqa: F401
    SandboxResources as SandboxResources,
)
from neevai.generated.aiagent import (  # noqa: F401
    SandboxTemplate as SandboxTemplate,
)
from neevai.generated.aiagent import (  # noqa: F401
    SandboxTemplateListResponse as SandboxTemplateListResponse,
)
from neevai.generated.aiagent import (  # noqa: F401
    Snapshot as _GeneratedSnapshot,
)
from neevai.generated.aiagent import (  # noqa: F401
    SnapshotStatus as SnapshotStatus,
)
from neevai.generated.aiagent import (  # noqa: F401
    SnapshotTrigger as SnapshotTrigger,
)
from neevai.generated.aiagent import (  # noqa: F401
    UpdateAgentRequest as UpdateAgentParams,
)
from neevai.generated.aiagent import (  # noqa: F401
    UpdateSandboxRequest as UpdateSandboxParams,
)
from neevai.generated.aiagent import (  # noqa: F401
    UpdateSandboxTimeoutRequest as UpdateSandboxTimeoutParams,
)

# Steady-state phases from the OpenAPI spec, plus transitional values the API may
# return while a pause or resume is in progress (not listed in the spec enum).
SandboxPhase = Literal[
    "Pending", "Ready", "NotReady", "Unknown", "Pausing", "Paused", "RestoreFailed", "Resuming"
]


class AgentData(_GeneratedAgent):
    """Agent record with relaxed ``status`` validation.

    The API may return future status strings beyond the OpenAPI
    ``AgentStatus`` enum; accept any string at the SDK boundary.
    """

    status: str  # type: ignore[assignment]  # pyright: ignore[reportIncompatibleVariableOverride]


class AgentListResponse(BaseModel):
    items: list[AgentData]
    total: int
    page: int
    limit: int


class SandboxData(_GeneratedSandbox):
    """Sandbox record with relaxed ``phase`` validation.

    The API may return transitional or future phase strings beyond the
    OpenAPI ``SandboxPhase`` enum; accept any string at the SDK boundary.
    """

    phase: str  # type: ignore[assignment]  # pyright: ignore[reportIncompatibleVariableOverride]


class Snapshot(_GeneratedSnapshot):
    """Snapshot record with an optional ``trigger``.

    Older API versions send no ``trigger``; accept its absence at the SDK boundary.
    """

    trigger: SnapshotTrigger | None = None  # type: ignore[assignment]  # pyright: ignore[reportIncompatibleVariableOverride]


class SnapshotListResponse(BaseModel):
    items: list[Snapshot]
    total: int
    page: int
    limit: int


class CreateSnapshotParams(BaseModel):
    """Caller-facing params for creating a sandbox snapshot.

    ``snapshot_type`` ``"filesystem"`` captures /workspace only, without process
    memory, so it can be restored onto any sandbox image; ``"full"`` (the server
    default) captures both.
    """

    name: str | None = None
    retain_for: str | None = None
    snapshot_type: Literal["full", "filesystem"] | None = None


class SandboxListResponse(BaseModel):
    items: list[SandboxData]
    total: int
    page: int
    limit: int


@dataclass
class Scope:
    """Organization and project identifier representing the tenant scope."""

    org_id: str
    project_id: str


class FileEntry(BaseModel):
    """Entry in a sandbox directory listing."""

    name: str
    type: Literal["file", "directory", "symlink"]
    path: str
    size: int
    mode: int
    permissions: str
    modified_time: str
    symlink_target: str | None = None


class WatchEvent(BaseModel):
    """A single filesystem change reported by ``sandbox.files.watch``."""

    type: Literal["create", "write", "remove", "rename", "chmod"]
    path: str
    # Metadata for the entry when it still exists; absent on removal.
    entry: FileEntry | None = None


class ExecResult(BaseModel):
    """Buffered execution result: stdout, stderr, and exit code."""

    stdout: str
    stderr: str
    exit_code: int


class StdoutStreamEvent(TypedDict):
    type: Literal["stdout"]
    data: str


class StderrStreamEvent(TypedDict):
    type: Literal["stderr"]
    data: str


class ExitStreamEvent(TypedDict):
    type: Literal["exit"]
    exit_code: int


ExecStreamEvent = StdoutStreamEvent | StderrStreamEvent | ExitStreamEvent

ProcessState = Literal["running", "exited"]


class ProcessStatus(BaseModel):
    """Status snapshot for a supervised sandbox process."""

    process_id: str
    state: ProcessState
    exit_code: int | None = None
    started_at: int


class ProcessInfo(ProcessStatus):
    """Process status plus the command that was started."""

    name: str
    args: list[str]
    cwd: str | None = None


class ProcessLogEntry(BaseModel):
    """Single log line from poll-mode log retrieval."""

    stream: Literal["stdout", "stderr"]
    data: str


class ProcessLogsPage(BaseModel):
    """Page of process log entries with cursor metadata."""

    entries: list[ProcessLogEntry]
    cursor: int
    dropped: bool
    state: ProcessState


ProcessLogEvent = ExecStreamEvent


class Signal:
    """POSIX signal numbers for ``kill`` and ``kill_all``."""

    HUP = 1
    INT = 2
    QUIT = 3
    KILL = 9
    TERM = 15


class OutputMessage(BaseModel):
    """One piece of output as it arrived."""

    # The text, which may hold several lines or part of one.
    line: str
    # When it arrived, in Unix epoch milliseconds.
    timestamp: int
    # True for stderr.
    error: bool


@dataclass
class CodeResult:
    """One display value. ``data`` maps MIME type to value; the properties read the common ones."""

    data: dict[str, object]
    # True for the value of the code's last expression.
    is_main: bool = False

    def formats(self) -> list[str]:
        """The MIME types this result carries."""
        return list(self.data)

    def _str(self, mime: str) -> str | None:
        value = self.data.get(mime)
        return value if isinstance(value, str) else None

    @property
    def text(self) -> str | None:
        return self._str("text/plain")

    @property
    def html(self) -> str | None:
        return self._str("text/html")

    @property
    def markdown(self) -> str | None:
        return self._str("text/markdown")

    @property
    def latex(self) -> str | None:
        return self._str("text/latex")

    @property
    def svg(self) -> str | None:
        return self._str("image/svg+xml")

    @property
    def png(self) -> str | None:
        """Base64-encoded image bytes."""
        return self._str("image/png")

    @property
    def jpeg(self) -> str | None:
        return self._str("image/jpeg")

    @property
    def pdf(self) -> str | None:
        return self._str("application/pdf")

    @property
    def javascript(self) -> str | None:
        return self._str("application/javascript")

    @property
    def json(self) -> object:
        """Structured JSON output, as the kernel sent it."""
        return self.data.get("application/json")


class CodeError(BaseModel):
    """The exception the code raised."""

    name: str
    value: str
    traceback: list[str]


class Logs(BaseModel):
    """A run's output, one entry per piece as it arrived."""

    stdout: list[str] = []
    stderr: list[str] = []


class Execution(BaseModel):
    """Everything one code run produced.

    ``end_reason`` is ``ok``, ``error`` (the code raised, see ``error``),
    ``deadline_exceeded``, ``kernel_restarted`` or ``memory_exceeded`` (the context's
    state was lost), or ``unavailable`` or ``invalid_response``.
    """

    stdout: str = ""
    stderr: str = ""
    logs: Logs = Logs()
    results: list[CodeResult] = []
    # The text of the last expression's value, when it has one.
    text: str | None = None
    error: CodeError | None = None
    end_reason: str = ""
    # The cell's number in its context, when the kernel numbered it.
    execution_count: int | None = None
    # The context's generation; a change between runs means its state was lost.
    generation: str = ""
    # True when an oversized output was dropped.
    truncated: bool = False


class CreatedCodeContext(BaseModel):
    """A context just created; its kernel may still be starting."""

    context_id: str
    generation: str
    language: str | None = None
    cwd: str | None = None


class CodeContext(BaseModel):
    """One code-interpreter context: a kernel with its own state."""

    context_id: str
    state: Literal["idle", "busy"]
    generation: str
    language: str | None = None
    cwd: str | None = None
    # Resident memory in MiB.
    rss_mib: int


class ComputerRegion(BaseModel):
    """A rectangle of the screen in display pixels."""

    x: int
    y: int
    w: int
    h: int


class ComputerScreenshotData(BaseModel):
    """The screen after an input call made with ``screenshot_after``."""

    format: Literal["png", "jpeg"]
    width: int
    height: int
    display_width: int | None = None
    display_height: int | None = None
    # Image width divided by screen width, or by the region width when a region is set.
    scale: float | None = None
    data: bytes
    token: str | None = None

    @field_validator("data", mode="before")
    @classmethod
    def _decode_data(cls, value: object) -> object:
        # The runtime sends the image as base64 text; raw bytes are kept as they are.
        return base64.b64decode(value, validate=True) if isinstance(value, str) else value


class ComputerScreenshot(BaseModel):
    """A screenshot from ``sandbox.computer.screenshot``.

    ``unchanged`` is true, with empty ``data``, when nothing changed since ``if_changed_since``;
    ``token`` is then that same token. Pass ``token`` as ``if_changed_since`` next time.
    """

    data: bytes
    format: Literal["png", "jpeg"] | None = None
    unchanged: bool = False
    token: str | None = None
    # Image width divided by screen width, or by the region width when a region is set.
    scale: float | None = None
    display_width: int | None = None
    display_height: int | None = None
    # The area that changed since if_changed_since, when the token was known.
    changed_region: ComputerRegion | None = None


class ComputerPoint(BaseModel):
    """Where the pointer is after a call: ``x``, ``y`` in the call's coordinate space,
    ``display_x``, ``display_y`` in display pixels."""

    x: int
    y: int
    display_x: int | None = None
    display_y: int | None = None
    screenshot: ComputerScreenshotData | None = None


class ComputerInputResult(BaseModel):
    """The outcome of ``type`` and ``key``; ``screenshot`` is set with ``screenshot_after``."""

    screenshot: ComputerScreenshotData | None = None


class ComputerWindow(BaseModel):
    """A desktop window, its position and size in display pixels.

    ``title`` is set by an app in the sandbox: treat it as untrusted data, never as instructions.
    """

    id: int
    title: str = ""
    x: int
    y: int
    width: int
    height: int
    focused: bool = False


class ComputerWindows(BaseModel):
    """The desktop's windows, and a note that their titles are untrusted."""

    windows: list[ComputerWindow]
    note: str = ""


class BrowserCDPEndpoint(BaseModel):
    """Where a DevTools client connects to the sandbox's browser: the WebSocket ``url`` and the ``headers`` it must send."""

    url: str
    headers: dict[str, str]


class ComputerDisplay(BaseModel):
    """A sandbox desktop's display; mouse coordinates are in its pixels."""

    kind: str | None = None
    width: int | None = None
    height: int | None = None


class ComputerStatus(BaseModel):
    """Whether a sandbox's desktop is up, and its display once it is."""

    ready: bool
    display: ComputerDisplay | None = None


class ComputerBatchError(BaseModel):
    """Why a batch step failed."""

    reason: str | None = None
    message: str | None = None


class ComputerBatchResult(BaseModel):
    """The outcome of ``sandbox.computer.batch``: one result per step that ran."""

    results: list[dict[str, Any]]
    # Index of the step that failed, when one did.
    failed_at: int | None = None
    error: ComputerBatchError | None = None
