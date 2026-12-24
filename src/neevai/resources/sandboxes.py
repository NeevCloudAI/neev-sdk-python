from __future__ import annotations

import asyncio
import builtins
import math
import time
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any
from uuid import UUID

import httpx

from neevai._audit import AuditActorType, AuditStatus, audit_query
from neevai._egress import build_egress, prepare_update_body
from neevai._parse import coerce_model, coerce_params
from neevai.errors import NeevAIError
from neevai.generated.aiagent import SandboxPortList
from neevai.types import (
    AuditTrail,
    CreateSandboxParams,
    CreateSnapshotParams,
    Handoff,
    SandboxData,
    SandboxListResponse,
    SandboxMetricsResponse,
    SandboxPhase,
    SandboxPort,
    Snapshot,
    SnapshotListResponse,
    UpdateSandboxParams,
    UpdateSandboxTimeoutParams,
)

# Defaults for get_url's wait: overall budget and delay between preview-URL probes.
DEFAULT_PORT_WAIT_TIMEOUT_MS = 60_000
DEFAULT_PORT_POLL_INTERVAL_MS = 2_000

# Set by the edge proxy on a response that came from the sandbox, never on one it answered itself.
_UPSTREAM_HEADER = "x-envoy-upstream-service-time"


def _routed(resp: httpx.Response) -> bool:
    """True for any status but the edge's own 403/404; an app's own 403/404 carries the mark."""
    if _UPSTREAM_HEADER in resp.headers:
        return True
    return resp.status_code not in (403, 404)


def _preview_url_reachable(url: str, timeout_ms: float) -> bool:
    """Probes a preview URL; True once it is reachable (see :func:`_routed`)."""
    try:
        resp = httpx.get(url, follow_redirects=False, timeout=timeout_ms / 1000.0)
    except (httpx.HTTPError, httpx.InvalidURL):
        # Connection error, DNS failure, timeout, or a malformed URL — not routable yet.
        return False
    return _routed(resp)


async def _apreview_url_reachable(url: str, timeout_ms: float) -> bool:
    """Async variant of :func:`_preview_url_reachable`."""
    try:
        async with httpx.AsyncClient() as client:
            resp = await client.get(url, follow_redirects=False, timeout=timeout_ms / 1000.0)
    except (httpx.HTTPError, httpx.InvalidURL):
        return False
    return _routed(resp)


def _validate_wait_args(timeout_ms: int, poll_interval_ms: int) -> None:
    """Rejects non-positive wait budgets before the polling loop starts."""
    if timeout_ms <= 0:
        raise NeevAIError(f"get_url: timeout_ms must be a positive number (got {timeout_ms}).")
    if poll_interval_ms <= 0:
        raise NeevAIError(
            f"get_url: poll_interval_ms must be a positive number (got {poll_interval_ms})."
        )


def _wait_for_preview_url(url: str, timeout_ms: int, poll_interval_ms: int) -> None:
    """Polls a preview URL until it is reachable; raises on timeout."""
    _validate_wait_args(timeout_ms, poll_interval_ms)
    deadline = (time.time() * 1000.0) + timeout_ms
    while True:
        remaining = deadline - (time.time() * 1000.0)
        if remaining <= 0:
            raise NeevAIError(f"Preview URL {url} was not routable within {timeout_ms}ms.")
        # Bound each probe to the remaining budget so a stalled request can't outlast the deadline.
        if _preview_url_reachable(url, remaining):
            return
        wait = min(poll_interval_ms, deadline - (time.time() * 1000.0))
        if wait > 0:
            time.sleep(wait / 1000.0)


async def _await_for_preview_url(url: str, timeout_ms: int, poll_interval_ms: int) -> None:
    """Async variant of :func:`_wait_for_preview_url`."""
    _validate_wait_args(timeout_ms, poll_interval_ms)
    deadline = (time.time() * 1000.0) + timeout_ms
    while True:
        remaining = deadline - (time.time() * 1000.0)
        if remaining <= 0:
            raise NeevAIError(f"Preview URL {url} was not routable within {timeout_ms}ms.")
        if await _apreview_url_reachable(url, remaining):
            return
        wait = min(poll_interval_ms, deadline - (time.time() * 1000.0))
        if wait > 0:
            await asyncio.sleep(wait / 1000.0)


if TYPE_CHECKING:
    from neevai.client import AsyncNeevAI, NeevAI
    from neevai.handles.sandbox import AsyncSandbox, Sandbox


@dataclass
class SandboxPage:
    items: list[Sandbox]
    total: int
    page: int
    limit: int


@dataclass
class AsyncSandboxPage:
    items: list[AsyncSandbox]
    total: int
    page: int
    limit: int


def _prepare_create_params(
    client: NeevAI | AsyncNeevAI,
    params: CreateSandboxParams | Mapping[str, Any],
    allow_internet: bool | None = None,
    allow_egress: list[str] | None = None,
    labels: Mapping[str, str] | None = None,
) -> CreateSandboxParams:
    if isinstance(params, Mapping):
        raw: dict[str, Any] = dict(params)
    else:
        raw = params.model_dump(exclude_unset=True)
    if labels is not None:
        # Refuse two sources rather than silently dropping one.
        if raw.get("labels") is not None:
            raise NeevAIError("Pass `labels` either in `params` or as a keyword, not both.")
        raw["labels"] = dict(labels)
    # Translate the allow_internet/allow_egress convenience into the egress policy,
    # unless the caller already set an explicit egress (which takes precedence).
    if raw.get("egress") is None:
        egress = build_egress(allow_internet, allow_egress)
        if egress is not None:
            raw["egress"] = egress
    return coerce_params(CreateSandboxParams, raw)


def _prepare_create_snapshot_body(
    params: CreateSnapshotParams | Mapping[str, Any] | None,
) -> dict[str, Any]:
    if params is None:
        raw: dict[str, Any] = {}
    elif isinstance(params, Mapping):
        raw = dict(params)
    else:
        raw = params.model_dump(exclude_unset=True)
    body = coerce_params(CreateSnapshotParams, raw).model_dump(exclude_unset=True)
    return body


def _prepare_timeout_body(
    params: UpdateSandboxTimeoutParams | Mapping[str, Any],
) -> dict[str, Any]:
    """Normalize + validate a timeout-window update body.

    Only fields the caller actually set are serialized. Omit a window to leave it
    unchanged; send ``0`` to turn it off. Validation (e.g. an out-of-enum ``on_idle``)
    happens here, before any HTTP call.
    """
    if isinstance(params, Mapping):
        raw: dict[str, Any] = dict(params)
    else:
        raw = params.model_dump(exclude_unset=True)
    # mode="json" renders the on_idle enum as its string value; a plain model_dump
    # would leave a non-JSON-serializable enum member the transport can't encode.
    return coerce_params(UpdateSandboxTimeoutParams, raw).model_dump(
        mode="json", exclude_unset=True
    )


def _list_query(
    page: int | None,
    limit: int | None,
    name: str | None,
    status: SandboxPhase | None,
    sandbox_id: str | None,
    labels: Mapping[str, str] | None = None,
) -> dict[str, Any]:
    """Build the listSandboxes query, omitting any pagination arg or filter left unset."""
    query: dict[str, Any] = {}
    if page is not None:
        query["page"] = page
    if limit is not None:
        query["limit"] = limit
    if name is not None:
        query["name"] = name
    if status is not None:
        query["status"] = status
    if sandbox_id is not None:
        query["sandbox_id"] = sandbox_id
    if labels:
        # Sent as repeated ``label=key=value`` params; the server requires all to match.
        query["label"] = [f"{k}={v}" for k, v in labels.items()]
    return query


# Capturing a snapshot can take minutes, so it waits longer than a sandbox readiness wait.
DEFAULT_SNAPSHOT_WAIT_TIMEOUT_MS = 300_000
DEFAULT_SNAPSHOT_POLL_INTERVAL_MS = 2_000


def check_snapshot_wait(timeout_ms: float, poll_interval_ms: float) -> None:
    """Raises NeevAIError unless both snapshot-wait timings are positive and finite."""
    # A zero, negative or NaN timing would spin a near-zero-delay poll or never time out.
    for name, value in (("timeout_ms", timeout_ms), ("poll_interval_ms", poll_interval_ms)):
        if not value > 0 or value == float("inf"):
            raise NeevAIError(f"wait_for_snapshot: {name} must be a positive number (got {value}).")


def _snapshot_done(snapshot: Snapshot, snapshot_id: str | UUID) -> bool:
    if snapshot.status == "Ready":
        return True
    if snapshot.status == "Failed":
        reason = f": {snapshot.error_message}" if snapshot.error_message else ""
        raise NeevAIError(f"Snapshot {snapshot_id} failed to capture{reason}.")
    return False


def _snapshot_timeout(snapshot: Snapshot, snapshot_id: str | UUID, timeout_ms: float) -> str:
    status = getattr(snapshot.status, "value", snapshot.status)
    return f"Snapshot {snapshot_id} was not Ready within {timeout_ms}ms (status: {status})."


# The longest the server holds one handoff wait call, and the wait asked for with no deadline.
_MAX_HANDOFF_WAIT_S = 25
_DEFAULT_HANDOFF_WAIT_S = 20


def _handoffs_path(client: Any, id: str, org_id: str | None, project_id: str | None) -> str:
    scope = client._resolve_scope(org_id=org_id, project_id=project_id)
    return f"/api/v1beta1/orgs/{scope.org_id}/projects/{scope.project_id}/sandboxes/{id}/handoffs"


def _handoff_deadline(timeout_ms: int | None) -> float | None:
    if timeout_ms is None:
        return None
    if isinstance(timeout_ms, bool) or not math.isfinite(timeout_ms) or timeout_ms < 0:
        raise NeevAIError(
            f"wait_for_handoff: timeout_ms must be a non-negative, finite number (got {timeout_ms})."
        )
    return time.monotonic() + timeout_ms / 1000.0


def _handoff_wait_s(deadline: float | None) -> int:
    if deadline is None:
        return _DEFAULT_HANDOFF_WAIT_S
    left = deadline - time.monotonic()
    return max(1, min(_MAX_HANDOFF_WAIT_S, math.ceil(left)))


class Sandboxes:
    """Operations on the /sandboxes API endpoint (synchronous)."""

    def __init__(self, client: NeevAI):
        self._client = client

    def create(
        self,
        params: CreateSandboxParams | Mapping[str, Any],
        org_id: str | None = None,
        project_id: str | None = None,
        *,
        allow_internet: bool | None = None,
        allow_egress: list[str] | None = None,
        labels: Mapping[str, str] | None = None,
    ) -> Sandbox:
        """Creates a new sandbox in the resolved project context.

        Egress is deny-all by default. ``allow_internet=True`` opens all egress
        (0.0.0.0/0 and ::/0); ``allow_egress`` allows specific hosts (FQDN or CIDR). An
        explicit ``egress`` in ``params`` takes precedence over both. ``labels`` tags the
        sandbox with key-value pairs that ``list(labels=...)`` can filter on.
        """
        from neevai.handles.sandbox import Sandbox

        scope = self._client._resolve_scope(org_id=org_id, project_id=project_id)
        path = f"/api/v1beta1/orgs/{scope.org_id}/projects/{scope.project_id}/sandboxes"

        body = _prepare_create_params(
            self._client,
            params,
            allow_internet=allow_internet,
            allow_egress=allow_egress,
            labels=labels,
        )
        raw = self._client._transport.request(
            "POST",
            path,
            body=body.model_dump(mode="json", exclude_unset=True),
        )
        data = coerce_model(SandboxData, raw)
        return Sandbox(self, data, scope)

    def list(
        self,
        page: int | None = None,
        limit: int | None = None,
        name: str | None = None,
        status: SandboxPhase | None = None,
        sandbox_id: str | None = None,
        org_id: str | None = None,
        project_id: str | None = None,
        *,
        labels: Mapping[str, str] | None = None,
    ) -> SandboxPage:
        """Lists sandboxes in the resolved project context with pagination.

        The optional filters combine with AND: ``name`` is a case-insensitive
        substring match, ``status`` is an exact lifecycle-phase match, and
        ``sandbox_id`` narrows to a single sandbox. ``labels`` keeps only sandboxes
        carrying every given key-value pair. Each is omitted when unset.
        """
        from neevai.handles.sandbox import Sandbox

        scope = self._client._resolve_scope(org_id=org_id, project_id=project_id)
        path = f"/api/v1beta1/orgs/{scope.org_id}/projects/{scope.project_id}/sandboxes"

        query = _list_query(page, limit, name, status, sandbox_id, labels)

        raw = self._client._transport.request("GET", path, query=query)
        page_data = coerce_model(SandboxListResponse, raw)
        wrapped_items = [Sandbox(self, item, scope) for item in page_data.items]
        return SandboxPage(
            items=wrapped_items,
            total=page_data.total,
            page=page_data.page,
            limit=page_data.limit,
        )

    def get(
        self,
        id: str,
        org_id: str | None = None,
        project_id: str | None = None,
    ) -> Sandbox:
        """Retrieves details of a specific sandbox by its id or its name.

        Names are unique within a project, so either identifies one sandbox.
        """
        from neevai.handles.sandbox import Sandbox

        scope = self._client._resolve_scope(org_id=org_id, project_id=project_id)
        path = f"/api/v1beta1/orgs/{scope.org_id}/projects/{scope.project_id}/sandboxes/{id}"

        raw = self._client._transport.request("GET", path)
        data = coerce_model(SandboxData, raw)
        return Sandbox(self, data, scope)

    def update(
        self,
        id: str,
        params: UpdateSandboxParams | Mapping[str, Any],
        org_id: str | None = None,
        project_id: str | None = None,
        *,
        allow_internet: bool | None = None,
        allow_egress: builtins.list[str] | None = None,
    ) -> Sandbox:
        """Updates a running sandbox in place (``resources``, egress or ``execution_trace``).

        ``resources`` (cpu/memory) are resized on the running sandbox without a
        restart; ``disk_gb`` is not resizable in place and is rejected by the server if
        changed. ``egress`` replaces the policy in full and takes effect for new
        connections with no restart. ``allow_internet=True`` opens all egress
        (0.0.0.0/0 and ::/0); ``allow_egress`` allows specific hosts (FQDN or CIDR); an
        explicit ``egress`` in ``params`` takes precedence. ``egress_add`` /
        ``egress_remove`` edit the existing allow-list in place instead, leaving other
        rules untouched (removals apply first, so one call can swap a host); they cannot
        be combined with ``egress`` or the convenience flags. ``execution_trace``
        turns recording of every program the sandbox runs off (False) or back on (True),
        with no restart. At least one of ``resources``, ``egress``, ``egress_add``,
        ``egress_remove`` or ``execution_trace`` must result.
        """
        from neevai.handles.sandbox import Sandbox

        scope = self._client._resolve_scope(org_id=org_id, project_id=project_id)
        path = f"/api/v1beta1/orgs/{scope.org_id}/projects/{scope.project_id}/sandboxes/{id}"
        body = prepare_update_body(
            UpdateSandboxParams, params, allow_internet=allow_internet, allow_egress=allow_egress
        )
        raw = self._client._transport.request("PATCH", path, body=body)
        data = coerce_model(SandboxData, raw)
        return Sandbox(self, data, scope)

    def pause(
        self,
        id: str,
        *,
        org_id: str | None = None,
        project_id: str | None = None,
    ) -> Sandbox:
        """Pauses a sandbox, keeping its state; its phase becomes Paused."""
        from neevai.handles.sandbox import Sandbox

        scope = self._client._resolve_scope(org_id=org_id, project_id=project_id)
        path = f"/api/v1beta1/orgs/{scope.org_id}/projects/{scope.project_id}/sandboxes/{id}/pause"

        raw = self._client._transport.request("POST", path, body={})
        data = coerce_model(SandboxData, raw)
        return Sandbox(self, data, scope)

    def resume(
        self,
        id: str,
        org_id: str | None = None,
        project_id: str | None = None,
    ) -> Sandbox:
        """Resumes a paused sandbox, moving it back towards Ready."""
        from neevai.handles.sandbox import Sandbox

        scope = self._client._resolve_scope(org_id=org_id, project_id=project_id)
        path = f"/api/v1beta1/orgs/{scope.org_id}/projects/{scope.project_id}/sandboxes/{id}/resume"

        raw = self._client._transport.request("POST", path)
        data = coerce_model(SandboxData, raw)
        return Sandbox(self, data, scope)

    def keepalive(
        self,
        id: str,
        org_id: str | None = None,
        project_id: str | None = None,
    ) -> Sandbox:
        """Resets a sandbox's idle timer, keeping a busy sandbox running."""
        from neevai.handles.sandbox import Sandbox

        scope = self._client._resolve_scope(org_id=org_id, project_id=project_id)
        path = (
            f"/api/v1beta1/orgs/{scope.org_id}/projects/{scope.project_id}/sandboxes/{id}/keepalive"
        )
        raw = self._client._transport.request("POST", path)
        data = coerce_model(SandboxData, raw)
        return Sandbox(self, data, scope)

    def update_timeout(
        self,
        id: str,
        params: UpdateSandboxTimeoutParams | Mapping[str, Any],
        org_id: str | None = None,
        project_id: str | None = None,
    ) -> Sandbox:
        """Changes a sandbox's idle/lifetime windows.

        Only the windows present in ``params`` change; omit a field to leave it as-is.
        Send ``0`` to turn a window off, so no limit applies. (An explicit ``None`` is
        accepted but the server treats it as "leave unchanged", the same as omitting it.)
        """
        from neevai.handles.sandbox import Sandbox

        scope = self._client._resolve_scope(org_id=org_id, project_id=project_id)
        path = (
            f"/api/v1beta1/orgs/{scope.org_id}/projects/{scope.project_id}/sandboxes/{id}/timeout"
        )
        raw = self._client._transport.request("PUT", path, body=_prepare_timeout_body(params))
        data = coerce_model(SandboxData, raw)
        return Sandbox(self, data, scope)

    def delete(
        self,
        id: str,
        org_id: str | None = None,
        project_id: str | None = None,
    ) -> None:
        """Deletes a sandbox permanently."""
        scope = self._client._resolve_scope(org_id=org_id, project_id=project_id)
        path = f"/api/v1beta1/orgs/{scope.org_id}/projects/{scope.project_id}/sandboxes/{id}"

        self._client._transport.request("DELETE", path)

    def metrics(
        self,
        id: str,
        from_: str | None = None,
        to: str | None = None,
        step: str | None = None,
        org_id: str | None = None,
        project_id: str | None = None,
    ) -> SandboxMetricsResponse:
        """Queries the live health metrics for a sandbox."""
        scope = self._client._resolve_scope(org_id=org_id, project_id=project_id)
        path = (
            f"/api/v1beta1/orgs/{scope.org_id}/projects/{scope.project_id}/sandboxes/{id}/metrics"
        )

        query: dict[str, Any] = {}
        if from_ is not None:
            query["from"] = from_
        if to is not None:
            query["to"] = to
        if step is not None:
            query["step"] = step

        raw = self._client._transport.request("GET", path, query=query)
        return coerce_model(SandboxMetricsResponse, raw)

    def audit(
        self,
        id: str,
        *,
        from_: str | None = None,
        to: str | None = None,
        cursor: str | None = None,
        limit: int | None = None,
        operation: str | Sequence[str] | None = None,
        status: AuditStatus | None = None,
        actor_type: AuditActorType | Sequence[AuditActorType] | None = None,
        actor_uid: str | None = None,
        credential_uid: str | None = None,
        org_id: str | None = None,
        project_id: str | None = None,
    ) -> AuditTrail:
        """Reads one page of the audit trail for a sandbox.

        Each event in ``data`` is one call made inside the sandbox, newest first —
        terminal commands, SSH, process and file operations — with who made it
        (``actor``) and how it ended (``status``). Only program names are recorded,
        never their arguments. ``from_`` / ``to`` (RFC3339) default to the last 24
        hours; ``window_truncated`` is true when ``from_`` reaches past the retained
        trail. Filter with ``operation`` (one or several, such as ``"exec"``),
        ``status``, ``actor_type``, ``actor_uid`` or ``credential_uid``. Pass the
        previous page's ``next_cursor`` as ``cursor`` to read older events; no
        ``next_cursor`` means the window is exhausted.
        """
        scope = self._client._resolve_scope(org_id=org_id, project_id=project_id)
        path = f"/api/v1beta1/orgs/{scope.org_id}/projects/{scope.project_id}/sandboxes/{id}/audit"

        query = audit_query(
            from_=from_,
            to=to,
            cursor=cursor,
            limit=limit,
            operation=operation,
            status=status,
            actor_type=actor_type,
            actor_uid=actor_uid,
            credential_uid=credential_uid,
        )

        raw = self._client._transport.request("GET", path, query=query)
        return coerce_model(AuditTrail, raw)

    def expose_port(
        self,
        id: str,
        port: int,
        org_id: str | None = None,
        project_id: str | None = None,
        *,
        slug: str | None = None,
    ) -> SandboxPort:
        """Exposes a port for credential-free preview URLs and returns it with its URL.

        The URL needs no credential: its slug is the only thing gating it, so treat it
        as a secret. Omit ``slug`` and a random, unguessable one is generated. Passing a
        different ``slug`` (8 lowercase letters/digits) for an already exposed port
        replaces it and breaks the previous URL — use that to rotate a leaked URL.
        """
        scope = self._client._resolve_scope(org_id=org_id, project_id=project_id)
        path = f"/api/v1beta1/orgs/{scope.org_id}/projects/{scope.project_id}/sandboxes/{id}/ports"
        body: dict[str, Any] = {"port": port}
        if slug is not None:
            body["slug"] = slug
        raw = self._client._transport.request("POST", path, body=body)
        return coerce_model(SandboxPort, raw)

    def list_ports(
        self, id: str, org_id: str | None = None, project_id: str | None = None
    ) -> builtins.list[SandboxPort]:
        """Lists the ports currently exposed for this sandbox's preview URLs."""
        scope = self._client._resolve_scope(org_id=org_id, project_id=project_id)
        path = f"/api/v1beta1/orgs/{scope.org_id}/projects/{scope.project_id}/sandboxes/{id}/ports"
        raw = self._client._transport.request("GET", path)
        return coerce_model(SandboxPortList, raw).ports

    def revoke_port(
        self, id: str, port: int, org_id: str | None = None, project_id: str | None = None
    ) -> None:
        """Revokes a previously exposed preview port (revoking an unexposed port is a no-op)."""
        scope = self._client._resolve_scope(org_id=org_id, project_id=project_id)
        path = (
            f"/api/v1beta1/orgs/{scope.org_id}/projects/{scope.project_id}"
            f"/sandboxes/{id}/ports/{port}"
        )
        self._client._transport.request("DELETE", path)

    def get_port_url(
        self,
        id: str,
        port: int,
        wait_until_ready: bool = True,
        timeout_ms: int = DEFAULT_PORT_WAIT_TIMEOUT_MS,
        poll_interval_ms: int = DEFAULT_PORT_POLL_INTERVAL_MS,
        org_id: str | None = None,
        project_id: str | None = None,
        *,
        slug: str | None = None,
    ) -> str:
        """Exposes a port and returns its preview URL, waiting until it is routable by default.

        ``slug`` is forwarded to ``expose_port``: omit it for a random one.
        """
        exposed = self.expose_port(id, port, org_id=org_id, project_id=project_id, slug=slug)
        if not wait_until_ready:
            return exposed.preview_url
        _wait_for_preview_url(exposed.preview_url, timeout_ms, poll_interval_ms)
        return exposed.preview_url

    def create_snapshot(
        self,
        id: str,
        params: CreateSnapshotParams | Mapping[str, Any] | None = None,
        org_id: str | None = None,
        project_id: str | None = None,
    ) -> Snapshot:
        """Creates a snapshot of a sandbox (returns immediately with status Pending)."""
        scope = self._client._resolve_scope(org_id=org_id, project_id=project_id)
        path = (
            f"/api/v1beta1/orgs/{scope.org_id}/projects/{scope.project_id}/sandboxes/{id}/snapshots"
        )
        body = _prepare_create_snapshot_body(params)
        raw = self._client._transport.request("POST", path, body=body)
        return coerce_model(Snapshot, raw)

    def list_snapshots(
        self,
        id: str,
        page: int | None = None,
        limit: int | None = None,
        org_id: str | None = None,
        project_id: str | None = None,
    ) -> builtins.list[Snapshot]:
        """Lists snapshots taken from a sandbox."""
        scope = self._client._resolve_scope(org_id=org_id, project_id=project_id)
        path = (
            f"/api/v1beta1/orgs/{scope.org_id}/projects/{scope.project_id}/sandboxes/{id}/snapshots"
        )
        query: dict[str, Any] = {}
        if page is not None:
            query["page"] = page
        if limit is not None:
            query["limit"] = limit
        raw = self._client._transport.request("GET", path, query=query)
        page_data = coerce_model(SnapshotListResponse, raw)
        return list(page_data.items)

    def get_snapshot(
        self,
        snapshot_id: str | UUID,
        org_id: str | None = None,
        project_id: str | None = None,
    ) -> Snapshot:
        """Retrieves snapshot metadata by ID (project-scoped)."""
        scope = self._client._resolve_scope(org_id=org_id, project_id=project_id)
        path = (
            f"/api/v1beta1/orgs/{scope.org_id}/projects/{scope.project_id}/snapshots/{snapshot_id}"
        )
        raw = self._client._transport.request("GET", path)
        return coerce_model(Snapshot, raw)

    def wait_for_snapshot(
        self,
        snapshot_id: str | UUID,
        timeout_ms: int = DEFAULT_SNAPSHOT_WAIT_TIMEOUT_MS,
        poll_interval_ms: int = DEFAULT_SNAPSHOT_POLL_INTERVAL_MS,
        org_id: str | None = None,
        project_id: str | None = None,
    ) -> Snapshot:
        """Polls a snapshot until it is Ready and returns it.

        Raises:
            NeevAIError: the snapshot Failed, was not Ready within ``timeout_ms``, or a
                timing is not a positive number.
        """
        check_snapshot_wait(timeout_ms, poll_interval_ms)
        deadline = time.monotonic() * 1000.0 + timeout_ms
        while True:
            snapshot = self.get_snapshot(snapshot_id, org_id=org_id, project_id=project_id)
            if _snapshot_done(snapshot, snapshot_id):
                return snapshot
            remaining = deadline - time.monotonic() * 1000.0
            if remaining <= 0:
                raise NeevAIError(_snapshot_timeout(snapshot, snapshot_id, timeout_ms))
            time.sleep(min(poll_interval_ms, remaining) / 1000.0)

    def delete_snapshot(
        self,
        snapshot_id: str | UUID,
        org_id: str | None = None,
        project_id: str | None = None,
    ) -> None:
        """Deletes a snapshot permanently."""
        scope = self._client._resolve_scope(org_id=org_id, project_id=project_id)
        path = (
            f"/api/v1beta1/orgs/{scope.org_id}/projects/{scope.project_id}/snapshots/{snapshot_id}"
        )
        self._client._transport.request("DELETE", path)

    def rollback(
        self,
        id: str,
        snapshot_id: str | UUID,
        org_id: str | None = None,
        project_id: str | None = None,
    ) -> Sandbox:
        """Rolls a sandbox back in place to a previous snapshot."""
        from neevai.handles.sandbox import Sandbox

        scope = self._client._resolve_scope(org_id=org_id, project_id=project_id)
        path = (
            f"/api/v1beta1/orgs/{scope.org_id}/projects/{scope.project_id}/sandboxes/{id}/rollback"
        )
        raw = self._client._transport.request(
            "POST",
            path,
            body={"snapshot_id": snapshot_id},
        )
        data = coerce_model(SandboxData, raw)
        return Sandbox(self, data, scope)

    def create_handoff(
        self,
        id: str,
        message: str,
        timeout_seconds: int | None = None,
        org_id: str | None = None,
        project_id: str | None = None,
    ) -> Handoff:
        """Hands the sandbox's desktop to a person and returns the handoff with its ``url``.

        The link is returned only here. Until the handoff ends, computer calls raise a
        409; wait for it with ``wait_for_handoff``.
        """
        body: dict[str, Any] = {"message": message}
        if timeout_seconds is not None:
            body["timeout_seconds"] = timeout_seconds
        raw = self._client._transport.request(
            "POST", _handoffs_path(self._client, id, org_id, project_id), body=body
        )
        return coerce_model(Handoff, raw)

    def get_handoff(
        self,
        id: str,
        handoff_id: str | UUID,
        org_id: str | None = None,
        project_id: str | None = None,
    ) -> Handoff:
        """Returns a handoff, without its link."""
        path = f"{_handoffs_path(self._client, id, org_id, project_id)}/{handoff_id}"
        return coerce_model(Handoff, self._client._transport.request("GET", path))

    def wait_for_handoff(
        self,
        id: str,
        handoff_id: str | UUID,
        timeout_ms: int | None = None,
        org_id: str | None = None,
        project_id: str | None = None,
    ) -> Handoff:
        """Waits for the person to hand the desktop back and returns the handoff once ``released``.

        By default it waits until the handoff ends, which it does by ``expires_at`` at the
        latest. With ``timeout_ms`` it may return sooner, with ``released`` still false.
        """
        deadline = _handoff_deadline(timeout_ms)
        path = f"{_handoffs_path(self._client, id, org_id, project_id)}/{handoff_id}/wait"
        while True:
            raw = self._client._transport.request(
                "GET", path, query={"timeout_seconds": _handoff_wait_s(deadline)}
            )
            handoff = coerce_model(Handoff, raw)
            if handoff.released or (deadline is not None and time.monotonic() >= deadline):
                return handoff

    def cancel_handoff(
        self,
        id: str,
        handoff_id: str | UUID,
        org_id: str | None = None,
        project_id: str | None = None,
    ) -> Handoff:
        """Ends a handoff and takes the desktop back; the link stops working.

        A handoff that has already ended is returned unchanged. While ``released`` is
        false, wait with ``wait_for_handoff`` before using the desktop.
        """
        path = f"{_handoffs_path(self._client, id, org_id, project_id)}/{handoff_id}/cancel"
        return coerce_model(Handoff, self._client._transport.request("POST", path))

    def fork(
        self,
        id: str,
        name: str,
        org_id: str | None = None,
        project_id: str | None = None,
    ) -> Sandbox:
        """Forks a sandbox into a new sandbox seeded from its current state."""
        from neevai.handles.sandbox import Sandbox

        scope = self._client._resolve_scope(org_id=org_id, project_id=project_id)
        path = f"/api/v1beta1/orgs/{scope.org_id}/projects/{scope.project_id}/sandboxes/{id}/fork"
        raw = self._client._transport.request("POST", path, body={"name": name})
        data = coerce_model(SandboxData, raw)
        return Sandbox(self, data, scope)


class AsyncSandboxes:
    """Operations on the /sandboxes API endpoint (asynchronous)."""

    def __init__(self, client: AsyncNeevAI):
        self._client = client

    async def create(
        self,
        params: CreateSandboxParams | Mapping[str, Any],
        org_id: str | None = None,
        project_id: str | None = None,
        *,
        allow_internet: bool | None = None,
        allow_egress: list[str] | None = None,
        labels: Mapping[str, str] | None = None,
    ) -> AsyncSandbox:
        """Creates a new sandbox asynchronously.

        Egress is deny-all by default. ``allow_internet=True`` opens all egress
        (0.0.0.0/0 and ::/0); ``allow_egress`` allows specific hosts (FQDN or CIDR). An
        explicit ``egress`` in ``params`` takes precedence over both. ``labels`` tags the
        sandbox with key-value pairs that ``list(labels=...)`` can filter on.
        """
        from neevai.handles.sandbox import AsyncSandbox

        scope = self._client._resolve_scope(org_id=org_id, project_id=project_id)
        path = f"/api/v1beta1/orgs/{scope.org_id}/projects/{scope.project_id}/sandboxes"

        body = _prepare_create_params(
            self._client,
            params,
            allow_internet=allow_internet,
            allow_egress=allow_egress,
            labels=labels,
        )
        raw = await self._client._transport.request(
            "POST",
            path,
            body=body.model_dump(mode="json", exclude_unset=True),
        )
        data = coerce_model(SandboxData, raw)
        return AsyncSandbox(self, data, scope)

    async def list(
        self,
        page: int | None = None,
        limit: int | None = None,
        name: str | None = None,
        status: SandboxPhase | None = None,
        sandbox_id: str | None = None,
        org_id: str | None = None,
        project_id: str | None = None,
        *,
        labels: Mapping[str, str] | None = None,
    ) -> AsyncSandboxPage:
        """Lists sandboxes asynchronously with pagination.

        The optional filters combine with AND: ``name`` is a case-insensitive
        substring match, ``status`` is an exact lifecycle-phase match, and
        ``sandbox_id`` narrows to a single sandbox. ``labels`` keeps only sandboxes
        carrying every given key-value pair. Each is omitted when unset.
        """
        from neevai.handles.sandbox import AsyncSandbox

        scope = self._client._resolve_scope(org_id=org_id, project_id=project_id)
        path = f"/api/v1beta1/orgs/{scope.org_id}/projects/{scope.project_id}/sandboxes"

        query = _list_query(page, limit, name, status, sandbox_id, labels)

        raw = await self._client._transport.request("GET", path, query=query)
        page_data = coerce_model(SandboxListResponse, raw)
        wrapped_items = [AsyncSandbox(self, item, scope) for item in page_data.items]
        return AsyncSandboxPage(
            items=wrapped_items,
            total=page_data.total,
            page=page_data.page,
            limit=page_data.limit,
        )

    async def get(
        self,
        id: str,
        org_id: str | None = None,
        project_id: str | None = None,
    ) -> AsyncSandbox:
        """Retrieves details of a specific sandbox by its id or its name asynchronously.

        Names are unique within a project, so either identifies one sandbox.
        """
        from neevai.handles.sandbox import AsyncSandbox

        scope = self._client._resolve_scope(org_id=org_id, project_id=project_id)
        path = f"/api/v1beta1/orgs/{scope.org_id}/projects/{scope.project_id}/sandboxes/{id}"

        raw = await self._client._transport.request("GET", path)
        data = coerce_model(SandboxData, raw)
        return AsyncSandbox(self, data, scope)

    async def update(
        self,
        id: str,
        params: UpdateSandboxParams | Mapping[str, Any],
        org_id: str | None = None,
        project_id: str | None = None,
        *,
        allow_internet: bool | None = None,
        allow_egress: builtins.list[str] | None = None,
    ) -> AsyncSandbox:
        """Updates a running sandbox in place (``resources`` and/or egress) asynchronously.

        ``resources`` (cpu/memory) are resized on the running sandbox without a
        restart; ``disk_gb`` is not resizable in place and is rejected by the server if
        changed. ``egress`` replaces the policy in full and takes effect for new
        connections with no restart. ``allow_internet=True`` opens all egress
        (0.0.0.0/0 and ::/0); ``allow_egress`` allows specific hosts (FQDN or CIDR); an
        explicit ``egress`` in ``params`` takes precedence. ``egress_add`` /
        ``egress_remove`` edit the existing allow-list in place instead, leaving other
        rules untouched (removals apply first, so one call can swap a host); they cannot
        be combined with ``egress`` or the convenience flags. ``execution_trace``
        turns recording of every program the sandbox runs off (False) or back on (True),
        with no restart. At least one of ``resources``, ``egress``, ``egress_add``,
        ``egress_remove`` or ``execution_trace`` must result.
        """
        from neevai.handles.sandbox import AsyncSandbox

        scope = self._client._resolve_scope(org_id=org_id, project_id=project_id)
        path = f"/api/v1beta1/orgs/{scope.org_id}/projects/{scope.project_id}/sandboxes/{id}"
        body = prepare_update_body(
            UpdateSandboxParams, params, allow_internet=allow_internet, allow_egress=allow_egress
        )
        raw = await self._client._transport.request("PATCH", path, body=body)
        data = coerce_model(SandboxData, raw)
        return AsyncSandbox(self, data, scope)

    async def pause(
        self,
        id: str,
        *,
        org_id: str | None = None,
        project_id: str | None = None,
    ) -> AsyncSandbox:
        """Pauses a sandbox asynchronously, keeping its state."""
        from neevai.handles.sandbox import AsyncSandbox

        scope = self._client._resolve_scope(org_id=org_id, project_id=project_id)
        path = f"/api/v1beta1/orgs/{scope.org_id}/projects/{scope.project_id}/sandboxes/{id}/pause"

        raw = await self._client._transport.request("POST", path, body={})
        data = coerce_model(SandboxData, raw)
        return AsyncSandbox(self, data, scope)

    async def resume(
        self,
        id: str,
        org_id: str | None = None,
        project_id: str | None = None,
    ) -> AsyncSandbox:
        """Resumes a paused sandbox asynchronously."""
        from neevai.handles.sandbox import AsyncSandbox

        scope = self._client._resolve_scope(org_id=org_id, project_id=project_id)
        path = f"/api/v1beta1/orgs/{scope.org_id}/projects/{scope.project_id}/sandboxes/{id}/resume"

        raw = await self._client._transport.request("POST", path)
        data = coerce_model(SandboxData, raw)
        return AsyncSandbox(self, data, scope)

    async def keepalive(
        self,
        id: str,
        org_id: str | None = None,
        project_id: str | None = None,
    ) -> AsyncSandbox:
        """Resets a sandbox's idle timer asynchronously."""
        from neevai.handles.sandbox import AsyncSandbox

        scope = self._client._resolve_scope(org_id=org_id, project_id=project_id)
        path = (
            f"/api/v1beta1/orgs/{scope.org_id}/projects/{scope.project_id}/sandboxes/{id}/keepalive"
        )
        raw = await self._client._transport.request("POST", path)
        data = coerce_model(SandboxData, raw)
        return AsyncSandbox(self, data, scope)

    async def update_timeout(
        self,
        id: str,
        params: UpdateSandboxTimeoutParams | Mapping[str, Any],
        org_id: str | None = None,
        project_id: str | None = None,
    ) -> AsyncSandbox:
        """Changes a sandbox's idle/lifetime windows asynchronously.

        Only the windows present in ``params`` change; omit a field to leave it as-is.
        Send ``0`` to turn a window off, so no limit applies. (An explicit ``None`` is
        accepted but the server treats it as "leave unchanged", the same as omitting it.)
        """
        from neevai.handles.sandbox import AsyncSandbox

        scope = self._client._resolve_scope(org_id=org_id, project_id=project_id)
        path = (
            f"/api/v1beta1/orgs/{scope.org_id}/projects/{scope.project_id}/sandboxes/{id}/timeout"
        )
        raw = await self._client._transport.request("PUT", path, body=_prepare_timeout_body(params))
        data = coerce_model(SandboxData, raw)
        return AsyncSandbox(self, data, scope)

    async def delete(
        self,
        id: str,
        org_id: str | None = None,
        project_id: str | None = None,
    ) -> None:
        """Deletes a sandbox asynchronously."""
        scope = self._client._resolve_scope(org_id=org_id, project_id=project_id)
        path = f"/api/v1beta1/orgs/{scope.org_id}/projects/{scope.project_id}/sandboxes/{id}"

        await self._client._transport.request("DELETE", path)

    async def metrics(
        self,
        id: str,
        from_: str | None = None,
        to: str | None = None,
        step: str | None = None,
        org_id: str | None = None,
        project_id: str | None = None,
    ) -> SandboxMetricsResponse:
        """Queries the live health metrics asynchronously."""
        scope = self._client._resolve_scope(org_id=org_id, project_id=project_id)
        path = (
            f"/api/v1beta1/orgs/{scope.org_id}/projects/{scope.project_id}/sandboxes/{id}/metrics"
        )

        query: dict[str, Any] = {}
        if from_ is not None:
            query["from"] = from_
        if to is not None:
            query["to"] = to
        if step is not None:
            query["step"] = step

        raw = await self._client._transport.request("GET", path, query=query)
        return coerce_model(SandboxMetricsResponse, raw)

    async def audit(
        self,
        id: str,
        *,
        from_: str | None = None,
        to: str | None = None,
        cursor: str | None = None,
        limit: int | None = None,
        operation: str | Sequence[str] | None = None,
        status: AuditStatus | None = None,
        actor_type: AuditActorType | Sequence[AuditActorType] | None = None,
        actor_uid: str | None = None,
        credential_uid: str | None = None,
        org_id: str | None = None,
        project_id: str | None = None,
    ) -> AuditTrail:
        """Reads one page of the audit trail for a sandbox asynchronously.

        Each event in ``data`` is one call made inside the sandbox, newest first —
        terminal commands, SSH, process and file operations — with who made it
        (``actor``) and how it ended (``status``). Only program names are recorded,
        never their arguments. ``from_`` / ``to`` (RFC3339) default to the last 24
        hours; ``window_truncated`` is true when ``from_`` reaches past the retained
        trail. Filter with ``operation`` (one or several, such as ``"exec"``),
        ``status``, ``actor_type``, ``actor_uid`` or ``credential_uid``. Pass the
        previous page's ``next_cursor`` as ``cursor`` to read older events; no
        ``next_cursor`` means the window is exhausted.
        """
        scope = self._client._resolve_scope(org_id=org_id, project_id=project_id)
        path = f"/api/v1beta1/orgs/{scope.org_id}/projects/{scope.project_id}/sandboxes/{id}/audit"

        query = audit_query(
            from_=from_,
            to=to,
            cursor=cursor,
            limit=limit,
            operation=operation,
            status=status,
            actor_type=actor_type,
            actor_uid=actor_uid,
            credential_uid=credential_uid,
        )

        raw = await self._client._transport.request("GET", path, query=query)
        return coerce_model(AuditTrail, raw)

    async def expose_port(
        self,
        id: str,
        port: int,
        org_id: str | None = None,
        project_id: str | None = None,
        *,
        slug: str | None = None,
    ) -> SandboxPort:
        """Exposes a port for credential-free preview URLs and returns it with its URL.

        The URL needs no credential: its slug is the only thing gating it, so treat it
        as a secret. Omit ``slug`` and a random, unguessable one is generated. Passing a
        different ``slug`` (8 lowercase letters/digits) for an already exposed port
        replaces it and breaks the previous URL — use that to rotate a leaked URL.
        """
        scope = self._client._resolve_scope(org_id=org_id, project_id=project_id)
        path = f"/api/v1beta1/orgs/{scope.org_id}/projects/{scope.project_id}/sandboxes/{id}/ports"
        body: dict[str, Any] = {"port": port}
        if slug is not None:
            body["slug"] = slug
        raw = await self._client._transport.request("POST", path, body=body)
        return coerce_model(SandboxPort, raw)

    async def list_ports(
        self, id: str, org_id: str | None = None, project_id: str | None = None
    ) -> builtins.list[SandboxPort]:
        """Lists the ports currently exposed for this sandbox's preview URLs."""
        scope = self._client._resolve_scope(org_id=org_id, project_id=project_id)
        path = f"/api/v1beta1/orgs/{scope.org_id}/projects/{scope.project_id}/sandboxes/{id}/ports"
        raw = await self._client._transport.request("GET", path)
        return coerce_model(SandboxPortList, raw).ports

    async def revoke_port(
        self, id: str, port: int, org_id: str | None = None, project_id: str | None = None
    ) -> None:
        """Revokes a previously exposed preview port (revoking an unexposed port is a no-op)."""
        scope = self._client._resolve_scope(org_id=org_id, project_id=project_id)
        path = (
            f"/api/v1beta1/orgs/{scope.org_id}/projects/{scope.project_id}"
            f"/sandboxes/{id}/ports/{port}"
        )
        await self._client._transport.request("DELETE", path)

    async def get_port_url(
        self,
        id: str,
        port: int,
        wait_until_ready: bool = True,
        timeout_ms: int = DEFAULT_PORT_WAIT_TIMEOUT_MS,
        poll_interval_ms: int = DEFAULT_PORT_POLL_INTERVAL_MS,
        org_id: str | None = None,
        project_id: str | None = None,
        *,
        slug: str | None = None,
    ) -> str:
        """Exposes a port and returns its preview URL, waiting until it is routable by default.

        ``slug`` is forwarded to ``expose_port``: omit it for a random one.
        """
        exposed = await self.expose_port(id, port, org_id=org_id, project_id=project_id, slug=slug)
        if not wait_until_ready:
            return exposed.preview_url
        await _await_for_preview_url(exposed.preview_url, timeout_ms, poll_interval_ms)
        return exposed.preview_url

    async def create_snapshot(
        self,
        id: str,
        params: CreateSnapshotParams | Mapping[str, Any] | None = None,
        org_id: str | None = None,
        project_id: str | None = None,
    ) -> Snapshot:
        """Creates a snapshot of a sandbox asynchronously."""
        scope = self._client._resolve_scope(org_id=org_id, project_id=project_id)
        path = (
            f"/api/v1beta1/orgs/{scope.org_id}/projects/{scope.project_id}/sandboxes/{id}/snapshots"
        )
        body = _prepare_create_snapshot_body(params)
        raw = await self._client._transport.request("POST", path, body=body)
        return coerce_model(Snapshot, raw)

    async def list_snapshots(
        self,
        id: str,
        page: int | None = None,
        limit: int | None = None,
        org_id: str | None = None,
        project_id: str | None = None,
    ) -> builtins.list[Snapshot]:
        """Lists snapshots taken from a sandbox asynchronously."""
        scope = self._client._resolve_scope(org_id=org_id, project_id=project_id)
        path = (
            f"/api/v1beta1/orgs/{scope.org_id}/projects/{scope.project_id}/sandboxes/{id}/snapshots"
        )
        query: dict[str, Any] = {}
        if page is not None:
            query["page"] = page
        if limit is not None:
            query["limit"] = limit
        raw = await self._client._transport.request("GET", path, query=query)
        page_data = coerce_model(SnapshotListResponse, raw)
        return list(page_data.items)

    async def get_snapshot(
        self,
        snapshot_id: str | UUID,
        org_id: str | None = None,
        project_id: str | None = None,
    ) -> Snapshot:
        """Retrieves snapshot metadata by ID asynchronously."""
        scope = self._client._resolve_scope(org_id=org_id, project_id=project_id)
        path = (
            f"/api/v1beta1/orgs/{scope.org_id}/projects/{scope.project_id}/snapshots/{snapshot_id}"
        )
        raw = await self._client._transport.request("GET", path)
        return coerce_model(Snapshot, raw)

    async def wait_for_snapshot(
        self,
        snapshot_id: str | UUID,
        timeout_ms: int = DEFAULT_SNAPSHOT_WAIT_TIMEOUT_MS,
        poll_interval_ms: int = DEFAULT_SNAPSHOT_POLL_INTERVAL_MS,
        org_id: str | None = None,
        project_id: str | None = None,
    ) -> Snapshot:
        """Polls a snapshot asynchronously until it is Ready and returns it.

        Raises:
            NeevAIError: the snapshot Failed, was not Ready within ``timeout_ms``, or a
                timing is not a positive number.
        """
        check_snapshot_wait(timeout_ms, poll_interval_ms)
        deadline = time.monotonic() * 1000.0 + timeout_ms
        while True:
            snapshot = await self.get_snapshot(snapshot_id, org_id=org_id, project_id=project_id)
            if _snapshot_done(snapshot, snapshot_id):
                return snapshot
            remaining = deadline - time.monotonic() * 1000.0
            if remaining <= 0:
                raise NeevAIError(_snapshot_timeout(snapshot, snapshot_id, timeout_ms))
            await asyncio.sleep(min(poll_interval_ms, remaining) / 1000.0)

    async def delete_snapshot(
        self,
        snapshot_id: str | UUID,
        org_id: str | None = None,
        project_id: str | None = None,
    ) -> None:
        """Deletes a snapshot asynchronously."""
        scope = self._client._resolve_scope(org_id=org_id, project_id=project_id)
        path = (
            f"/api/v1beta1/orgs/{scope.org_id}/projects/{scope.project_id}/snapshots/{snapshot_id}"
        )
        await self._client._transport.request("DELETE", path)

    async def rollback(
        self,
        id: str,
        snapshot_id: str | UUID,
        org_id: str | None = None,
        project_id: str | None = None,
    ) -> AsyncSandbox:
        """Rolls a sandbox back in place to a previous snapshot asynchronously."""
        from neevai.handles.sandbox import AsyncSandbox

        scope = self._client._resolve_scope(org_id=org_id, project_id=project_id)
        path = (
            f"/api/v1beta1/orgs/{scope.org_id}/projects/{scope.project_id}/sandboxes/{id}/rollback"
        )
        raw = await self._client._transport.request(
            "POST",
            path,
            body={"snapshot_id": snapshot_id},
        )
        data = coerce_model(SandboxData, raw)
        return AsyncSandbox(self, data, scope)

    async def create_handoff(
        self,
        id: str,
        message: str,
        timeout_seconds: int | None = None,
        org_id: str | None = None,
        project_id: str | None = None,
    ) -> Handoff:
        """Hands the sandbox's desktop to a person and returns the handoff with its ``url``.

        The link is returned only here. Until the handoff ends, computer calls raise a
        409; wait for it with ``wait_for_handoff``.
        """
        body: dict[str, Any] = {"message": message}
        if timeout_seconds is not None:
            body["timeout_seconds"] = timeout_seconds
        raw = await self._client._transport.request(
            "POST", _handoffs_path(self._client, id, org_id, project_id), body=body
        )
        return coerce_model(Handoff, raw)

    async def get_handoff(
        self,
        id: str,
        handoff_id: str | UUID,
        org_id: str | None = None,
        project_id: str | None = None,
    ) -> Handoff:
        """Returns a handoff, without its link."""
        path = f"{_handoffs_path(self._client, id, org_id, project_id)}/{handoff_id}"
        return coerce_model(Handoff, await self._client._transport.request("GET", path))

    async def wait_for_handoff(
        self,
        id: str,
        handoff_id: str | UUID,
        timeout_ms: int | None = None,
        org_id: str | None = None,
        project_id: str | None = None,
    ) -> Handoff:
        """Waits for the person to hand the desktop back and returns the handoff once ``released``.

        By default it waits until the handoff ends, which it does by ``expires_at`` at the
        latest. With ``timeout_ms`` it may return sooner, with ``released`` still false.
        """
        deadline = _handoff_deadline(timeout_ms)
        path = f"{_handoffs_path(self._client, id, org_id, project_id)}/{handoff_id}/wait"
        while True:
            raw = await self._client._transport.request(
                "GET", path, query={"timeout_seconds": _handoff_wait_s(deadline)}
            )
            handoff = coerce_model(Handoff, raw)
            if handoff.released or (deadline is not None and time.monotonic() >= deadline):
                return handoff

    async def cancel_handoff(
        self,
        id: str,
        handoff_id: str | UUID,
        org_id: str | None = None,
        project_id: str | None = None,
    ) -> Handoff:
        """Ends a handoff and takes the desktop back; the link stops working.

        A handoff that has already ended is returned unchanged. While ``released`` is
        false, wait with ``wait_for_handoff`` before using the desktop.
        """
        path = f"{_handoffs_path(self._client, id, org_id, project_id)}/{handoff_id}/cancel"
        return coerce_model(Handoff, await self._client._transport.request("POST", path))

    async def fork(
        self,
        id: str,
        name: str,
        org_id: str | None = None,
        project_id: str | None = None,
    ) -> AsyncSandbox:
        """Forks a sandbox into a new sandbox asynchronously."""
        from neevai.handles.sandbox import AsyncSandbox

        scope = self._client._resolve_scope(org_id=org_id, project_id=project_id)
        path = f"/api/v1beta1/orgs/{scope.org_id}/projects/{scope.project_id}/sandboxes/{id}/fork"
        raw = await self._client._transport.request("POST", path, body={"name": name})
        data = coerce_model(SandboxData, raw)
        return AsyncSandbox(self, data, scope)
