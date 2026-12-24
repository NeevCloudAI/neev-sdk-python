# API inventory

The complete reference for the public `neevai` package: every method's parameters,
type fields, errors and a symbol index. For a task-oriented overview, see the
[API reference](api-reference.md); to get set up, see [Getting started](getting-started.md).

## Table of contents

- [Top-level exports](#top-level-exports)
- [Client](#client)
- [Sandboxes resource](#sandboxes-resource)
  - [create](#clientsandboxescreateparams-org_idnone-project_idnone--allow_internetnone-allow_egressnone-labelsnone)
  - [list](#clientsandboxeslistpagenone-limitnone-namenone-statusnone-sandbox_idnone-org_idnone-project_idnone--labelsnone)
  - [get](#clientsandboxesgetid-org_idnone-project_idnone)
  - [update](#clientsandboxesupdateid-params-org_idnone-project_idnone--allow_internetnone-allow_egressnone)
  - [pause](#clientsandboxespauseid--org_idnone-project_idnone)
  - [resume](#clientsandboxesresumeid-org_idnone-project_idnone)
  - [keepalive](#clientsandboxeskeepaliveid-org_idnone-project_idnone)
  - [update_timeout](#clientsandboxesupdate_timeoutid-params-org_idnone-project_idnone)
  - [delete](#clientsandboxesdeleteid-org_idnone-project_idnone)
  - [metrics](#clientsandboxesmetricsid-from_none-tonone-stepnone-org_idnone-project_idnone)
  - [create_snapshot](#clientsandboxescreate_snapshotid-paramsnone-org_idnone-project_idnone)
  - [list_snapshots](#clientsandboxeslist_snapshotsid-pagenone-limitnone-org_idnone-project_idnone)
  - [get_snapshot](#clientsandboxesget_snapshotsnapshot_id-org_idnone-project_idnone)
  - [wait_for_snapshot](#clientsandboxeswait_for_snapshotsnapshot_id-timeout_ms300000-poll_interval_ms2000-org_idnone-project_idnone)
  - [delete_snapshot](#clientsandboxesdelete_snapshotsnapshot_id-org_idnone-project_idnone)
  - [rollback](#clientsandboxesrollbackid-snapshot_id-org_idnone-project_idnone)
  - [fork](#clientsandboxesforkid-name-org_idnone-project_idnone)
- [Agents resource](#agents-resource)
- [Agent templates resource](#agent-templates-resource)
- [Templates resource](#templates-resource)
- [Agent handle](#agent-handle)
- [Sandbox handle](#sandbox-handle)
- [Exec and streaming](#exec-and-streaming)
- [Files API](#files-api)
- [Processes API](#processes-api)
- [Runtime connection](#runtime-connection)
- [Agent tools](#agent-tools)
- [Raw client](#raw-client)
- [Types reference](#types-reference)
- [Errors](#errors)
- [Pagination types](#pagination-types)
- [Sync/async parity](#syncasync-parity)
- [Symbol index by module](#symbol-index-by-module)
- [Contract notes](#contract-notes)


## Top-level exports

Everything in `neevai.__all__`:

| Symbol | Kind | Module |
| ------ | ---- | ------ |
| `NeevAI` | class | `client.py` |
| `AsyncNeevAI` | class | `client.py` |
| `RawClient` | class | `transport/lifecycle.py` |
| `AsyncRawClient` | class | `transport/lifecycle.py` |
| `Sandbox` | class | `handles/sandbox.py` |
| `AsyncSandbox` | class | `handles/sandbox.py` |
| `Agent` | class | `handles/agent.py` |
| `AsyncAgent` | class | `handles/agent.py` |
| `AgentPage` / `AsyncAgentPage` | dataclass | `resources/agents.py` |
| `ListAgentsParams` | dataclass | `resources/agents.py` |
| `AgentTemplatePage` / `AsyncAgentTemplatePage` | dataclass | `resources/agent_templates.py` |
| `ListAgentTemplatesParams` | dataclass | `resources/agent_templates.py` |
| `AgentData` | model | `types.py` |
| `AgentLastCrash` | model | generated |
| `AgentStatus` | enum | generated |
| `CreateAgentParams` | model alias | generated → `CreateAgentRequest` |
| `UpdateAgentParams` | model alias | generated → `UpdateAgentRequest` |
| `AgentListResponse` | model | `types.py` |
| `AgentTemplate` | model | generated |
| `AgentTemplateListResponse` | model | generated |
| `SandboxLastCrash` | model | generated |
| `SandboxConnection` | class | `runtime/connection.py` |
| `AsyncSandboxConnection` | class | `runtime/connection.py` |
| `SandboxFiles` | class | `runtime/connection.py` |
| `AsyncSandboxFiles` | class | `runtime/connection.py` |
| `SandboxProcesses` | class | `runtime/processes.py` |
| `AsyncSandboxProcesses` | class | `runtime/processes.py` |
| `Process` | class | `runtime/processes.py` |
| `AsyncProcess` | class | `runtime/processes.py` |
| `Signal` | class | `types.py` |
| `ProcessStatus` | model | `types.py` |
| `ProcessInfo` | model | `types.py` |
| `ProcessLogsPage` | model | `types.py` |
| `Scope` | dataclass | `types.py` |
| `Snapshot` | model | generated |
| `SnapshotStatus` | enum | generated |
| `SnapshotTrigger` | enum | generated (`manual`, `memory_pressure`) |
| `CreateSnapshotParams` | model | `types.py` |
| `SnapshotListResponse` | model | generated |
| `AuditTrail` | model alias | generated → `AuditTrailResponse` |
| `AuditEvent` / `AuditActor` / `AuditActorUser` / `AuditAPI` / `AuditResource` / `AuditProcess` / `AuditFile` / `AuditDstEndpoint` / `AuditDevice` | model | generated |
| `SandboxEgressRule` | model | generated |
| `SandboxEgressRules` | model | generated |
| `NeevAIError`, `APIConnectionError`, `APITimeoutError`, `APIError`, `BadRequestError`, `AuthenticationError`, `PermissionDeniedError`, `NotFoundError`, `ConflictError`, `PreconditionFailedError`, `TooEarlyError`, `RateLimitError`, `DeadlineExceededError`, `InternalServerError`, `ServiceUnavailableError` | exceptions | `errors.py` |

Types exported from `neevai.types.__all__`:

| Symbol | Kind | Source |
| ------ | ---- | ------ |
| `CreateSandboxParams` | model alias | `generated/aiagent.py` → `CreateSandboxRequest` |
| `EnvVar` | model | generated |
| `SandboxData` | model | `types.py` subclass of generated `Sandbox` with `phase: str` |
| `SandboxLastCrash` | model | generated |
| `AgentLastCrash` | model | generated |
| `SandboxListResponse` | model | `types.py` (`items: list[SandboxData]`) |
| `SandboxTemplate` | model | generated |
| `SandboxTemplateListResponse` | model | generated |
| `SandboxMetricsResponse` | model | generated |
| `MetricSeries` | model | generated |
| `SandboxPhase` | type alias | `Literal["Pending", "Ready", "NotReady", "Unknown", "Paused", "Pausing", "Resuming"]` (SDK; spec enum omits transitional values) |
| `SandboxPhaseEnum` | enum | generated → `SandboxPhase` |
| `Scope` | dataclass | `types.py` |
| `FileEntry` | model | `types.py` |
| `ExecResult` | model | `types.py` |
| `ExecStreamEvent` | type alias | union of stream TypedDicts |
| `StdoutStreamEvent` | TypedDict | `types.py` |
| `StderrStreamEvent` | TypedDict | `types.py` |
| `ExitStreamEvent` | TypedDict | `types.py` |
| `ProcessState` | type alias | `Literal["running", "exited"]` |
| `ProcessStatus` | model | `types.py` |
| `ProcessInfo` | model | `types.py` |
| `ProcessLogEntry` | model | `types.py` |
| `ProcessLogsPage` | model | `types.py` |
| `ProcessLogEvent` | type alias | same union as `ExecStreamEvent` |
| `Signal` | class | `types.py` |
| `AgentData` | model | `types.py` subclass of generated `Agent` with `status: str` |
| `AgentListResponse` | model | `types.py` (`items: list[AgentData]`) |
| `AgentStatus` | enum | generated |
| `AgentTemplate` / `AgentTemplateListResponse` | model | generated |
| `CreateAgentParams` | model alias | generated → `CreateAgentRequest` |
| `UpdateAgentParams` | model alias | generated → `UpdateAgentRequest` |
| `UpdateSandboxParams` | model alias | generated → `UpdateSandboxRequest` |
| `UpdateSandboxTimeoutParams` | model alias | generated → `UpdateSandboxTimeoutRequest` |
| `PauseSandboxParams` | model alias | generated → `PauseSandboxRequest` |
| `SandboxResources` | model | generated |
| `SandboxEgressConfig` | model | generated |
| `SandboxEgressRule` | model | generated (`host`, `ports`, `protocol`) |
| `SandboxEgressRules` | model | generated (`allow: list[SandboxEgressRule]`) |
| `SandboxLifecycle` | model | generated |
| `OnIdleAction` | enum | generated |
| `SandboxPort` | model | generated (`port`, `slug`, `preview_url`) |
| `AuditTrail` | model alias | generated → `AuditTrailResponse` |
| `AuditEvent` / `AuditActor` / `AuditActorUser` / `AuditAPI` / `AuditResource` / `AuditProcess` / `AuditFile` / `AuditDstEndpoint` / `AuditDevice` | model | generated |
| `Snapshot` / `SnapshotListResponse` / `SnapshotStatus` | model / model / enum | generated |
| `CreateSnapshotParams` | model | `types.py` |
| `CreateSnapshotRequest` / `ForkSandboxRequest` / `RestoreSandboxRequest` | model | generated |
| `WatchEvent` | model | `types.py` |


## Client

### `NeevAI(...)`

Synchronous platform client. Exposes three resource namespaces:

- `client.sandboxes` — CRUD and metrics for sandboxes in a project
- `client.agents` — CRUD and lifecycle for agents in a project
- `client.agent_templates` — read-only agent template catalogue (global)
- `client.templates` — read-only sandbox template catalogue
- `client.raw` — untyped API escape hatch

**Parameters:**

| Name | Type | Default | Description |
| ---- | ---- | ------- | ----------- |
| `api_key` | `str \| None` | `NEEV_API_KEY` | Bearer token |
| `org_id` | `str \| None` | `NEEV_ORG_ID` | Default org scope |
| `project_id` | `str \| None` | `NEEV_PROJECT_ID` | Default project scope |
| `timeout_ms` | `int` | `60000` | Per-request timeout |
| `max_retries` | `int` | `2` | Retries on network / 429 / 5xx |
| `client` | `httpx.Client \| None` | new client | Inject custom HTTP client |

**Raises:** `NeevAIError` if `api_key` is missing.

Use as a context manager to ensure the HTTP transport is closed:

```python
with NeevAI(api_key="...", org_id="...", project_id="...") as client:
    sandbox = client.sandboxes.create({...})
```

### `NeevAI.close()`

Closes the underlying HTTP transport. Called automatically when exiting a `with`
block.

### `AsyncNeevAI(...)` / `AsyncNeevAI.aclose()`

Async variant with identical constructor parameters and resource layout. Use
`async with AsyncNeevAI() as client:` and `await client.aclose()` when not using a
context manager.


## Sandboxes resource

Access via `client.sandboxes` (`Sandboxes`) or `await client.sandboxes` on
`AsyncNeevAI` (`AsyncSandboxes`). Unless noted, async variants use `await` with
identical parameters; return types use `AsyncSandbox` / `AsyncSandboxPage` instead
of their sync counterparts.

All sandbox resource methods require a resolved org/project scope. Missing scope
raises `NeevAIError` before any HTTP request is sent.

### `client.sandboxes.create(params, org_id=None, project_id=None, *, allow_internet=None, allow_egress=None, labels=None)`

Creates a new sandbox in the resolved project context.

**Parameters:**

| Name | Type | Description |
| ---- | ---- | ----------- |
| `params` | `CreateSandboxParams \| Mapping[str, Any]` | Create body |
| `org_id` | `str \| None` | Override org (else client default) |
| `project_id` | `str \| None` | Override project (else client default) |
| `allow_internet` | `bool \| None` | Convenience: open all egress (`0.0.0.0/0` + `::/0`). Egress is deny-all by default. |
| `allow_egress` | `list[str] \| None` | Convenience: allow egress to specific hosts (FQDN or CIDR). |
| `labels` | `Mapping[str, str] \| None` | Key-value labels to find the sandbox by later. At most 16; keys 1-63 lowercase letters, digits, `.`, `_` or `-`, starting and ending with a letter or digit; values up to 63 letters, digits, `.`, `_` or `-`. More than 16 labels or a value over 63 characters raises `ResponseValidationError` before the request; a wrong key or value format is rejected by the server with `BadRequestError`. Setting `labels` both here and in `params` raises `NeevAIError`. |

`allow_internet` / `allow_egress` translate into the `egress` policy; an explicit `egress`
in `params` takes precedence over both.

Notable `params` fields (see `CreateSandboxParams`):

- **Image source** — set exactly one of `sandbox_template_id` (catalogue) or `image`
  (BYOI: a public OCI reference with an explicit tag or digest), optionally with
  `command`. See [`byoi_create.py`](../examples/byoi_create.py).
- **`lifecycle`** — idle/lifetime windows applied at create time
  (`idle_timeout_seconds`, `max_lifetime_seconds`, `paused_retention_seconds`,
  `on_idle`). Omit it entirely and the account defaults apply — the request body then
  carries no `lifecycle` key at all. See
  [`sandbox_lifecycle_windows.py`](../examples/sandbox_lifecycle_windows.py).

**Returns:** `Sandbox` handle with initial API state (`phase` is typically
`Pending` immediately after create).

**Raises:** `NeevAIError` (missing scope), `BadRequestError`,
`AuthenticationError`, `PermissionDeniedError`, `ConflictError`, `RateLimitError`,
`InternalServerError`, etc.

```python
sandbox = client.sandboxes.create({
    "name": "my-agent",
    "sandbox_template_id": "tmpl-abc123",
    "env": [{"name": "LOG_LEVEL", "value": "debug"}],
}, labels={"team": "payments"})
sandbox.wait_until_ready()

# Or provision from a snapshot:
restored = client.sandboxes.create({
    "name": "restored-agent",
    "sandbox_template_id": "tmpl-abc123",
    "restore": str(snap.id),
})
```

**Async:** `sandbox = await client.sandboxes.create(...)`

**Examples:** [`sandbox_lifecycle.py`](../examples/sandbox_lifecycle.py),
[`snapshot_fork_restore.py`](../examples/snapshot_fork_restore.py) (`restore`)

### `client.sandboxes.list(page=None, limit=None, name=None, status=None, sandbox_id=None, org_id=None, project_id=None, *, labels=None)`

Lists sandboxes with server-side pagination and optional filters. The filters
combine with AND: `name` is a case-insensitive substring match on the sandbox
name, `status` is an exact lifecycle-phase match (a `SandboxPhase`), and
`sandbox_id` narrows to a single sandbox. `labels` keeps only sandboxes carrying every
given key-value pair; it is sent as one repeated `label=key=value` query parameter per
label, at most 16. Each is omitted when unset.

**Raises:** `BadRequestError` if a label filter is malformed.

**Returns:** `SandboxPage` with fields `items`, `total`, `page`, `limit`. Each item
is a `Sandbox` handle bound to the client.

```python
page = client.sandboxes.list(page=1, limit=20)
for sb in page.items:
    print(sb.id, sb.name, sb.phase)
print(f"Showing {len(page.items)} of {page.total}")

# Filter by name substring and lifecycle phase.
paused_web = client.sandboxes.list(name="web", status="Paused")

# Only sandboxes carrying every given label.
payments = client.sandboxes.list(labels={"team": "payments", "env": "staging"})
```

**Example:** [`sandbox_lifecycle_controller.py`](../examples/sandbox_lifecycle_controller.py)

### `client.sandboxes.get(id, org_id=None, project_id=None)`

Fetches a single sandbox by its UUID or its name. Names are unique within a
project, so either identifies one sandbox.

**Returns:** `Sandbox` handle.

**Raises:** `NotFoundError` if the sandbox does not exist.

```python
sandbox = client.sandboxes.get("550e8400-e29b-41d4-a716-446655440000")
print(sandbox.phase, sandbox.connect_url)
```

### `client.sandboxes.update(id, params, org_id=None, project_id=None, *, allow_internet=None, allow_egress=None)`

Updates a running sandbox in place. Carries `resources` and/or `egress` in a
single `PATCH`:

- `resources` (cpu/memory) are resized on the running sandbox with no restart;
  the sandbox keeps its ID, name, and preview URLs. `disk_gb` is **not**
  resizable in place — the server rejects a change and the SDK surfaces that
  error unchanged (it is not dropped client-side).
- `egress` replaces the policy in full and takes effect for new connections
  with no restart. `allow_internet` / `allow_egress` are the same convenience
  as `create`; an explicit `egress` in `params` takes precedence.
- `egress_add` / `egress_remove` (`SandboxEgressRules`, `{"allow": [...]}`) edit the
  existing allow-list in place, leaving other rules untouched. Removals apply first,
  so one call can swap a host. Adding a host already allowed replaces its ports and
  protocol. Rejected while the policy is `deny_all`.
- `execution_trace` — `False` stops recording every program the sandbox runs (and its
  connections) in the audit trail; `True` turns it back on. On by default, takes effect
  with no restart, and the change is written to your organization's audit log.

**Returns:** Updated `Sandbox` handle.

**Raises:** `NeevAIError` before any request if the body is empty (naming every
accepted field), or if `egress` (or the `allow_internet` / `allow_egress`
convenience) is combined with `egress_add` / `egress_remove`.

```python
# Resize, then re-scope egress (two calls, or combine both in one):
client.sandboxes.update(sandbox.id, {"resources": {"cpu": 2, "memory_gb": 4}})
client.sandboxes.update(sandbox.id, {}, allow_egress=["api.github.com"])
client.sandboxes.update(sandbox.id, {"execution_trace": False})
```

**Async:** `updated = await client.sandboxes.update(...)`

**Example:** [`sandbox_update.py`](../examples/sandbox_update.py)

### `client.sandboxes.pause(id, *, org_id=None, project_id=None)`

Stops the sandbox while keeping its state. Lifecycle phase becomes `Paused`. Pause always
snapshots the sandbox's full state (process memory + filesystem) before shutting
down, so a resume restores exactly where it left off. The request body is empty:
`preserve_memory` was dropped from `PauseSandboxRequest` and the kwarg is gone
with it, so there is no opt-out and no volume-only pause.

**Returns:** Updated `Sandbox` handle (not `None`).

```python
paused = client.sandboxes.pause(sandbox.id)
assert paused.phase == "Paused"
```

A paused sandbox will not become `Ready` until `resume()` is called. Calling
`wait_until_ready()` on a paused handle raises `NeevAIError`.

### `client.sandboxes.resume(id, org_id=None, project_id=None)`

Starts a paused sandbox again, moving it toward `Ready`.

**Returns:** Updated `Sandbox` handle (not `None`).

```python
resumed = client.sandboxes.resume(sandbox.id)
resumed.wait_until_ready()
```

**Examples:** [`sandbox_lifecycle.py`](../examples/sandbox_lifecycle.py),
[`sandbox_lifecycle_controller.py`](../examples/sandbox_lifecycle_controller.py)

### `client.sandboxes.keepalive(id, org_id=None, project_id=None)`

Resets the sandbox's idle timer so a busy sandbox stays running without an open
connection. Call it periodically while work is in progress (e.g. once per agent turn).

**Returns:** Updated `Sandbox` handle.

```python
client.sandboxes.keepalive(sandbox.id)
```

**Example:** [`sandbox_lifecycle_windows.py`](../examples/sandbox_lifecycle_windows.py)

### `client.sandboxes.update_timeout(id, params, org_id=None, project_id=None)`

Changes a sandbox's idle/lifetime windows. `params` is an
`UpdateSandboxTimeoutParams` (or mapping) with any of `idle_timeout_seconds`,
`max_lifetime_seconds`, `paused_retention_seconds`, `on_idle`. Only the windows you
pass change; omit a field to leave it unchanged. Send `0` to turn a window off (so
no limit applies). An `on_idle` outside `pause`/`delete` is rejected
before the request is sent.

**Returns:** Updated `Sandbox` handle.

```python
# Raise the idle window and turn off the lifetime cap in one call:
client.sandboxes.update_timeout(
    sandbox.id, {"idle_timeout_seconds": 300, "max_lifetime_seconds": 0}
)
```

**Async:** `await client.sandboxes.update_timeout(...)`

**Example:** [`sandbox_lifecycle_windows.py`](../examples/sandbox_lifecycle_windows.py)

### `client.sandboxes.delete(id, org_id=None, project_id=None)`

Permanently deletes a sandbox. Returns `None`.

```python
client.sandboxes.delete(sandbox.id)
# or via handle:
sandbox.delete()
```

### `client.sandboxes.metrics(id, from_=None, to=None, step=None, org_id=None, project_id=None)`

Queries live health metrics for a sandbox over a time range.

**Returns:** `SandboxMetricsResponse` with `series: list[MetricSeries]`.

```python
metrics = client.sandboxes.metrics(
    sandbox.id,
    from_="2026-06-01T00:00:00Z",
    to="2026-06-01T01:00:00Z",
    step="1m",
)
for series in metrics.series:
    print(series.metric, series.unit, len(series.points))
```

**Example:** [`sandbox_metrics.py`](../examples/sandbox_metrics.py)

### `client.sandboxes.audit(id, *, from_=None, to=None, cursor=None, limit=None, operation=None, status=None, actor_type=None, actor_uid=None, credential_uid=None, org_id=None, project_id=None)`

Reads one page of the sandbox's audit trail, newest first, as OCSF 1.9.0 events: calls
made to the sandbox (API Activity, 6003), programs that ran in it (Process Activity,
1007) and connections they opened (Network Activity, 4001). Only the program name is
recorded, never its arguments; the environment and input typed at a hidden password
prompt are never recorded.

`from_` / `to` (RFC3339) default to the last 24 hours. `limit` is clamped server-side.
The response's `window_truncated` is `True` when `from_` reaches past the
`retention_days` of trail kept.

Filters, all optional:

- `operation` — one call name or a list, such as `"exec"` or `["exec", "pty_command"]`.
  Leaves out programs and connections.
- `status` — `"success"` or `"failure"`; applies to every class.
- `actor_type` — `"user"`, `"api_key"`, `"system"`, or a list of them. Calls only.
- `actor_uid` — a user id or an API key id. Calls only.
- `credential_uid` — only calls made with this API key. Calls only.

**Returns:** `AuditTrail` (`from_`, `to`, `retention_days`, `window_truncated`,
`next_cursor`, `data: list[AuditEvent]`). See [`AuditTrail` / `AuditEvent`](#audittrail--auditevent).

```python
trail = sandbox.audit(limit=50)
while True:
    for e in trail.data:
        proc = e.process or e.actor.process
        what = e.api.operation if e.api else (proc.name if proc else None)
        print(e.time, e.type_name, what, e.status)
    if not trail.next_cursor:
        break
    trail = sandbox.audit(limit=50, cursor=trail.next_cursor)
```

**Example:** [`audit_trail.py`](../examples/audit_trail.py)

### `client.sandboxes.create_snapshot(id, params=None, org_id=None, project_id=None)`

Creates a snapshot of a sandbox's full state: its files and the memory of its running
processes. Returns immediately with `status=Pending`; call `wait_for_snapshot` before
restoring.

**Parameters:**

| Name | Type | Description |
| ---- | ---- | ----------- |
| `id` | `str` | Sandbox UUID to snapshot |
| `params` | `CreateSnapshotParams \| Mapping[str, Any] \| None` | Optional `name`, `retain_for` (TTL duration) |
| `org_id` / `project_id` | `str \| None` | Override client scope |

**Returns:** `Snapshot` with `status` typically `Pending`.

```python
pending = client.sandboxes.create_snapshot(sandbox.id, {"name": "demo-snap"})
# or via handle:
pending = sandbox.snapshot({"name": "demo-snap"})
```

**Async:** `pending = await client.sandboxes.create_snapshot(...)`

**Example:** [`snapshot_fork_restore.py`](../examples/snapshot_fork_restore.py)

### `client.sandboxes.list_snapshots(id, page=None, limit=None, org_id=None, project_id=None)`

Lists snapshots captured from a sandbox.

**Returns:** `list[Snapshot]` (pagination items unwrapped).

```python
snaps = client.sandboxes.list_snapshots(sandbox.id)
# or via handle:
snaps = sandbox.snapshots()
```

**Async:** `snaps = await client.sandboxes.list_snapshots(...)`

### `client.sandboxes.get_snapshot(snapshot_id, org_id=None, project_id=None)`

Fetches snapshot metadata by project-scoped snapshot ID. Use to poll snapshot
status after `create_snapshot`.

**Returns:** `Snapshot`.

**Raises:** `NotFoundError` if the snapshot does not exist.

```python
current = client.sandboxes.get_snapshot(str(pending.id))
if current.status == SnapshotStatus.Ready:
    ...
```

**Async:** `current = await client.sandboxes.get_snapshot(...)`

**Example:** [`snapshot_fork_restore.py`](../examples/snapshot_fork_restore.py)

### `client.sandboxes.wait_for_snapshot(snapshot_id, timeout_ms=300000, poll_interval_ms=2000, org_id=None, project_id=None)`

Polls a snapshot until it is `Ready` and returns it.

| Parameter | Default | Meaning |
| --- | --- | --- |
| `timeout_ms` | `300000` | How long to wait for `Ready` |
| `poll_interval_ms` | `2000` | Delay between status checks |

**Returns:** the `Ready` `Snapshot`.

**Raises:** `NeevAIError` if the snapshot `Failed` (the message carries its reason), if it
is not `Ready` within `timeout_ms`, or if a timing is not a positive number.

```python
snap = client.sandboxes.wait_for_snapshot(str(pending.id))
```

**Async:** `snap = await client.sandboxes.wait_for_snapshot(...)`

### `client.sandboxes.delete_snapshot(snapshot_id, org_id=None, project_id=None)`

Permanently deletes a snapshot. Returns `None`.

```python
client.sandboxes.delete_snapshot(str(snap.id))
```

**Async:** `await client.sandboxes.delete_snapshot(...)`

**Example:** [`snapshot_fork_restore.py`](../examples/snapshot_fork_restore.py)

### `client.sandboxes.rollback(id, snapshot_id, org_id=None, project_id=None)`

Rolls a sandbox back **in place** to a previous snapshot. Overwrites the sandbox's
filesystem with the snapshot contents.

**Returns:** Updated `Sandbox` handle.

**Note:** Prefer creating a new sandbox with `restore` in create params to recover
into a new sandbox — see [`snapshot_fork_restore.py`](../examples/snapshot_fork_restore.py).
In-place rollback can come back with an empty workspace.

```python
rolled_back = client.sandboxes.rollback(sandbox.id, str(snap.id))
# or via handle (updates state in place, invalidates runtime connection):
sandbox.rollback(str(snap.id))
```

**Async:** `rolled_back = await client.sandboxes.rollback(...)`

### `client.sandboxes.fork(id, name, org_id=None, project_id=None)`

Forks a sandbox into a **new** sandbox seeded from its current filesystem state.

**Returns:** New `Sandbox` handle for the fork.

```python
fork = client.sandboxes.fork(sandbox.id, "fork-name")
# or via handle:
fork = sandbox.fork("fork-name")
```

**Async:** `fork = await client.sandboxes.fork(...)`

**Example:** [`snapshot_fork_restore.py`](../examples/snapshot_fork_restore.py)

### Restore via `restore` on create

To recover without mutating the original sandbox, pass `restore` when
creating a new sandbox:

```python
restored = client.sandboxes.create({
    "name": "restored-from-snap",
    "sandbox_template_id": template_id,
    "restore": str(snap.id),
})
restored.wait_until_ready()
```

**Example:** [`snapshot_fork_restore.py`](../examples/snapshot_fork_restore.py)


### `client.sandboxes.create_handoff(id, message, timeout_seconds=None, ...)` / `get_handoff(id, handoff_id, ...)` / `wait_for_handoff(id, handoff_id, timeout_ms=None, ...)` / `cancel_handoff(id, handoff_id, ...)`

Hands a sandbox's desktop to a person. `create_handoff` returns a `Handoff` with its `url`,
the only time the link is returned. `wait_for_handoff` returns once `released` is `True`, or
with it still `False` once `timeout_ms` passes. `Handoff` has `id`, `status`
(`HandoffStatus`: `active`, `done`, `cancelled` or `expired`), `message`, `expires_at`,
`created_at`, `ended_at` and `released`. A second handoff raises `ConflictError` with code `handoff_active`, and a computer call while
a person has control raises `ConflictError`. On the handle:
`sandbox.handoff(message, timeout_seconds=None)`, `get_handoff`, `wait_for_handoff` and
`cancel_handoff`.

## Agents resource

Access via `client.agents` (`Agents`). Requires org/project scope.

### `client.agents.create(params, org_id=None, project_id=None, *, allow_internet=None, allow_egress=None)`

**Params:** `CreateAgentParams` or dict. Required: `name`, `agent_template` (template
**name**, e.g. `"claude-code"`). Optional: `region`, `config`, `env`, `resources`, `egress`,
`idle_timeout_seconds` (omit for the account default, `0` for no idle limit).

**Egress convenience:** `allow_internet=True` opens all egress (`0.0.0.0/0` + `::/0`);
`allow_egress=[...]` allows specific hosts (FQDN or CIDR). The agent starts with its
template's egress rules, and these replace them; an explicit `egress` in `params` takes
precedence over both. To add a host and keep the template's rules, create the agent first
and then call `update` with `egress_add`.

**Returns:** `Agent` handle with `status` typically `Provisioning`.

```python
agent = client.agents.create({
    "name": "my-agent",
    "agent_template": "claude-code",
}, allow_internet=True)
```

**Example:** [`create_agent.py`](../examples/create_agent.py)

### `client.agents.list(page=None, limit=None, org_id=None, project_id=None)`

**Returns:** `AgentPage` with `items: list[Agent]`. Omits `page`/`limit` from query when unset.

### `client.agents.get(id, org_id=None, project_id=None)`

Accepts the agent's UUID or its name. **Returns:** `Agent`. **Raises:** `NotFoundError` if unknown.

### `client.agents.update(id, params, org_id=None, project_id=None, *, allow_internet=None, allow_egress=None)`

In-place update of `resources` (cpu/memory), `egress` (full replacement),
`egress_add` / `egress_remove` (edit the allow-list in place, same rules as
`sandboxes.update`), and `idle_timeout_seconds` (`0` removes the idle limit).
**Empty update guard:** passing `{}` raises `NeevAIError` locally — no HTTP call.
Combining `egress` (or the convenience flags) with `egress_add` / `egress_remove`
is also rejected locally.

```python
agent = client.agents.update(agent.id, {"resources": {"cpu": 2, "memory_gb": 4}})
```

### `client.agents.pause(id, ...)` / `client.agents.resume(id, ...)` / `client.agents.delete(id, ...)`

Pause and resume return updated `Agent` handles. Delete returns `None` (HTTP 204).

### `client.agents.keepalive(id, ...)` / `client.agents.rollback(id, snapshot_id, ...)`

`keepalive` resets the agent's idle timer; call it periodically while work is in
progress. `rollback` rolls the agent's backing sandbox back in place to a snapshot from
the same project. Both return the updated `Agent`.

### `client.agents.create_snapshot(id, params=None, ...)` / `client.agents.list_snapshots(id, page=None, limit=None, ...)`

Snapshot the sandbox backing an agent, and list those snapshots. Same params and
`Snapshot` shape as `client.sandboxes.create_snapshot` / `.list_snapshots`; the
snapshot starts `Pending`. Wait on it with `client.sandboxes.wait_for_snapshot`, or
use `agent.snapshot(wait_until_ready=True)`.

### `client.agents.fork(id, name, ...)`

Forks an agent into a new agent with the source's template and configuration and its
own gateway token. Returns the new `Agent`, which is `Provisioning` until it is ready;
call `wait_until_ready()` on it before use. The source agent keeps running.

```python
forked = client.agents.fork(agent.id, "web-fork")
forked.wait_until_ready()
```

A paused or still-provisioning agent raises `ConflictError` (409) or
`TooEarlyError` (425).

### `client.agents.restore(id, snapshot_id, name, ...)`

Creates a new agent from one of this agent's Ready snapshots, with the snapshot's files and
memory and the source's template and configuration. Returns the new `Agent`, which is
`Provisioning` until it is ready. The source agent is not changed. Also on the handle as
`agent.restore(snapshot_id, name)`.

```python
restored = client.agents.restore(agent.id, snap.id, "web-restored")
restored.wait_until_ready()
```

### Agent preview ports

`client.agents.expose_port(id, port, org_id=None, project_id=None, *, slug=None)`,
`list_ports(id, org_id=None, project_id=None)`, `revoke_port(id, port, org_id=None,
project_id=None)`, and `get_port_url(id, port, wait_until_ready=True, timeout_ms=60000,
poll_interval_ms=2000, org_id=None, project_id=None, *, slug=None)` behave exactly like
the sandbox preview ports below.

```python
port = client.agents.expose_port(agent.id, 3000)
print(port.slug, port.preview_url)
client.agents.revoke_port(agent.id, 3000)
```

### `client.agents.audit(id, *, from_=None, to=None, cursor=None, limit=None, operation=None, ...)`

The agent's audit trail, with the same events, filters and recording rules as
`sandboxes.audit`.

**Example:** [`agent_ports_audit.py`](../examples/agent_ports_audit.py)


## Agent templates resource

Access via `client.agent_templates`. Read-only catalogue with **no** org/project scope.
Paths: `/api/v1beta1/agent-templates`.

### `client.agent_templates.list(page=None, limit=None)`

**Returns:** `AgentTemplatePage`. Omits `page`/`limit` from query when unset.

### `client.agent_templates.get(template_id)`

**Returns:** `AgentTemplate`. **Raises:** `NotFoundError` if unknown.

**Example:** [`create_agent.py`](../examples/create_agent.py)


## Templates resource

Access via `client.templates`. Read-only catalogue with no org/project scope. The catalogue
changes over time, so list it rather than hard-coding template ids; `sb-ubuntu-26-04-dev`
(with `bash`, `python3` and `node`) is the one the examples use.

### `client.templates.list(page=None, limit=None)`

**Returns:** `TemplatePage` with `items: list[SandboxTemplate]`.

```python
page = client.templates.list(limit=10)
for tmpl in page.items:
    print(tmpl.id, tmpl.name, tmpl.category, tmpl.status)
```

**Example:** [`templates_list.py`](../examples/templates_list.py)

### `client.templates.get(template_id)`

**Returns:** `SandboxTemplate`.

**Raises:** `NotFoundError` if the template id is unknown.

```python
tmpl = client.templates.get("tmpl-abc123")
print(tmpl.description)
```


## Agent handle

Returned by `client.agents.create()`, `get()`, and `list().items`. Holds mutable
in-memory state mirroring the last API response.

### Properties

| Property | Type | Description |
| -------- | ---- | ----------- |
| `id` | `str` | Agent UUID |
| `name` | `str` | DNS-1123 label |
| `status` | `str` | `Provisioning`, `Ready`, `Paused`, `Failed`, `Deleting`, or future values |
| `sandbox_id` | `str` | Backing sandbox UUID |
| `agent_template_id` | `str` | Catalogue template id (e.g. `ag-claude-code`) |
| `config` | `dict \| None` | Effective merged configuration |
| `last_crash` | `AgentLastCrash \| None` | Most recent unexpected stop; `storage_reset=True` means it restarted with an empty filesystem. `None` if it never crashed. Rolling back to a snapshot from before that stop restores the files and clears it. |
| `idle_timeout_seconds` | `int \| None` | Idle window; `0` = no idle limit, `None` = account default |
| `data` | `dict[str, Any]` | Full record snapshot |

### `agent.wait_until_ready(timeout_ms=120000, poll_interval_ms=2000, on_poll=None)`

Polls `refresh()` until `status == "Ready"`.

**Raises:**

- `NeevAIError` if `timeout_ms` or `poll_interval_ms` is not a positive finite number
- `NeevAIError` on timeout (includes agent id and last status)
- `NeevAIError` if status is `Failed`
- `NeevAIError` if status is `Paused` (call `resume()` first)

Does **not** fail fast on `Deleting` (matches TypeScript SDK).

### `agent.sandbox()`

Resolves the backing sandbox as a `Sandbox` handle via `Agents.get_sandbox()`.

### `agent.keepalive()` / `agent.rollback(snapshot_id)` / `agent.audit(...)`

Handle wrappers for `client.agents.keepalive` / `.rollback` / `.audit`; the first two
update the handle in place and return `self`.

### `agent.snapshot(params=None, *, wait_until_ready=False, timeout_ms=..., poll_interval_ms=...)` / `agent.snapshots()` / `agent.fork(name)`

Same as `sandbox.snapshot()` / `.snapshots()`, for the sandbox backing this agent.
`fork` returns a new `Agent` handle for the fork; this handle is unchanged.

### `agent.expose_port(port, *, slug=None)` / `agent.list_ports()` / `agent.revoke_port(port)` / `agent.get_url(port, ..., *, slug=None)`

Same signatures as the sandbox handle's preview-port methods.

### `agent.update(params)` / `agent.pause()` / `agent.resume()` / `agent.delete()`

Delegate to `client.agents` with scope threading. Empty `update({})` raises locally.

**Example:** [`create_agent.py`](../examples/create_agent.py)


## Sandbox handle

Returned by `create()`, `get()`, and `list().items`. Holds mutable in-memory state
mirroring the last API response. Call `refresh()` to sync from the server.

### Properties

| Property | Type | Description |
| -------- | ---- | ----------- |
| `id` | `str` | Sandbox identifier (UUID string) |
| `name` | `str` | Human-readable name |
| `phase` | `str` | OpenAPI steady states: `"Pending"`, `"Ready"`, `"NotReady"`, `"Unknown"`, `"Paused"`. API may also return transitional values (e.g. `"Pausing"`, `"Resuming"`) not in the spec enum; SDK accepts any phase string. |
| `connect_url` | `str \| None` | Regional runtime URL (available when ready) |
| `addressable` | `bool` | Whether the sandbox can be reached yet; briefly `False` after create (`True` when the API omits it) |
| `execution_trace` | `bool` | Whether every program the sandbox runs is recorded in its audit trail; `True` unless turned off |
| `labels` | `dict[str, str]` | Key-value labels the sandbox was created with; `{}` when it has none |
| `last_crash` | `SandboxLastCrash \| None` | Most recent unexpected stop; `storage_reset=True` means it restarted with an empty filesystem. `None` if it never crashed. Restoring from a snapshot taken before that stop brings the files back and clears it. |
| `data` | `dict[str, Any]` | Full record snapshot |

### `sandbox.refresh()`

Re-fetches the sandbox from the API and updates this handle in place.

**Returns:** `self`.

**Raises:** `NeevAIError` if the handle has no client context.

```python
sandbox.refresh()
print(sandbox.phase)
```

### `sandbox.update(params, *, allow_internet=None, allow_egress=None)`

Resizes this sandbox and/or re-scopes its egress in place, delegating to
`client.sandboxes.update` and updating handle state from the response. The
sandbox keeps its ID, name, and preview URLs and is not restarted, so the
cached runtime connection stays valid.

**Returns:** `self`.

```python
sandbox.update({"resources": {"cpu": 2, "memory_gb": 4}}, allow_egress=["api.github.com"])
```

**Example:** [`sandbox_update.py`](../examples/sandbox_update.py)

### `sandbox.wait_until_ready(timeout_ms=120000, poll_interval_ms=2000, on_poll=None)`

Polls `refresh()` until `phase == "Ready"` and `addressable` is `True`. A new sandbox
is briefly not addressable right after create; calls made in that window are refused,
so this wait covers it. Call it before sandbox runtime operations (`exec`, `files`,
`processes`): they do not wait on their own, and raise `NeevAIError` while the sandbox
has no `connect_url` yet. The connection is then opened on first use and reused.

**Raises:**

- `NeevAIError` on timeout (the message names the phase and whether the sandbox is
  addressable yet)
- `NeevAIError` if sandbox is `Paused` (call `resume()` first)

Optional `on_poll` callback receives the handle on each poll iteration — useful for
progress logging:

```python
def log_progress(sb: Sandbox) -> None:
    print(f"  polling… phase={sb.phase}")

sandbox.wait_until_ready(on_poll=log_progress)
```

### `sandbox.pause()` / `sandbox.resume()` / `sandbox.delete()`

Convenience wrappers that delegate to `client.sandboxes` and update handle state in
place (except `delete`, which removes the remote resource).

Both `pause()` and `resume()` return the updated `Sandbox` handle. Pause always
snapshots full state before shutdown; the `preserve_memory` kwarg was dropped
along with the field itself (`PauseSandboxRequest` carries no fields):

```python
sandbox = sandbox.pause()   # phase → Paused
sandbox = sandbox.resume()  # starts again, then wait for Ready
sandbox.wait_until_ready()
```

### `sandbox.keepalive()` / `sandbox.update_timeout(params)`

Handle wrappers that delegate to `client.sandboxes.keepalive` / `.update_timeout` and
update handle state in place, returning `self`. `keepalive()` resets the idle timer;
`update_timeout(params)` changes only the windows passed (send `0` to turn one off).

```python
# Hold a busy sandbox alive:
sandbox.keepalive()

# Raise the idle window, turn off the lifetime cap (0 = no limit):
sandbox.update_timeout({"idle_timeout_seconds": 300, "max_lifetime_seconds": 0})
```

**Async:** `await sandbox.keepalive()` / `await sandbox.update_timeout(...)`

### `sandbox.metrics(from_=None, to=None, step=None)`

Same as `client.sandboxes.metrics(self.id, ...)` using the handle's scope.

### Preview ports

Ports are private by default. Expose a port to reach it through a public,
credential-free preview URL.

- `sandbox.expose_port(port, *, slug=None)` → `SandboxPort` (`port`, `slug`,
  `preview_url`). The URL needs no credential — its slug is the only thing gating it,
  so treat it as a secret. Omit `slug` for a random, unguessable one. Exposing an
  already-exposed port returns the same URL, unless you pass a different `slug`
  (8 lowercase letters/digits): that replaces it and breaks the old URL, which is how
  you rotate a leaked one.
- `sandbox.list_ports()` → `list[SandboxPort]` currently exposed.
- `sandbox.revoke_port(port)` → `None`. Revoking a port that is not exposed is a no-op.
- `sandbox.get_url(port, wait_until_ready=True, timeout_ms=60000, poll_interval_ms=2000, *, slug=None)`
  → `str`. Exposes the port and returns its preview URL, polling until the URL is
  reachable. Pass `wait_until_ready=False` to return immediately. A successful wait
  means the URL is routable — the server behind the port must still be listening to
  answer a real request.

```python
url = sandbox.get_url(8080)
print(url)
sandbox.revoke_port(8080)
```

**Example:** [`preview_ports.py`](../examples/preview_ports.py)

### Interactive PTY — `sandbox.pty`

`sandbox.pty.create(program=None, args=None, cols=0, rows=0, id=None, on_data=None)`
opens a pseudo-terminal over a WebSocket and returns a `PtyHandle` (`AsyncPtyHandle`
on the async client). Pass `id=<handle.id>` to reattach to an earlier terminal
instead of starting a new one.

Handle:

- `on_data(chunk: bytes)` — called with each chunk of terminal output.
- `send_input(data: str | bytes)` — send keystrokes/bytes to stdin.
- `resize(cols, rows)` — tell the terminal its window changed size.
- `kill(signal="SIGTERM")` — signal the process group (SIGINT/SIGTERM/SIGHUP/SIGQUIT/SIGKILL).
- `wait()` — block until the session ends, returning the exit code.
- `disconnect()` — close the socket; the sandbox reaps the child.
- `id` — the terminal id, for reattaching later.

```python
pty = sandbox.pty.create(program="sh", cols=80, rows=24, on_data=lambda b: sys.stdout.buffer.write(b))
pty.send_input("echo hi\n")
pty.send_input("exit\n")
print(pty.wait())
```

Requires the `websockets` package (a dependency of the SDK).

**Example:** [`pty.py`](../examples/pty.py)

### SSH tunnel — `sandbox.ssh`

`sandbox.ssh(port=None, host="127.0.0.1")` binds a local loopback TCP listener and
forwards each connection to the sandbox's SSH endpoint over an authenticated
WebSocket, so any ssh client, `scp`/`rsync`, or IDE remote-dev reaches it with no
keys to manage and no public port. `port` of `None`/`0` picks a free ephemeral port.
Returns a running tunnel (`AsyncSshTunnel` on the async client). Host-side only: it
opens a local listener, so it is not available in the browser.

Tunnel:

- `host` / `port` — the loopback address the listener is bound to.
- `close()` — stop the listener and drop in-flight connections (idempotent; `await`
  it on the async tunnel). Also a context manager (`with sandbox.ssh() as tunnel:`,
  or `async with await sandbox.ssh() as tunnel:`).

```python
with sandbox.ssh() as tunnel:
    print(f"ssh -p {tunnel.port} neev@localhost")
    # point scp / rsync / ssh at 127.0.0.1:tunnel.port …
```

Requires the `websockets` package (a dependency of the SDK).

**Example:** [`ssh_tunnel.py`](../examples/ssh_tunnel.py)

### `sandbox.snapshot(params=None, *, wait_until_ready=False, timeout_ms=300000, poll_interval_ms=2000)` / `sandbox.snapshots()`

Convenience wrappers for `create_snapshot` and `list_snapshots` on this sandbox.
With `wait_until_ready=True`, `snapshot` waits as `wait_for_snapshot` does and returns
the `Ready` snapshot.

`snapshot` returns a `Snapshot` model (not a handle). `snapshots` returns `list[Snapshot]`.

```python
pending = sandbox.snapshot({"name": "demo-snap"})
ready = sandbox.snapshot({"name": "checkpoint"}, wait_until_ready=True)
all_snaps = sandbox.snapshots()
```

**Example:** [`snapshot_fork_restore.py`](../examples/snapshot_fork_restore.py)

### `sandbox.rollback(snapshot_id)` / `sandbox.fork(name)`

`rollback` delegates to `client.sandboxes.rollback`, updates handle state in place,
invalidates the cached runtime connection, and returns `self`. `fork` returns a
new `Sandbox` handle.

To recover into a new sandbox, prefer `client.sandboxes.create({..., "restore": ...})`
over in-place `rollback` — see
[`snapshot_fork_restore.py`](../examples/snapshot_fork_restore.py).

```python
# In-place rollback (mutates this sandbox):
sandbox.rollback(str(snap.id))

# Recommended restore — new sandbox from snapshot:
restored = client.sandboxes.create({
    "name": "restored",
    "sandbox_template_id": template_id,
    "restore": str(snap.id),
})

fork = sandbox.fork("fork-name")
```

**Example:** [`snapshot_fork_restore.py`](../examples/snapshot_fork_restore.py) (`fork`,
`restore` create)

### `sandbox.to_json()`

Returns the raw API record as a JSON-compatible `dict` suitable for
`json.dumps(sandbox.to_json())`.


## Exec and streaming

Sandbox runtime command execution requires the sandbox to be `Ready` with a populated
`connect_url`. Most callers use `sandbox.exec` / `sandbox.exec_stream` rather than
constructing `SandboxConnection` directly.

### `sandbox.exec(command, args=None, cwd=None, env=None, timeout_ms=None, stdin=None)`

Runs a command and buffers stdout/stderr until completion.

| Parameter | Description |
| --------- | ----------- |
| `command` | Shell string or argv list (`["ls", "-la"]`) |
| `args` | Extra argv when `command` is a string (mutually exclusive with list `command`) |
| `cwd` | Working directory (workspace-relative) |
| `env` | `dict[str, str]` merged into environment |
| `timeout_ms` | Command timeout. The request's read timeout is raised to `timeout_ms` + 30 s when that is longer than the client's, so a quiet long command is not cut off client-side. The network edge in front of the runtime still drops a response that stays silent for about 2 minutes (HTTP 524, or a dropped stream once output has started); run long quiet work with `sandbox.processes`. |
| `stdin` | Optional stdin text |

**Returns:** `ExecResult` with `stdout`, `stderr`, `exit_code`.

```python
# argv form (preferred)
result = sandbox.exec(["python3", "-c", "import sys; print(sys.version)"])

# string + args form
result = sandbox.exec("echo", args=["hello", "world"])

# with environment and working directory
result = sandbox.exec(
    ["sh", "-c", "echo $MY_VAR > out.txt && cat out.txt"],
    cwd="workspace",
    env={"MY_VAR": "test-value"},
    timeout_ms=30_000,
)

if result.exit_code != 0:
    print(f"Command failed: {result.stderr}")
else:
    print(result.stdout)
```

**Async:** `result = await sandbox.exec(...)`

**Example:** [`parallel_fanout.py`](../examples/parallel_fanout.py)

### `sandbox.exec_stream(...)`

Same parameters as `exec`. Yields `ExecStreamEvent` dicts as output arrives.

Event shapes:

| `type` | Fields |
| ------ | ------ |
| `"stdout"` | `data: str` |
| `"stderr"` | `data: str` |
| `"exit"` | `exit_code: int` |

```python
for event in sandbox.exec_stream(
    ["sh", "-c", "for i in 1 2 3; do echo line-$i; sleep 0.5; done"]
):
    if event["type"] == "stdout":
        print(event["data"], end="")
    elif event["type"] == "stderr":
        print(f"[stderr] {event['data']}", end="", file=sys.stderr)
    elif event["type"] == "exit":
        print(f"\nProcess exited with code {event['exit_code']}")
```

Sync: `for event in sandbox.exec_stream(...)`. Async:
`async for event in sandbox.exec_stream(...)`.

**Example:** [`streaming_exec.py`](../examples/streaming_exec.py)


## Files API

Access via the `sandbox.files` property (`SandboxFiles` / `AsyncSandboxFiles`).
Paths are relative to the workspace or absolute within it; a path outside the
workspace is refused by the sandbox.

### `sandbox.files.write(path, content, cwd=None)`

Writes string or bytes to a file. Content larger than 1 MiB — more than one request
carries — is sent with `upload` in chunks automatically.

**Returns:** `dict[str, int]` with key `bytes_written`.

```python
info = sandbox.files.write("src/main.py", 'print("hello")\n')
print(f"Wrote {info['bytes_written']} bytes")
```

### `sandbox.files.upload(path, data, *, chunk_size=None, cwd=None, on_progress=None)`

Uploads a file of any size in chunks over the [tus](https://tus.io) resumable-upload protocol. `data` is
`bytes`, `str` (UTF-8), or a seekable binary file object, read one chunk at a time
and never held whole in memory. `chunk_size` defaults to 1 MiB (the most one request
can carry) and may be 64 KiB to 1 MiB (`NeevAIError` otherwise). A chunk lost to a dropped connection, an offset
conflict, or a brief outage resumes from the last byte the sandbox received; after
five consecutive attempts without progress the upload fails. On any failure the
upload is discarded on the sandbox before the error is raised.
`on_progress(bytes_sent, total_bytes)` is called after each accepted chunk.

**Returns:** `dict[str, int]` with key `bytes_written`, like `write`.

### `sandbox.files.upload_file(local_path, remote_path, *, chunk_size=None, cwd=None, on_progress=None)` / `download_file(remote_path, local_path, *, cwd=None)`

`upload_file` uploads a local file with `upload`. `download_file` streams a sandbox
file to `local_path` and returns `{"bytes_written": n}`; it writes beside the target and
moves the file into place only once complete, so a failed download leaves no partial
file. Both accept `str` or `os.PathLike` local paths.

```python
sandbox.files.upload_file("dataset.parquet", "data/dataset.parquet",
                          on_progress=lambda sent, total: print(f"{sent}/{total}"))
result = sandbox.files.download_file("data/dataset.parquet", "copy.parquet")  # {"bytes_written": n}
```

**Example:** [`upload_download.py`](../examples/upload_download.py)

### `sandbox.files.read(path, cwd=None, offset=None, length=None)` / `read_text(path, cwd=None, offset=None, length=None)`

Read raw bytes or UTF-8 decoded text. With `offset` (default 0) or `length`
(default: to the end), only that byte range is returned: the response is
streamed, bytes before `offset` are discarded, and the stream is closed once
`offset + length` bytes have arrived. A negative `offset` or a `length` below 1
raises `ValueError`, as does an `offset` or `length` that is not an `int` (a `bool` or `float` included). A range that splits a character makes `read_text` raise
`UnicodeDecodeError`.

```python
raw = sandbox.files.read("data.bin")
text = sandbox.files.read_text("README.md")
header = sandbox.files.read("data.bin", length=512)
```

### `sandbox.files.list(path, cwd=None, recursive=False, max_count=None)`

**Returns:** `list[FileEntry]` with `name`, `type`, `path`, `size`, `mode`,
`permissions`, `modified_time`, and optional `symlink_target`.

```python
entries = sandbox.files.list(".", recursive=True)
for entry in entries:
    print(f"{entry.type:10} {entry.path} ({entry.size} bytes)")
```

**Examples:** [`files_api.py`](../examples/files_api.py),
[`workflow_examples/repo_analyzer.py`](../examples/workflow_examples/repo_analyzer.py)

### `sandbox.files.stat(path, cwd=None)`

**Returns:** a single `FileEntry` for `path`.

```python
entry = sandbox.files.stat("README.md")
print(entry.type, entry.size, entry.modified_time)
```

### `sandbox.files.exists(path, cwd=None)`

**Returns:** `bool` — whether `path` exists.

```python
if not sandbox.files.exists("out"):
    sandbox.files.mkdir("out")
```

### `sandbox.files.mkdir(path, cwd=None)`

Creates a directory (and any missing parents). **Returns:** the `FileEntry` for the new directory.

### `sandbox.files.move(source, destination, cwd=None)`

Moves or renames a path. **Returns:** the `FileEntry` for the destination.

### `sandbox.files.remove(path, cwd=None, recursive=False)`

Removes a file, or a directory when `recursive=True`. **Returns:** `None`.

### `sandbox.files.watch(path, cwd=None, recursive=False, timeout_ms=None)`

Streams filesystem changes under `path`. **Returns:** an iterator (async iterator on the
async client) of `WatchEvent` — `type` (`create` / `write` / `remove` / `rename` / `chmod`),
`path`, and `entry` (a `FileEntry`, absent on removal). The stream ends on timeout,
cancellation, or disconnect.

```python
for event in sandbox.files.watch(".", recursive=True):
    print(event.type, event.path)
```

**Examples:** [`files_api.py`](../examples/files_api.py)


## Processes API

Access via `sandbox.processes` (`SandboxProcesses` / `AsyncSandboxProcesses`) or
`connection.processes` on a raw runtime connection. Detached processes outlive
the HTTP request that started them; use `sandbox.exec` for request-scoped commands.

All endpoints are **POST** to `{connect_url}/v1/processes/*` with no retries.

### End-to-end flow

Supervised processes require both the **the API** (create/get sandbox) and the
**sandbox runtime** (`connect_url`). A typical sequence:

```mermaid
sequenceDiagram
    participant Client
    participant LifecycleApi
    participant SandboxRuntime

    Client->>LifecycleApi: POST sandboxes/create
    LifecycleApi-->>Client: sandbox_id, connect_url, phase
    loop Until deadline
        Client->>LifecycleApi: GET sandboxes/{id}
        LifecycleApi-->>Client: connect_url, phase
    end
    Client->>SandboxRuntime: POST /v1/processes/list (probe)
    Client->>SandboxRuntime: POST /v1/processes/start
    SandboxRuntime-->>Client: process_id, state
    Client->>SandboxRuntime: POST /v1/processes/logs or follow
    Client->>SandboxRuntime: POST /v1/processes/kill
```

#### Prerequisites before `processes.start`

1. **Create** — `client.sandboxes.create(...)` returns a handle with `sandbox_id`,
   `phase` (often `Pending`), and sometimes `connect_url`.
2. **Wait for `connect_url`** — poll `sandbox.refresh()` until `connect_url` is set.
   The URL may appear while `phase` is still `Pending` or `NotReady`; do not call
   sandbox runtimes until you also complete the steps below.
3. **Wait for Ready** — `sandbox.wait_until_ready()` until `phase == "Ready"`.
4. **Probe sandbox runtime** — call `sandbox.processes.list()` and retry transient
   `502` / `503` / `504` (or connection errors) until the sandbox accepts requests.

This matches [`examples/processes.py`](../examples/processes.py) and
[`examples/process_pool.py`](../examples/process_pool.py). Tunables:

| Variable | Default | Purpose |
| -------- | ------- | ------- |
| `NEEVAI_WAIT_TIMEOUT_MS` | `300000` | Shared deadline for connect URL, Ready, and runtime probe |
| `NEEVAI_POLL_INTERVAL_MS` | `2000` | Sleep between `refresh()` / probe retries |

#### Authentication (runtime)

Every `{connect_url}/v1/processes/*` request requires:

| Header | Value |
| ------ | ----- |
| `Authorization` | `Bearer <NEEV_API_KEY>` (same key as the API) |
| `X-Sandbox-Id` | `<sandbox_id>` UUID from create/get |

The SDK sends both headers automatically when using `sandbox.processes` or
`SandboxConnection(..., sandbox_id=str(sandbox.id))`.

#### Raw HTTP endpoints

| Method | Path | Body highlights |
| ------ | ---- | --------------- |
| POST | `/v1/processes/start` | `program`, `args`, `cwd`, `env`, `stdin` |
| POST | `/v1/processes/get` | `process_id`, optional `wait` |
| POST | `/v1/processes/list` | `{}` |
| POST | `/v1/processes/kill` | `process_id`, optional `signal` |
| POST | `/v1/processes/kill-all` | optional `signal` |
| POST | `/v1/processes/logs` | `process_id`, optional `cursor`; add `follow: true` and `Accept: application/x-ndjson` for streaming |

`env` on the wire is a list of `"KEY=value"` strings (the SDK accepts a `dict`).

#### Raw HTTP examples (start)

After create/get returns `connect_url` and the sandbox is Ready:

```bash
export NEEV_API_KEY="..."
export CONNECT_URL="https://..."
export SANDBOX_ID="550e8400-e29b-41d4-a716-446655440000"

curl -sS -X POST "${CONNECT_URL}/v1/processes/start" \
  -H "Authorization: Bearer ${NEEV_API_KEY}" \
  -H "X-Sandbox-Id: ${SANDBOX_ID}" \
  -H "Content-Type: application/json" \
  -d '{"program":"sh","args":["-c","echo hello"]}'
```

PowerShell:

```powershell
$headers = @{
    Authorization  = "Bearer $env:NEEV_API_KEY"
    "X-Sandbox-Id" = $sandboxId
    "Content-Type" = "application/json"
}
$body = @{ program = "sh"; args = @("-c", "echo hello") } | ConvertTo-Json -Compress

Invoke-RestMethod -Method Post `
  -Uri "$connectUrl/v1/processes/start" `
  -Headers $headers `
  -Body $body
```

#### SDK end-to-end example

Short flow mirroring the examples (inline wait — production code may extract helpers):

```python
import os
import time

from neevai import NeevAI, Signal

WAIT_MS = int(os.environ.get("NEEVAI_WAIT_TIMEOUT_MS", "300000"))
POLL_MS = int(os.environ.get("NEEVAI_POLL_INTERVAL_MS", "2000"))

with NeevAI() as client:
    sandbox = client.sandboxes.create({
        "name": "processes-demo",
        "sandbox_template_id": "sb-ubuntu-26-04-dev",
    })
    deadline = time.time() + WAIT_MS / 1000.0

    while not sandbox.connect_url and time.time() < deadline:
        time.sleep(POLL_MS / 1000.0)
        sandbox.refresh()
    sandbox.wait_until_ready(timeout_ms=WAIT_MS, poll_interval_ms=POLL_MS)
    while time.time() < deadline:
        try:
            sandbox.processes.list()
            break
        except Exception:
            time.sleep(POLL_MS / 1000.0)

    proc = sandbox.processes.start(["sh", "-c", "for i in 1 2 3; do echo line-$i; sleep 1; done"])
    for event in proc.follow():
        if event["type"] == "stdout":
            print(event["data"], end="")
        elif event["type"] == "exit":
            break

    page = proc.logs()
    print(f"polled {len(page.entries)} entries")

    for info in sandbox.processes.list():
        print(info.process_id, info.state)

    proc.kill(signal=Signal.TERM)
    print(proc.wait().exit_code)
    sandbox.delete()
```

#### Troubleshooting

| Symptom | Likely cause | What to do |
| ------- | ------------ | ---------- |
| `401` / invalid credentials | Wrong or expired `NEEV_API_KEY` | Use the same Bearer token as API calls |
| `connect_url` is `None` | Sandbox still provisioning | Keep calling `sandbox.refresh()` until the URL appears |
| Sandbox runtime `502` / `503` / `504` right after Ready | Runtime not accepting traffic yet | Retry `sandbox.processes.list()` (see prerequisites) |
| `follow` read timeout on a quiet process | No stdout/stderr for longer than HTTP read timeout | Prefer `proc.follow()` (SDK manages streaming) or increase client read timeout |

### `sandbox.processes.start(program, args=None, cwd=None, env=None, stdin=None)`

**Returns:** `Process` handle with cached initial `ProcessStatus`.

`program` is a shell string or argv list. `args` is only valid when `program` is
a string (mutually exclusive with list `program`).

```python
from neevai import Signal

proc = sandbox.processes.start(
    ["python3", "-m", "http.server", "8080"],
    cwd="workspace",
    env={"PORT": "8080"},
)
print(proc.id, proc.state)
```

**Async:** `proc = await sandbox.processes.start(...)`

### `sandbox.processes.get(process_id, wait=False)` / `Process.status()` / `Process.wait()`

**Returns:** `ProcessStatus` with `process_id`, `state`, `exit_code`, `started_at`.

With `wait=True` the server blocks for up to its 5-minute wait ceiling, so the
request's read timeout is raised to 5 minutes + 30 s for that call.

```python
status = sandbox.processes.get(proc.id)
final = proc.wait()  # blocks until exit
```

### `sandbox.processes.list()`

**Returns:** `list[ProcessInfo]` (`ProcessStatus` + `name`, `args`, `cwd`).

### `sandbox.processes.kill(process_id, signal=None)` / `kill_all(signal=None)`

Default signal is SIGTERM (`Signal.TERM`). The SDK omits `signal` on the wire only
when `signal is None`; passing `signal=Signal.TERM` sends `{"signal": 15}`.
`kill` returns `bool` (`signalled`); `kill_all` returns `int` (`signalled_count`).

```python
proc.kill(signal=Signal.TERM)
count = sandbox.processes.kill_all(signal=Signal.TERM)
```

### `sandbox.processes.logs(process_id, cursor=None)`

Poll-mode UTF-8 log entries with a `stream` discriminator (`stdout` / `stderr`).

**Returns:** `ProcessLogsPage` with `entries`, `cursor`, `dropped`, `state`.

### `sandbox.processes.follow(process_id, cursor=None)`

Stream-mode NDJSON with base64-encoded stdout/stderr chunks. Yields
`ProcessLogEvent` dicts (`stdout` / `stderr` / `exit`). Unlike `exec_stream`, a
clean end without an `exit` frame does not raise.

```python
for event in proc.follow():
    if event["type"] == "stdout":
        print(event["data"], end="")
    elif event["type"] == "exit":
        print(f"exit {event['exit_code']}")
```

**Examples:** [`processes.py`](../examples/processes.py),
[`process_pool.py`](../examples/process_pool.py)


## Runtime connection

Low-level connection to the sandbox runtime. Constructed internally by
`sandbox.exec`, `sandbox.files`, and `sandbox.processes`; exposed for advanced use
cases. Pass `sandbox_id` so the transport sends `X-Sandbox-Id` on every request
(the sandbox handle does this automatically via `_connection()`).

### `SandboxConnection(connect_url, api_key, timeout_ms=60000, client=None, sandbox_id=None)`

| Method / property | Returns | Description |
| ----------------- | ------- | ----------- |
| `exec(...)` | `ExecResult` | Same signature as `sandbox.exec` |
| `exec_stream(...)` | `Iterator[ExecStreamEvent]` | Streaming variant |
| `files` | `SandboxFiles` | Workspace file APIs |
| `processes` | `SandboxProcesses` | Supervised process APIs |
| `close()` | `None` | Release HTTP transport |

Async mirror: `AsyncSandboxConnection` with `aclose()` instead of `close()`.

```python
from neevai import SandboxConnection

conn = SandboxConnection(
    sandbox.connect_url,
    api_key="...",
    sandbox_id=str(sandbox.id),
)
try:
    result = conn.exec(["uname", "-a"])
    print(result.stdout)
    procs = conn.processes.list()
finally:
    conn.close()
```


## Agent tools

`neevai.agent_tools` (not re-exported from `neevai`) binds the sandbox tool
contract to one sandbox handle for a model to call. No framework dependency.

### `SandboxTools(sandbox, *, allow_preview=False, allow_rollback=False, allow_processes=False)`

| Parameter | Description |
| --------- | ----------- |
| `sandbox` | `Sandbox` the tools act on |
| `allow_preview` | Enable `expose_port` (makes a port public) |
| `allow_rollback` | Enable `checkpoint` and `rollback` |
| `allow_processes` | Enable `start_process`, `read_process_output`, `stop_process`, `list_processes` |

**Raises:** `ValueError` if `allow_preview` or `allow_rollback` is set on a handle
with no client context (`sandbox.sandboxes is None`).

| Method | Returns | Description |
| ------ | ------- | ----------- |
| `names()` | `list[ToolName]` | Enabled tools in contract order |
| `call(name, args=None)` | `ToolResult` | Runs a tool by model-facing name with a dict of args; unknown tool, disabled tool, or args that do not fit return `ToolErrorResult` |
| `run_command(command, cwd=None, timeout_s=None)` | `RunCommandToolResult \| ToolErrorResult` | `sh -lc`; `timeout_s` clamped 1-600, default 60; output over 10 KB per stream cut in the middle. A command silent for about 2 minutes is cut off at the network edge: before any output the edge answers HTTP 524, which `run_command` returns as the error result `"the command printed nothing for about 2 minutes and the connection was cut; it may still be running. Use start_process for long or quiet commands"`; once output has started the stream is dropped and `APIConnectionError` raises. Long or quiet work belongs in `start_process` |
| `write_file(path, content)` | `WriteFileToolResult \| ToolErrorResult` | UTF-8 text under `/workspace` |
| `read_file(path, offset=None, length=None)` | `ReadFileToolResult \| ToolErrorResult` | UTF-8 text, cut like command output. With `offset` or `length`, a page of whole characters: `length` clamped 1-10000 (default 10000), a negative `offset` reads from 0, and the result adds `next_offset` and `eof`. A start inside a character skips to the next one (at most 3 bytes) and an end inside one backs off, so `next_offset` may differ from `offset + length`; a window too short for one whole character grows to hold it, so `next_offset` always advances until `eof` |
| `stat_path(path)` | `StatPathToolResult \| ToolErrorResult` | `{"exists": False}` for a missing path (a 404 with the runtime's `not_found` reason code; any other 404 is an error result), else `exists`, `type`, `size`, `modified_time` |
| `move_path(source, destination)` | `MovePathToolResult \| ToolErrorResult` | Move or rename; `{"ok": True}` |
| `delete_path(path, recursive=None)` | `DeletePathToolResult \| ToolErrorResult` | Delete a file or directory; a non-empty directory needs `recursive=True` (only `True` counts) |
| `expose_port(port)` | `ExposePortToolResult \| ToolErrorResult` | Public preview URL once routable |
| `checkpoint(label=None)` | `CheckpointToolResult \| ToolErrorResult` | Snapshot, waiting up to 300 s for `Ready` |
| `rollback(checkpoint_id)` | `RollbackToolResult \| ToolErrorResult` | In-place rollback |
| `start_process(command, cwd=None)` | `StartProcessToolResult \| ToolErrorResult` | Background `sh -lc`; a `resource_exhausted` 429 is an error result |
| `read_process_output(process_id, cursor=None, wait_s=None)` | `ReadProcessOutputToolResult \| ToolErrorResult` | Output since `cursor`; `wait_s` clamped 0-60, default 0, waits for a running process to exit first |
| `stop_process(process_id)` | `StopProcessToolResult \| ToolErrorResult` | SIGTERM; `ok` is `False` if already exited |
| `list_processes()` | `ListProcessesToolResult \| ToolErrorResult` | `processes`: `process_id`, `command` (the command given to `start_process`, else program and args joined by spaces), `state`, and `exit_code` once exited |
| `create(sandbox, *, allow_preview=False, allow_rollback=False, allow_processes=False)` | `SandboxTools` | Class method: as the constructor, plus the `computer_*` tools when `sandbox.computer.is_enabled()` is `True`; a check that raises leaves them out. The constructor never enables them |
| `computer_screenshot(format=None, quality=None, scale_to=None, max_long_edge=None, region=None, if_changed_since=None, changed_region_only=None)` | `ComputerScreenshotToolResult \| ToolErrorResult` | `data` (base64), `media_type`, image `width`, `height`, `token` and the model-facing `text`; `unchanged` with no image when nothing changed since `if_changed_since`; `changed` when known. `format` `jpeg` (default) or `png`, `quality` clamped 1-100, default 80, JPEG only |
| `computer_click(x, y, button=None, double=None, screenshot_after=None, format=None, scale_to=None, max_long_edge=None)` | `ComputerClickToolResult \| ToolErrorResult` | Click in screenshot pixels; `button` default `left`, `double` only `True` counts; a scale sends `coordinate_space: scaled`; returns `x`, `y`, `display_x`, `display_y`, and `screenshot` with `screenshot_after` (JPEG at 80 unless `format`) |
| `computer_type(text, screenshot_after=None, format=None, scale_to=None, max_long_edge=None)` | `ComputerInputToolResult \| ToolErrorResult` | Types into the focused window; `{"ok": True}`, plus `screenshot` with `screenshot_after` |
| `computer_key(key, screenshot_after=None, format=None, scale_to=None, max_long_edge=None)` | `ComputerInputToolResult \| ToolErrorResult` | Key or combination such as `ctrl+l`; `{"ok": True}`, plus `screenshot` with `screenshot_after` |
| `computer_cursor_position(scale_to=None, max_long_edge=None)` | `ComputerCursorPositionToolResult \| ToolErrorResult` | `x`, `y` in screenshot pixels and `display_x`, `display_y` |
| `computer_windows()` | `ComputerWindowsToolResult \| ToolErrorResult` | `windows` (`id`, `title`, `x`, `y`, `width`, `height`, `focused`) and `note`; titles are untrusted |

`timeout_s` and `wait_s` accept numbers or plain decimal strings (`"30"`,
`"2.5"`; ASCII digits, surrounding ASCII whitespace ignored). Called directly,
bools, NaN, infinities, overflowing values and anything else take the default;
`timeout_s` rounds to milliseconds half up. `call()` checks each argument
against `PARAMETERS`, in order: an unknown key, then a missing required key,
then a property of the wrong type. A string property must be a string, a number
property a number or decimal string, an integer property a whole number or
integer string (converted to `int`), a boolean property `True` or `False`, and
`None` is accepted only for optional properties. A mismatch returns `{"error": "invalid arguments for <name>: <reason>"}`,
for example `got an unexpected keyword argument "shell"`,
`missing a required argument: "path"` or `content must be string` (key names
quoted as JSON). Errors the model can act on (bad request, not found,
conflict, deadline, client-side `NeevAIError`, `resource_exhausted` on
`start_process`, an edge 524 on `run_command`) return `{"error": ...}`. An API
error reads `HTTP <status> <code>: <message>`, leaving out the code or message
when absent and never including the request method, URL or request id. The
message is the first non-empty string among the body's `message`, `error` and
`details`; a body that is not a JSON object is used as raw text. A file
that is not UTF-8 reads `not UTF-8 text`. Every error text keeps its first line,
at most 500 characters. Auth, permission, other rate-limit, server and
connection errors raise. `run_command` output that is not valid UTF-8 keeps its
text, with U+FFFD in place of the bad bytes.

`AsyncSandboxTools(sandbox: AsyncSandbox, ...)` has the same constructor and
methods; every tool method, `call` and `create` is a coroutine, `names()` is not.
A `computer_*` tool returns `{"error": "the desktop is not ready; try again shortly"}`
for a 503 whose reason is `display_unavailable` or `desktop_unavailable`, and
`ComputerUseNotEnabledError`'s message when the runtime refuses for want of a desktop.
`computer_screenshot` returns `{"error": "the desktop refused the screenshot (<reason>)"}`
when the desktop refuses the capture.

| Constant | Type | Description |
| -------- | ---- | ----------- |
| `DESCRIPTIONS` | `Mapping[str, str]` (read-only `dict`, `json.dumps` works) | Model-facing description per tool |
| `TITLES` | `Mapping[str, str]` (read-only `dict`, `json.dumps` works) | Short display title per tool, such as `"Run a command"` |
| `PARAMETERS` | `Mapping[str, Mapping[str, Any]]` (read-only at every level with real lists; `json.dumps` works and `copy`/`deepcopy`/`pickle` give plain dicts and lists) | JSON Schema per tool: object, `additionalProperties: false`, described properties |

```python
from neevai.agent_tools import DESCRIPTIONS, PARAMETERS, SandboxTools

tools = SandboxTools(sandbox, allow_processes=True)
specs = [{"name": n, "description": DESCRIPTIONS[n], "parameters": PARAMETERS[n]} for n in tools.names()]
result = tools.call("run_command", {"command": "ls", "timeout_s": 30})
```

**Example:** [`agent_tools_loop.py`](../examples/agent_patterns/agent_tools_loop.py)

#### Framework helpers

| API | Returns | Description |
| --- | ------- | ----------- |
| `tools.specs()` | `list[ToolSpec]` | One frozen `ToolSpec` per enabled tool in `names()` order: `name`, `title`, `description`, `parameters` (the read-only `PARAMETERS` entry itself; copy it before changing it) and `call(args=None)`, which is `tools.call(name, args)`. On `AsyncSandboxTools`, `call` returns a coroutine |
| `FatalGuard()` | `FatalGuard` | One per run. `call(spec, args=None)` (sync) and `await acall(spec, args=None)` run `spec.call`; an exception becomes `FATAL_RESULT`, one read-only `{"error": "The sandbox call failed and the run is stopping."}` object (match it with `is`), so its text, which can carry request URLs, never reaches the model. The first exception is kept, and once failed later calls return the same result without running |
| `guard.failed` / `guard.error` | `bool` / `Exception \| None` | Whether a call failed, and the first exception |
| `guard.raise_if_failed()` | `None` | Raises the first exception; no-op when none |

Adapters in `neevai.agent_tools` (each needs its framework, installed through the extra):

| Module | Call | Returns | Notes |
| ------ | ---- | ------- | ----- |
| `claude` (`neevai[claude]`) | `to_claude(tools: SandboxTools)` | `ClaudeTools` | `.options()` is keyword arguments for `ClaudeAgentOptions`: `tools=[]`, an in-process MCP server `neev`, `strict_mcp_config=True`, `allowed_tools` of `mcp__neev__<name>`, `setting_sources=[]`, `permission_mode="dontAsk"`. `options()` builds a fresh MCP server on each call. Each tool carries its `TITLES` entry as its `title` annotation. Handlers run the call in a worker thread through `.guard` and return the result as JSON text, with `is_error` only for `FATAL_RESULT`. `async .watch(messages)` yields each message, stops once the guard failed and then raises its error, and raises `RuntimeError("host tools were used: <names>")` for any other tool |
| `openai_agents` (`neevai[openai-agents]`) | `to_openai_agents(tools: SandboxTools)` | `list[FunctionTool]` | `strict_json_schema=False`; arguments that are not JSON return `{"error": "invalid arguments for <name>: not JSON"}`; the result is JSON text. An exception ends `Runner.run` as `agents.exceptions.UserError` with the original as `__cause__`, so no guard |
| `langchain` (`neevai[langchain]`) | `to_langchain(tools: SandboxTools)` | `list[StructuredTool]` | `args_schema` is the JSON Schema; the result is JSON text. `handle_tool_error` stays off, so exceptions propagate |

#### Result types (`TypedDict`)

| Type | Fields |
| ---- | ------ |
| `ToolErrorResult` | `error: str` |
| `RunCommandToolResult` | `exit_code: int`, `stdout: str`, `stderr: str` |
| `WriteFileToolResult` | `bytes_written: int` |
| `ReadFileToolResult` | `content: str`, `next_offset: NotRequired[int]`, `eof: NotRequired[bool]` (both present on a paged read) |
| `ExposePortToolResult` | `preview_url: str` |
| `CheckpointToolResult` | `checkpoint_id: str` |
| `RollbackToolResult` | `ok: Literal[True]` |
| `StartProcessToolResult` | `process_id: str` |
| `ReadProcessOutputToolResult` | `stdout: str`, `stderr: str`, `cursor: int`, `state: "running" \| "exited"`, `dropped: bool`, `exit_code: NotRequired[int \| None]` (present once exited, while the status is kept) |
| `StopProcessToolResult` | `ok: bool` |
| `StatPathToolResult` | `exists: bool`, `type: NotRequired["file" \| "directory" \| "symlink"]`, `size: NotRequired[int]`, `modified_time: NotRequired[str]` (only `exists` when the path is missing) |
| `MovePathToolResult` | `ok: Literal[True]` |
| `DeletePathToolResult` | `ok: Literal[True]` |
| `ListProcessesToolResult` | `processes: list[ListedProcess]` |
| `ListedProcess` | `process_id: str`, `command: str`, `state: "running" \| "exited"`, `exit_code: NotRequired[int \| None]` (present once exited) |
| `ComputerScreenshotToolResult` | `data: NotRequired[str]` (base64), `media_type: NotRequired["image/jpeg" \| "image/png"]`, `width: NotRequired[int]`, `height: NotRequired[int]`, `token: NotRequired[str]`, `unchanged: NotRequired[bool]`, `changed: NotRequired[ComputerChangedRegion]`, `text: str` |
| `ComputerImage` | `data: str` (base64), `media_type: "image/jpeg" \| "image/png"`, `width: int`, `height: int` |
| `ComputerChangedRegion` | `x: int`, `y: int`, `w: int`, `h: int` |
| `ComputerClickToolResult` | `x: int`, `y: int`, `display_x: NotRequired[int]`, `display_y: NotRequired[int]`, `screenshot: NotRequired[ComputerImage]` |
| `ComputerInputToolResult` | `ok: Literal[True]`, `screenshot: NotRequired[ComputerImage]` |
| `ComputerCursorPositionToolResult` | `x: int`, `y: int`, `display_x: NotRequired[int]`, `display_y: NotRequired[int]` |
| `ComputerWindowsToolResult` | `windows: list[ComputerWindowInfo]`, `note: str` |
| `ComputerWindowInfo` | `id: int`, `title: str`, `x: int`, `y: int`, `width: int`, `height: int`, `focused: bool` |

`ToolResult` is the union of all of them; `ToolName` is a `Literal` of the
seventeen tool names.


## Raw client

Untyped escape hatch over the API transport. Same auth, timeout, retry,
and error mapping as typed resources.

### `client.raw.request(method, path, query=None, body=None)`

**Returns:** Parsed JSON (`dict` / `list`) or `None` for HTTP 204.

```python
# List templates via raw HTTP
data = client.raw.request(
    "GET",
    "/api/v1beta1/sandbox-templates",
    query={"limit": 5, "page": 1},
)
for item in data["items"]:
    print(item["name"], item["id"])

# Create with explicit body (prefer typed client.sandboxes.create instead)
body = {
    "name": "raw-demo",
    "sandbox_template_id": template_id,
}
created = client.raw.request(
    "POST",
    f"/api/v1beta1/orgs/{org_id}/projects/{project_id}/sandboxes",
    body=body,
)
```

**Async:** `data = await client.raw.request(...)`

**Example:** [`raw_request.py`](../examples/raw_request.py)


## Types reference

Import from `neevai.types`. Lifecycle models are generated from
`specs/aiagent.yaml` (regenerate with `scripts/gen_types.py`). After spec changes,
manually verify field tables here and in [`api-reference.md`](./api-reference.md).

### `CreateSnapshotParams`

Caller-facing snapshot create options (`types.py`).

| Field | Type | Required |
| ----- | ---- | -------- |
| `name` | `str \| None` | no |
| `retain_for` | `str \| None` | no (TTL duration, e.g. `"720h"`; omitted = no expiry) |

### `Snapshot`

Generated snapshot metadata record.

| Field | Type | Required |
| ----- | ---- | -------- |
| `id` | `UUID` | yes |
| `sandbox_id` | `UUID` | yes |
| `org_id` | `str` | yes |
| `project_id` | `str` | yes |
| `name` | `str \| None` | no |
| `status` | `SnapshotStatus` | yes (`Pending`, `Running`, `Ready`, `Failed`) |
| `snapshot_type` | `SnapshotType` | yes (`full`, `filesystem`) |
| `trigger` | `SnapshotTrigger \| None` | no (`manual`, or `memory_pressure` when taken automatically near the memory limit) |
| `source_region` | `str` | yes |
| `size_bytes` | `int \| None` | no |
| `error_message` | `str \| None` | no |
| `expires_at` | `datetime \| None` | no |
| `created_by` | `str \| None` | no |
| `sandbox_format_version` | `int` | yes (`0` for snapshots taken before it was recorded) |
| `restorability` | `SnapshotRestorability` | yes (`restorable`, `deprecating`, `unsupported`) |
| `build_descriptor` | `dict \| None` | no |
| `created_at` | `datetime` | yes |
| `updated_at` | `datetime` | yes |

### `CreateAgentParams`

Alias for generated `CreateAgentRequest`.

| Field | Type | Required |
| ----- | ---- | -------- |
| `name` | `str` (DNS-1123 label, max 63) | yes |
| `agent_template` | `str` | yes (template **name**, e.g. `claude-code`) |
| `idle_timeout_seconds` | `int \| None` (≥ 0) | no (omit for the account default; `0` = no idle limit) |
| `region` | `str \| None` | no (set it in the create body) |
| `config` | `dict \| None` | no |
| `env` | `list[EnvVar] \| None` | no |
| `resources` | `SandboxResources \| None` | no |
| `egress` | `SandboxEgressConfig \| None` | no |

### `UpdateAgentParams`

| Field | Type | Required |
| ----- | ---- | -------- |
| `egress` | `SandboxEgressConfig \| None` | no (replaces the policy in full) |
| `egress_add` | `SandboxEgressRules \| None` | no (adds rules to the allow-list; not combinable with `egress`) |
| `egress_remove` | `SandboxEgressRules \| None` | no (removes rules; applied before `egress_add`) |
| `resources` | `SandboxResources \| None` | no |
| `idle_timeout_seconds` | `int \| None` (≥ 0) | no (`0` = no idle limit) |

At least one field is required; `{}` is rejected locally.

### `UpdateSandboxParams`

Alias for generated `UpdateSandboxRequest`.

| Field | Type | Required |
| ----- | ---- | -------- |
| `resources` | `SandboxResources \| None` | no (cpu/memory resized in place; `disk_gb` is not resizable) |
| `egress` | `SandboxEgressConfig \| None` | no (replaces the policy in full) |
| `egress_add` | `SandboxEgressRules \| None` | no (adds rules to the allow-list; not combinable with `egress`) |
| `egress_remove` | `SandboxEgressRules \| None` | no (removes rules; applied before `egress_add`) |

At least one field is required; `{}` is rejected locally.

### `AgentData`

Subclass of generated `Agent` with relaxed `status: str`.

| Field | Type | Required |
| ----- | ---- | -------- |
| `id` | `UUID` | yes |
| `org_id` | `str` | yes |
| `project_id` | `str` | yes |
| `name` | `str` | yes |
| `agent_template_id` | `str` | yes |
| `sandbox_id` | `UUID` | yes |
| `config` | `dict \| None` | no |
| `status` | `str` | yes |
| `last_crash` | `AgentLastCrash \| None` | no (most recent unexpected stop; records a past event) |
| `idle_timeout_seconds` | `int \| None` | no (`0` = no idle limit, `None` = account default) |
| `created_at` | `datetime` | yes |
| `updated_at` | `datetime` | yes |

### `AgentLastCrash`

The most recent unexpected stop of the agent (`null` if it never had one). Records a
past event and is not cleared on recovery, so read `at` before acting on it. Restoring
from a snapshot taken before a stop that reset storage brings the files back and clears
it once the restore completes.

| Field | Type | Required |
| ----- | ---- | -------- |
| `reason` | `str` | yes (e.g. `OOMKilled`) |
| `at` | `datetime` | yes (when the stop was detected) |
| `storage_reset` | `bool` | yes (`true` = the agent restarted with an empty filesystem: files under `/workspace`, and anything installed since create, are gone) |

### `AgentTemplate`

Catalogue entry for packaged agents (`id` pattern `ag-…`).

| Field | Type | Required |
| ----- | ---- | -------- |
| `id` | `str` | yes |
| `name` | `str` | yes |
| `description` | `str` | yes |
| `category` | `str` | yes |
| `status` | `active` \| `deprecated` \| `disabled` | yes |
| `ui` | `dict` | yes |
| `config_schema` | `dict \| None` | no |
| `default_resources` | `SandboxResources \| None` | no |
| `default_egress` | `SandboxEgressConfig \| None` | no |
| `created_at` | `datetime` | yes |
| `updated_at` | `datetime` | yes |

### `SandboxResources`

Compute size for a sandbox / agent (`cpu` / `memory_gb` / `disk_gb`, all optional).
Omitted fields resolve according to the precedence below. Shape per the generated schema.

| Field | Type | Default | Range |
| ----- | ---- | ------- | ----- |
| `cpu` | `float \| None` (vCPUs) | the platform assigns 1 vCPU | 0.5–8, in steps of 0.5 |
| `memory_gb` | `int \| None` (GB) | the platform assigns 2 GB | 1–16 |
| `disk_gb` | `int \| None` (GB) | the platform assigns 10 GB | 10–100, in steps of 10 |

Per-field resolution order for a **sandbox**: caller value → platform default (above).
`sandbox_template_id` selects only the image, not resources — there is **no
sandbox-template resource layer**. **Agents** insert a middle layer (the agent template's
`default_resources`) — see [Agent resources](#agent-resources).

`cpu` and `memory_gb` are resizable in place via `client.agents.update` (resized on the
running sandbox); `disk_gb` is fixed at creation and is rejected if `update` supplies a
different value.

### Agent resources

An agent runs on a 1:1 backing sandbox, so **agent resources use the same
`SandboxResources` shape and bounds** as sandboxes (above). On `client.agents.create`,
the `resources` field sizes that backing sandbox. Each field resolves as: caller value →
the **agent template's** `default_resources` (`AgentTemplate.default_resources`) →
platform default. Because agent templates seed their own `default_resources`, an agent
created without `resources` inherits the **template's** sizing, not the platform floor —
every current platform template defaults to **2 vCPU / 4 GB / 20 GB** (set per template
in the database, so treat this as the current value rather than a fixed guarantee).

`client.agents.update` resizes `cpu` / `memory_gb` in place on the running sandbox;
`disk_gb` cannot be changed after creation.

### `CreateSandboxParams`

Alias for generated `CreateSandboxRequest`.

| Field | Type | Required |
| ----- | ---- | -------- |
| `name` | `str` (DNS-1123 label, max 63) | no (server-generated) |
| `sandbox_template_id` | `str` (`sb-…` pattern) | no |
| `region` | `str \| None` | no (set it in the create body) |
| `env` | `list[EnvVar] \| None` | no |
| `resources` | `SandboxResources \| None` | no |
| `egress` | `SandboxEgressConfig \| None` | no |
| `restore` | `UUID \| None` | no (restore the new sandbox from this snapshot instead of cold-starting) |
| `from_snapshot` | `UUID \| None` | no (**deprecated** alias for `restore`) |
| `lifecycle` | `SandboxLifecycle \| None` | no (idle/lifetime controls set at create time) |

### `EnvVar`

| Field | Type | Required |
| ----- | ---- | -------- |
| `name` | `str` | yes |
| `value` | `str` | yes |

### `SandboxData`

Full API sandbox record. Subclasses generated `Sandbox` with `phase: str`
so transitional or future phase strings from the API are accepted.

| Field | Type | Required |
| ----- | ---- | -------- |
| `id` | `UUID` | yes |
| `org_id` | `str` | yes |
| `project_id` | `str` | yes |
| `name` | `str` | yes |
| `region` | `str` | yes |
| `image` | `str` | yes (from template) |
| `command` | `list[str] \| None` | no |
| `env` | `list[EnvVar] \| None` | no |
| `resources` | `SandboxResources \| None` | no |
| `phase` | `str` | yes |
| `addressable` | `bool \| None` | no (`False` briefly after create; calls made before it turns `True` are refused and worth retrying) |
| `connect_url` | `str \| None` | no |
| `replicas` | `int` (0–1) | no — deprecated; read `phase` instead |
| `egress` | `SandboxEgressConfig \| None` | no |
| `sandbox_template_id` | `str \| None` | no |
| `created_by` | `str \| None` | no |
| `last_crash` | `SandboxLastCrash \| None` | no (most recent unexpected stop; records a past event) |
| `idle_timeout_seconds` | `int \| None` | no (`0` = no idle limit, `null` = account default) |
| `max_lifetime_seconds` | `int \| None` | no (`0` = no lifetime limit, `null` = account default) |
| `paused_retention_seconds` | `int \| None` | no (`0` = keep paused indefinitely, `null` = account default) |
| `on_idle` | `OnIdleAction` | no (`pause` or `delete`) |
| `idle_expires_at` | `datetime \| None` | no |
| `hard_expires_at` | `datetime \| None` | no |
| `created_at` | `datetime` | yes |
| `updated_at` | `datetime` | yes |

On handles, `sandbox.phase` returns a `str` (not the generated enum). The OpenAPI spec lists five steady-state phases; the API may return additional transitional strings during pause/resume.

### `SandboxLastCrash`

The most recent unexpected stop of the sandbox (`null` if it never had one). Records a
past event and is not cleared on recovery, so read `at` before acting on it. Restoring
from a snapshot taken before a stop that reset storage brings the files back and clears
it once the restore completes.

| Field | Type | Required |
| ----- | ---- | -------- |
| `reason` | `str` | yes (e.g. `OOMKilled`) |
| `at` | `datetime` | yes (when the stop was detected) |
| `storage_reset` | `bool` | yes (`true` = the sandbox restarted with an empty filesystem: files under `/workspace`, and anything installed since create, are gone) |

### `SandboxEgressRule` / `SandboxEgressRules`

`SandboxEgressRule` is one allow-list entry; `SandboxEgressRules` wraps a list of them
for `egress_add` / `egress_remove`.

| Field | Type | Required |
| ----- | ---- | -------- |
| `host` | `str` | yes (FQDN, wildcard, or CIDR) |
| `ports` | `list[int] \| None` | no (omit to allow every port) |
| `protocol` | `TCP` \| `UDP` | no (defaults to TCP when `ports` is set) |
| `allow` (`SandboxEgressRules`) | `list[SandboxEgressRule]` | yes (at least one) |

### `SandboxPort`

| Field | Type | Required |
| ----- | ---- | -------- |
| `port` | `int` | yes |
| `slug` | `str` | yes (8 lowercase letters/digits gating the preview URL) |
| `preview_url` | `str` | yes (needs no credential; treat it as a secret) |

### `AuditTrail` / `AuditEvent`

`AuditTrail` (alias of generated `AuditTrailResponse`):

| Field | Type | Required |
| ----- | ---- | -------- |
| `from_` / `to` | `datetime` | yes |
| `retention_days` | `int` | yes |
| `window_truncated` | `bool` | yes |
| `next_cursor` | `str \| None` | no (pass as `cursor` for the next, older page) |
| `data` | `list[AuditEvent]` | yes (newest first) |

`AuditEvent` is one OCSF 1.9.0 event: API Activity (`class_uid` 6003), Process Activity (1007) or Network Activity (4001). The fields most callers read:

| Field | Type | Required |
| ----- | ---- | -------- |
| `time` | `int` | yes (milliseconds since the Unix epoch) |
| `class_uid` / `type_name` | `int` / `str` | yes (e.g. `1007` / `Process Activity: Launch`) |
| `api.operation` | `str` | API Activity only (e.g. `pty_command`, `ssh`, `exec`, `process.start`, `fs.read`) |
| `status` | `str` | yes (`Success` or `Failure`) |
| `status_code` | `str \| None` | no (`ok`, `permission_denied`, `internal`) |
| `actor.user.type` | `User` \| `API Key` \| `System` \| `Unknown` | yes (`Unknown` only for a program the sandbox ran on its own, such as a background process) |
| `actor.user.uid` | `str` | yes (the user's or API key's id) |
| `actor.user.name` | `str \| None` | no |
| `actor.user.programmatic_credentials` | `list \| None` | no (the API key used, as `[0].uid`; absent for a user) |
| `actor.process` | `AuditProcess \| None` | no (on a Launch, the parent; on a connection, the program) |
| `process` | `AuditProcess \| None` | Process Activity only (`pid`, `name`, `working_directory`, `file.path`, `parent_process.pid`) |
| `exit_code` | `int \| None` | no (on a Terminate, unless a signal stopped the program) |
| `status_detail` | `str \| None` | no (`signal <n>` for a program a signal stopped; how a code-interpreter run ended) |
| `dst_endpoint` | `AuditDstEndpoint \| None` | Network Activity only (`ip` and `port`, or `name` as `unix:<path>`) |
| `device.uid` | `str` | yes (the sandbox id) |
| `actor.session.uid` | `str \| None` | no (the console session) |
| `resources` | `list[AuditResource] \| None` | API Activity only (the sandbox, then any file, process, program or terminal the call touched; `data.pid` on the process or terminal it started, which a program's pid or an ancestor's equals) |
| `duration` | `int \| None` | no (milliseconds) |
| `metadata.uid` | `str` | yes (stable id of the event) |
| `metadata.sequence` | `int \| None` | no (a terminal command's ordinal within its terminal) |

### `SandboxLifecycle`

Optional idle and lifetime controls set at create time (`CreateSandboxParams.lifecycle`).
Omit a field for the account default; send `0` to turn that limit off.

| Field | Type | Required |
| ----- | ---- | -------- |
| `idle_timeout_seconds` | `int \| None` | no |
| `max_lifetime_seconds` | `int \| None` | no |
| `paused_retention_seconds` | `int \| None` | no |
| `on_idle` | `OnIdleAction` | no (`pause` or `delete`) |

### `SandboxTemplate`

| Field | Type | Required |
| ----- | ---- | -------- |
| `id` | `str` | yes |
| `name` | `str` | yes |
| `description` | `str` | yes |
| `icon` | `str \| None` | no (display icon, e.g. an SVG document) |
| `category` | enum | yes |
| `status` | enum | yes |
| `interpreter` | `bool \| None` | no (`True` when sandboxes from it run the code interpreter) |
| `min_memory_gb` | `int \| None` | no (smallest memory a sandbox from it may have; `None` when there is no minimum) |
| `created_at` | `datetime` | yes |
| `updated_at` | `datetime` | yes |

### `SandboxListResponse` / `SandboxTemplateListResponse`

| Field | Type |
| ----- | ---- |
| `items` | list |
| `total` | `int` |
| `page` | `int` |
| `limit` | `int` |

### `SandboxMetricsResponse`

| Field | Type | Required |
| ----- | ---- | -------- |
| `sandbox_id` | `UUID` | yes |
| `from_` | `datetime` | yes (JSON key `from`) |
| `to` | `datetime` | yes |
| `step` | `str` | yes |
| `series` | `list[MetricSeries]` | yes |

### `MetricSeries`

| Field | Type | Required |
| ----- | ---- | -------- |
| `metric` | `str` | yes |
| `unit` | `str \| None` | no |
| `points` | `list[list[float]]` | yes |

### `Scope`

| Field | Type |
| ----- | ---- |
| `org_id` | `str` |
| `project_id` | `str` |

### `SandboxPhase`

Type alias for documented phase strings: `Literal["Pending", "Ready", "NotReady", "Unknown", "Paused", "Pausing", "Resuming"]`.

The OpenAPI `SandboxPhase` enum lists only the five steady states (`Pending`, `Ready`, `NotReady`, `Unknown`, `Paused`). The API may return transitional values such as `Pausing` and `Resuming` while a pause or resume is in progress; `SandboxData` and handle `phase` accept any string so future API values do not break the SDK.

### `FileEntry`

| Field | Type | Required |
| ----- | ---- | -------- |
| `name` | `str` | yes |
| `type` | `"file" \| "directory" \| "symlink"` | yes |
| `path` | `str` | yes |
| `size` | `int` | yes |
| `mode` | `int` | yes |
| `permissions` | `str` | yes |
| `modified_time` | `str` | yes |
| `symlink_target` | `str \| None` | no |

### `ExecResult`

| Field | Type |
| ----- | ---- |
| `stdout` | `str` |
| `stderr` | `str` |
| `exit_code` | `int` |

### Stream events

| Type | Fields |
| ---- | ------ |
| `StdoutStreamEvent` | `type: "stdout"`, `data: str` |
| `StderrStreamEvent` | `type: "stderr"`, `data: str` |
| `ExitStreamEvent` | `type: "exit"`, `exit_code: int` |

`ExecStreamEvent = StdoutStreamEvent | StderrStreamEvent | ExitStreamEvent`

### `ProcessStatus`

| Field | Type | Required |
| ----- | ---- | -------- |
| `process_id` | `str` | yes |
| `state` | `ProcessState` (`"running"` \| `"exited"`) | yes |
| `exit_code` | `int \| None` | no |
| `started_at` | `int` | yes (Unix timestamp) |

### `ProcessInfo`

Extends `ProcessStatus` with the command that was started.

| Field | Type | Required |
| ----- | ---- | -------- |
| `name` | `str` | yes |
| `args` | `list[str]` | yes |
| `cwd` | `str \| None` | no |

### `ProcessLogEntry`

| Field | Type | Required |
| ----- | ---- | -------- |
| `stream` | `"stdout" \| "stderr"` | yes |
| `data` | `str` | yes |

### `ProcessLogsPage`

| Field | Type | Required |
| ----- | ---- | -------- |
| `entries` | `list[ProcessLogEntry]` | yes |
| `cursor` | `int` | yes |
| `dropped` | `bool` | yes |
| `state` | `ProcessState` | yes |

`ProcessLogEvent` is the same union as `ExecStreamEvent` (`stdout` / `stderr` / `exit`).

### `Signal`

POSIX signal numbers for `kill` and `kill_all`. Default on the wire is SIGTERM
(`Signal.TERM`); omitted only when `signal` is `None` (explicit `Signal.TERM`
sends `15`).

| Constant | Value |
| -------- | ----- |
| `Signal.HUP` | `1` |
| `Signal.INT` | `2` |
| `Signal.QUIT` | `3` |
| `Signal.KILL` | `9` |
| `Signal.TERM` | `15` |


## Errors

All SDK errors inherit from `NeevAIError`. Import from `neevai` or `neevai.errors`.

| Class | When raised |
| ----- | ----------- |
| `APIConnectionError` | DNS, connection reset, unreachable host |
| `APITimeoutError` | Request exceeded `timeout_ms` (subclass of `APIConnectionError`) |
| `APIError` | Any non-2xx HTTP response |
| `BadRequestError` | HTTP 400 |
| `AuthenticationError` | HTTP 401 |
| `PermissionDeniedError` | HTTP 403 |
| `NotFoundError` | HTTP 404 |
| `ConflictError` | HTTP 409 |
| `PreconditionFailedError` | HTTP 412 |
| `TooEarlyError` | HTTP 425 (not ready yet, such as an agent still provisioning) |
| `RateLimitError` | HTTP 429 |
| `DeadlineExceededError` | HTTP 504 |
| `InternalServerError` | HTTP 5xx |
| `ServiceUnavailableError` | HTTP 503 — retry shortly (subclass of `InternalServerError`) |

`APIError` attributes: `status_code`, `body`, `code`, `scope`, `details`, `request_id`,
`request_method`, `request_url`. `code` is the machine-readable classification (for
example `not_found`, `validation_error`, `sandbox_quota_exceeded`); branch on it rather
than on the message text, which may be reworded. `scope` names the limit a quota
refusal hit (`organization` or `project`). `str(err)` carries the readable message.

Sandbox runtime exec errors are mapped to the same hierarchy via gRPC-style reason codes.

```python
from neevai import NeevAI
from neevai.errors import NeevAIError, NotFoundError, AuthenticationError

try:
    with NeevAI() as client:
        client.sandboxes.get("00000000-0000-0000-0000-000000000000")
except NotFoundError as e:
    print(f"404 — code={e.code}, request_id={e.request_id}")
except AuthenticationError:
    print("Check NEEV_API_KEY")
except NeevAIError as e:
    print(f"SDK error: {e}")
```


## Pagination types

Returned from `list()` methods; not exported at package root.

### `SandboxPage` / `AsyncSandboxPage`

| Field | Type |
| ----- | ---- |
| `items` | `list[Sandbox]` or `list[AsyncSandbox]` |
| `total` | `int` |
| `page` | `int` |
| `limit` | `int` |

### `TemplatePage` / `AsyncTemplatePage`

| Field | Type |
| ----- | ---- |
| `items` | `list[SandboxTemplate]` |
| `total` | `int` |
| `page` | `int` |
| `limit` | `int` |

### `AgentPage` / `AsyncAgentPage`

| Field | Type |
| ----- | ---- |
| `items` | `list[Agent]` or `list[AsyncAgent]` |
| `total` | `int` |
| `page` | `int` |
| `limit` | `int` |

### `AgentTemplatePage` / `AsyncAgentTemplatePage`

| Field | Type |
| ----- | ---- |
| `items` | `list[AgentTemplate]` |
| `total` | `int` |
| `page` | `int` |
| `limit` | `int` |

List methods for agents and agent templates omit `page`/`limit` from the query
when unset (server defaults apply).


## Sync/async parity

Every sync public API has an async equivalent with matching semantics.

| Sync | Async | Notes |
| ---- | ----- | ----- |
| `NeevAI` | `AsyncNeevAI` | |
| `NeevAI.close()` | `AsyncNeevAI.aclose()` | Naming differs by convention |
| `Sandboxes.*` | `AsyncSandboxes.*` | Add `await` |
| `Agents.*` | `AsyncAgents.*` | Add `await` |
| `AgentTemplates.*` | `AsyncAgentTemplates.*` | Add `await` |
| `Templates.*` | `AsyncTemplates.*` | Add `await` |
| `Sandbox.*` | `AsyncSandbox.*` | Add `await` on methods |
| `Agent.*` | `AsyncAgent.*` | Add `await` on methods |
| `Sandbox.exec_stream` | `AsyncSandbox.exec_stream` | `async for` instead of `for` |
| `SandboxConnection.close()` | `AsyncSandboxConnection.aclose()` | Naming differs |
| `SandboxFiles.*` | `AsyncSandboxFiles.*` | Add `await` |
| `SandboxProcesses.*` | `AsyncSandboxProcesses.*` | Add `await` |
| `Process.*` | `AsyncProcess.*` | Add `await`; `follow` uses `async for` |
| `Process.follow()` | `AsyncProcess.follow()` | `async for` instead of `for` |
| `RawClient.request` | `AsyncRawClient.request` | Add `await` |
| `SandboxTools.*` | `AsyncSandboxTools.*` | Add `await` on tool methods and `call`; `names()` is sync |

No sync-only or async-only public methods. Pagination types mirror each other
(`SandboxPage` / `AsyncSandboxPage`, `TemplatePage` / `AsyncTemplatePage`,
`AgentPage` / `AsyncAgentPage`, `AgentTemplatePage` / `AsyncAgentTemplatePage`).


## Symbol index by module

Compact reviewer index. Each symbol should also appear in
[`example-coverage.md`](./example-coverage.md).

### Client (`client.py`)

| Symbol | Kind | Description |
| ------ | ---- | ----------- |
| `NeevAI` | class | Sync platform client; exposes `.sandboxes`, `.agents`, `.agent_templates`, `.templates`, `.raw` |
| `NeevAI.__init__` | method | `api_key`, `org_id`, `project_id`, `timeout_ms`, `max_retries`, `client` |
| `NeevAI.close` | method | Release HTTP transport |
| `AsyncNeevAI` | class | Async platform client |
| `AsyncNeevAI.aclose` | method | Release async HTTP transport |

### Sandboxes resource (`resources/sandboxes.py`)

| Symbol | Kind | Returns |
| ------ | ---- | ------- |
| `Sandboxes.create` | method | `Sandbox` |
| `Sandboxes.list` | method | `SandboxPage` |
| `Sandboxes.get` | method | `Sandbox` |
| `Sandboxes.update` | method | `Sandbox` (in-place resize / egress) |
| `Sandboxes.pause` | method | `Sandbox` |
| `Sandboxes.resume` | method | `Sandbox` |
| `Sandboxes.delete` | method | `None` |
| `Sandboxes.metrics` | method | `SandboxMetricsResponse` |
| `Sandboxes.audit` | method | `AuditTrail` |
| `Sandboxes.keepalive` / `.update_timeout` | methods | `Sandbox` |
| `Sandboxes.expose_port` / `.list_ports` / `.revoke_port` / `.get_port_url` | methods | `SandboxPort` / `list[SandboxPort]` / `None` / `str` |
| `Sandboxes.create_snapshot` | method | `Snapshot` |
| `Sandboxes.list_snapshots` | method | `list[Snapshot]` |
| `Sandboxes.get_snapshot` | method | `Snapshot` |
| `Sandboxes.wait_for_snapshot` | method | `Snapshot` |
| `Sandboxes.delete_snapshot` | method | `None` |
| `Sandboxes.rollback` | method | `Sandbox` |
| `Sandboxes.fork` | method | `Sandbox` |
| `AsyncSandboxes.*` | methods | Same as sync with `await`; returns `AsyncSandbox` / `AsyncSandboxPage` |

### Templates resource (`resources/templates.py`)

| Symbol | Kind | Returns |
| ------ | ---- | ------- |
| `Templates.list` | method | `TemplatePage` |
| `Templates.get` | method | `SandboxTemplate` |
| `AsyncTemplates.*` | methods | Same as sync with `await` |

### Agents resource (`resources/agents.py`)

| Symbol | Kind | Returns |
| ------ | ---- | ------- |
| `Agents.create` | method | `Agent` |
| `Agents.list` | method | `AgentPage` |
| `Agents.get` | method | `Agent` |
| `Agents.update` | method | `Agent` (empty body guard) |
| `Agents.pause` / `.resume` | methods | `Agent` |
| `Agents.delete` | method | `None` |
| `Agents.get_sandbox` | method | `Sandbox` |
| `Agents.keepalive` / `.rollback` | methods | `Agent` |
| `Agents.create_snapshot` / `.list_snapshots` | methods | `Snapshot` / `list[Snapshot]` |
| `Agents.fork` | method | `Agent` (the new agent) |
| `Agents.expose_port` / `.list_ports` / `.revoke_port` / `.get_port_url` | methods | `SandboxPort` / `list[SandboxPort]` / `None` / `str` |
| `Agents.audit` | method | `AuditTrail` |
| `AsyncAgents.*` | methods | Same as sync with `await` |

### Agent templates resource (`resources/agent_templates.py`)

| Symbol | Kind | Returns |
| ------ | ---- | ------- |
| `AgentTemplates.list` | method | `AgentTemplatePage` |
| `AgentTemplates.get` | method | `AgentTemplate` |
| `AsyncAgentTemplates.*` | methods | Same as sync with `await` |

### Agent handle (`handles/agent.py`)

| Symbol | Kind | Notes |
| ------ | ---- | ----- |
| `Agent.id`, `.name`, `.status`, `.sandbox_id`, `.agent_template_id` | properties | `status` is `str` |
| `Agent.data` / `.to_json` | property / method | JSON-serializable dict |
| `Agent.refresh` | method | Re-fetch from the API |
| `Agent.wait_until_ready` | method | Poll until `Ready`; timing validation |
| `Agent.sandbox` | method | Backing `Sandbox` handle |
| `Agent.update` / `.pause` / `.resume` / `.delete` | methods | Scope-threaded |
| `Agent.keepalive` / `.rollback` / `.audit` | methods | Scope-threaded |
| `Agent.snapshot` / `.snapshots` / `.fork` | methods | `Snapshot` / `list[Snapshot]` / new `Agent` |
| `Agent.expose_port` / `.list_ports` / `.revoke_port` / `.get_url` | methods | Preview ports |
| `Agent.idle_timeout_seconds` | property | `int \| None` |
| `AsyncAgent.*` | mirror | Same surface with `await` |

### Sandbox handle (`handles/sandbox.py`)

| Symbol | Kind | Notes |
| ------ | ---- | ----- |
| `Sandbox.id`, `.name`, `.phase`, `.connect_url` | properties | `phase` is `str` (any API phase string) |
| `Sandbox.data` | property | `dict[str, Any]` snapshot |
| `Sandbox.to_json` | method | JSON-serializable dict |
| `Sandbox.refresh` | method | Re-fetch from the API → `Sandbox` |
| `Sandbox.update` | method | In-place resize / egress re-scope → `Sandbox` |
| `Sandbox.wait_until_ready` | method | Poll until `Ready` |
| `Sandbox.pause` / `.resume` | methods | Return updated `Sandbox` |
| `Sandbox.snapshot` / `.snapshots` | methods | `Snapshot` / `list[Snapshot]` |
| `Sandbox.rollback` / `.fork` | methods | `Sandbox` (rollback updates in place) |
| `Sandbox.delete` | method | `None` |
| `Sandbox.metrics` | method | `SandboxMetricsResponse` |
| `Sandbox.audit` | method | `AuditTrail` |
| `Sandbox.addressable` | property | `bool`; `wait_until_ready` also waits for it |
| `Sandbox.last_crash` | property | `SandboxLastCrash \| None` |
| `Sandbox.keepalive` / `.update_timeout` | methods | Return updated `Sandbox` |
| `Sandbox.expose_port` / `.list_ports` / `.revoke_port` / `.get_url` | methods | Preview ports |
| `Sandbox.exec` | method | `ExecResult` |
| `Sandbox.exec_stream` | method | `Iterator[ExecStreamEvent]` |
| `Sandbox.files` | property | `SandboxFiles` |
| `Sandbox.processes` | property | `SandboxProcesses` |
| `AsyncSandbox.*` | mirror | Same surface with `await` / `async for` |

### Processes (`runtime/processes.py`)

| Symbol | Kind | Returns / notes |
| ------ | ---- | --------------- |
| `SandboxProcesses.start` | method | `Process` |
| `SandboxProcesses.get` | method | `ProcessStatus` (`wait=True` blocks until exit) |
| `SandboxProcesses.list` | method | `list[ProcessInfo]` |
| `SandboxProcesses.kill` | method | `bool` (`signalled`) |
| `SandboxProcesses.kill_all` | method | `int` (`signalled_count`) |
| `SandboxProcesses.logs` | method | `ProcessLogsPage` |
| `SandboxProcesses.follow` | method | `Iterator[ProcessLogEvent]` |
| `Process.id`, `.state`, `.exit_code`, `.started_at` | properties | from cached `ProcessStatus` |
| `Process.status` | method | `ProcessStatus` (refresh, `wait=False`) |
| `Process.wait` | method | `ProcessStatus` (blocks until exit) |
| `Process.kill` | method | `bool` |
| `Process.logs` | method | `ProcessLogsPage` |
| `Process.follow` | method | `Iterator[ProcessLogEvent]` |
| `AsyncSandboxProcesses.*` | methods | Same as sync with `await` |
| `AsyncProcess.*` | methods | Same as sync with `await`; `follow` is `async for` |

### Sandbox runtime (`runtime/connection.py`)

| Symbol | Kind | Notes |
| ------ | ---- | ----- |
| `SandboxConnection.exec` | method | `ExecResult` |
| `SandboxConnection.exec_stream` | method | `Iterator[ExecStreamEvent]` |
| `SandboxConnection.processes` | property | `SandboxProcesses` |
| `SandboxConnection.close` | method | `None` |
| `SandboxFiles.write` | method | `dict[str, int]` (`bytes_written`) |
| `SandboxFiles.read` | method | `bytes` |
| `SandboxFiles.read_text` | method | `str` |
| `SandboxFiles.upload` / `.upload_file` | methods | `dict[str, int]` (`bytes_written`) |
| `SandboxFiles.download_file` | method | `{"bytes_written": int}` |
| `SandboxFiles.list` | method | `list[FileEntry]` |
| `SandboxFiles.stat` / `.exists` / `.mkdir` / `.move` / `.remove` / `.watch` | methods | `FileEntry` / `bool` / `FileEntry` / `FileEntry` / `None` / `Iterator[WatchEvent]` |
| `AsyncSandboxConnection.*` | mirror | `.aclose()` instead of `.close()` |
| `AsyncSandboxFiles.*` | mirror | Add `await` |

### Agent tools (`agent_tools/`)

| Symbol | Kind | Notes |
| ------ | ---- | ----- |
| `SandboxTools` / `AsyncSandboxTools` | class | Tool contract bound to a `Sandbox` / `AsyncSandbox` |
| `DESCRIPTIONS` | constant | `Mapping[str, str]`, read-only |
| `TITLES` | constant | `Mapping[str, str]`, read-only |
| `PARAMETERS` | constant | `Mapping[str, Mapping[str, Any]]`, read-only |
| `ToolName` | type alias | `Literal` of the seventeen tool names |
| `ToolResult` | type alias | Union of the result types |
| `ToolSpec` | frozen dataclass | One tool for a framework adapter, from `specs()` |
| `FatalGuard` / `FATAL_RESULT` / `FATAL_ERROR` | class / constants | Stops a run at the first exception; the fixed, read-only error result and its text |
| `neevai.agent_tools.claude` / `.openai_agents` / `.langchain` | modules | `to_claude` / `to_openai_agents` / `to_langchain` |
| `ToolErrorResult`, `RunCommandToolResult`, `WriteFileToolResult`, `ReadFileToolResult`, `ExposePortToolResult`, `CheckpointToolResult`, `RollbackToolResult`, `StartProcessToolResult`, `ReadProcessOutputToolResult`, `StopProcessToolResult`, `StatPathToolResult`, `MovePathToolResult`, `DeletePathToolResult`, `ListProcessesToolResult`, `ListedProcess`, `ComputerScreenshotToolResult`, `ComputerClickToolResult`, `ComputerInputToolResult`, `ComputerCursorPositionToolResult`, `ComputerWindowsToolResult`, `ComputerWindowInfo`, `ComputerImage`, `ComputerChangedRegion` | `TypedDict` | Tool results |

### Raw client (`transport/lifecycle.py`)

| Symbol | Kind | Notes |
| ------ | ---- | ----- |
| `RawClient.request` | method | Untyped API |
| `AsyncRawClient.request` | method | Async variant |


## Contract notes

- `ResponseValidationError` in `neevai._parse` is **internal** — not public API.
- Sandboxes and agents can be addressed by id or by name wherever an id is accepted;
  handles always carry the UUID `id`.
- `APIError.code` is the machine-readable classification from the response (or the
  sandbox runtime's reason code); it is `None` when a response carries only the
  deprecated `error` text.
- `Scope` is exported from both `neevai` and `neevai.types` intentionally.
- Pagination types are public but not in top-level `__all__`.
- Client env vars: `NEEV_API_KEY`, `NEEV_ORG_ID` and `NEEV_PROJECT_ID`.
- Sandbox create uses `sandbox_template_id` in params (not `template_id`).
- `Sandbox.pause()` / `.resume()` return updated handles (not `None`).
- `connect_url` is a property on `Sandbox`, not a method.
- File, exec, and process paths are relative to the workspace or absolute within it; paths outside it are rejected
  on file APIs.
- Supervised processes use `sandbox.processes` (or `SandboxConnection.processes`)
  against `{connect_url}/v1/processes/*` with no transport retries. Wait for
  `connect_url`, `phase == "Ready"`, and a successful `processes.list()` probe
  before `start` — see [Processes API](#processes-api).
- Snapshot create returns `Pending` immediately; `wait_for_snapshot` waits until `Ready`.
- To recover into a new sandbox, prefer `sandboxes.create({..., "restore": snapshot_id})`
  over in-place `rollback()`, which can come back with an empty workspace. `from_snapshot` is a deprecated alias for the create `restore` field.
- `rollback()`, `pause()`, and `resume()` invalidate the cached runtime connection
  on the handle; call `wait_until_ready()` again before file/exec/process operations when
  needed.
