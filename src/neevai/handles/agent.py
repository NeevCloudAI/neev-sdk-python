from __future__ import annotations

import math
import time
from collections.abc import Callable, Mapping, Sequence
from typing import TYPE_CHECKING, Any, cast
from uuid import UUID

from neevai._audit import AuditActorType, AuditStatus
from neevai.errors import NeevAIError
from neevai.resources.sandboxes import (
    DEFAULT_PORT_POLL_INTERVAL_MS,
    DEFAULT_PORT_WAIT_TIMEOUT_MS,
    DEFAULT_SNAPSHOT_POLL_INTERVAL_MS,
    DEFAULT_SNAPSHOT_WAIT_TIMEOUT_MS,
    check_snapshot_wait,
)
from neevai.types import (
    AgentData,
    AgentLastCrash,
    AuditTrail,
    CreateSnapshotParams,
    SandboxPort,
    Scope,
    Snapshot,
    UpdateAgentParams,
)

if TYPE_CHECKING:
    from neevai.handles.sandbox import AsyncSandbox, Sandbox
    from neevai.resources.agents import Agents, AsyncAgents

DEFAULT_WAIT_TIMEOUT_MS = 120_000
DEFAULT_POLL_INTERVAL_MS = 2_000


def _wait_timeout_message(agent: Agent | AsyncAgent, timeout_ms: int) -> str:
    return f"Agent {agent.id} did not become Ready within {timeout_ms}ms (status: {agent.status})."


def _validate_wait_timings(timeout_ms: int, poll_interval_ms: int) -> None:
    if not math.isfinite(timeout_ms) or timeout_ms <= 0:
        raise NeevAIError("timeout_ms must be a positive finite number.")
    if not math.isfinite(poll_interval_ms) or poll_interval_ms <= 0:
        raise NeevAIError("poll_interval_ms must be a positive finite number.")


def _coerce_agent_data(data: AgentData | Mapping[str, Any]) -> AgentData:
    if isinstance(data, AgentData):
        return data
    return AgentData.model_validate(data)


def _state_as_json(state: AgentData) -> dict[str, Any]:
    return state.model_dump(mode="json")


class Agent:
    """Synchronous lifecycle handle for a single agent.

    Updates its state in-place and can resolve the backing sandbox.
    """

    def __init__(
        self,
        agents: Agents | None,
        data: AgentData | Mapping[str, Any],
        scope: Scope | None = None,
    ):
        self.agents = agents
        self._state = _coerce_agent_data(data)
        self.scope = scope

    @property
    def id(self) -> str:
        """Agent UUID."""
        return str(self._state.id)

    @property
    def name(self) -> str:
        """Human-readable agent name."""
        return self._state.name

    @property
    def status(self) -> str:
        """Current lifecycle status as last fetched from the server."""
        return self._state.status

    @property
    def sandbox_id(self) -> str:
        """UUID of the backing sandbox."""
        return str(self._state.sandbox_id)

    @property
    def agent_template_id(self) -> str:
        """Catalogue template id the agent was created from."""
        return self._state.agent_template_id

    @property
    def config(self) -> dict[str, Any] | None:
        """Effective agent configuration."""
        return self._state.config

    @property
    def last_crash(self) -> AgentLastCrash | None:
        """Most recent unexpected stop, or None if this agent has never had one.

        Records a past event and is not cleared when the agent recovers, so check
        ``at`` before acting on it. ``storage_reset`` True means the agent came back
        with an empty filesystem: files under /workspace, and anything installed since
        create, are gone. Rolling back to a snapshot taken before that stop brings the
        files back and clears this once the rollback has completed.
        """
        return self._state.last_crash

    @property
    def idle_timeout_seconds(self) -> int | None:
        """Idle window in seconds; 0 means no idle limit, None means the account default."""
        return self._state.idle_timeout_seconds

    @property
    def created_at(self) -> str:
        """Creation timestamp (ISO 8601)."""
        return cast(str, _state_as_json(self._state)["created_at"])

    @property
    def updated_at(self) -> str:
        """Last update timestamp (ISO 8601)."""
        return cast(str, _state_as_json(self._state)["updated_at"])

    @property
    def data(self) -> dict[str, Any]:
        """Full raw agent record as a JSON-compatible dict."""
        return _state_as_json(self._state)

    def to_json(self) -> dict[str, Any]:
        """Returns the raw record so json.dumps(agent.to_json()) matches the API shape."""
        return _state_as_json(self._state)

    def refresh(self) -> Agent:
        """Re-fetches the agent and updates this handle's state in place."""
        if self.agents is None:
            raise NeevAIError("Cannot refresh an agent handle with no client context.")
        fresh = self.agents.get(
            self.id,
            org_id=self.scope.org_id if self.scope else None,
            project_id=self.scope.project_id if self.scope else None,
        )
        self._state = fresh._state
        return self

    def update(
        self,
        params: UpdateAgentParams | Mapping[str, Any],
        *,
        allow_internet: bool | None = None,
        allow_egress: list[str] | None = None,
    ) -> Agent:
        """Updates mutable agent fields (resources, egress, idle window) in place."""
        if self.agents is None:
            raise NeevAIError("Cannot update an agent handle with no client context.")
        next_state = self.agents.update(
            self.id,
            params,
            org_id=self.scope.org_id if self.scope else None,
            project_id=self.scope.project_id if self.scope else None,
            allow_internet=allow_internet,
            allow_egress=allow_egress,
        )
        self._state = next_state._state
        return self

    def pause(self) -> Agent:
        """Pauses the agent and updates this handle in place."""
        if self.agents is None:
            raise NeevAIError("Cannot pause an agent handle with no client context.")
        next_state = self.agents.pause(
            self.id,
            org_id=self.scope.org_id if self.scope else None,
            project_id=self.scope.project_id if self.scope else None,
        )
        self._state = next_state._state
        return self

    def resume(self) -> Agent:
        """Resumes the agent and updates this handle in place."""
        if self.agents is None:
            raise NeevAIError("Cannot resume an agent handle with no client context.")
        next_state = self.agents.resume(
            self.id,
            org_id=self.scope.org_id if self.scope else None,
            project_id=self.scope.project_id if self.scope else None,
        )
        self._state = next_state._state
        return self

    def delete(self) -> None:
        """Permanently deletes the agent and its backing sandbox."""
        if self.agents is None:
            raise NeevAIError("Cannot delete an agent handle with no client context.")
        self.agents.delete(
            self.id,
            org_id=self.scope.org_id if self.scope else None,
            project_id=self.scope.project_id if self.scope else None,
        )

    def keepalive(self) -> Agent:
        """Resets this agent's idle timer and updates this handle in place.

        Call it periodically while work is in progress to hold the agent past its idle
        deadline.
        """
        if self.agents is None:
            raise NeevAIError("Cannot keep alive an agent handle with no client context.")
        next_state = self.agents.keepalive(
            self.id,
            org_id=self.scope.org_id if self.scope else None,
            project_id=self.scope.project_id if self.scope else None,
        )
        self._state = next_state._state
        return self

    def rollback(self, snapshot_id: str | UUID) -> Agent:
        """Rolls this agent back in place to a snapshot and updates this handle."""
        if self.agents is None:
            raise NeevAIError("Cannot rollback an agent handle with no client context.")
        next_state = self.agents.rollback(
            self.id,
            snapshot_id,
            org_id=self.scope.org_id if self.scope else None,
            project_id=self.scope.project_id if self.scope else None,
        )
        self._state = next_state._state
        return self

    def snapshot(
        self,
        params: CreateSnapshotParams | Mapping[str, Any] | None = None,
        *,
        wait_until_ready: bool = False,
        timeout_ms: int = DEFAULT_SNAPSHOT_WAIT_TIMEOUT_MS,
        poll_interval_ms: int = DEFAULT_SNAPSHOT_POLL_INTERVAL_MS,
    ) -> Snapshot:
        """Captures a snapshot of the sandbox backing this agent.

        Returns at once with status Pending; with ``wait_until_ready=True`` it waits
        and returns the Ready snapshot.
        """
        if self.agents is None:
            raise NeevAIError("Cannot snapshot an agent handle with no client context.")
        if wait_until_ready:
            # Reject a bad timing before the snapshot exists, so none is left behind.
            check_snapshot_wait(timeout_ms, poll_interval_ms)
        org_id = self.scope.org_id if self.scope else None
        project_id = self.scope.project_id if self.scope else None
        snapshot = self.agents.create_snapshot(
            self.id, params, org_id=org_id, project_id=project_id
        )
        if not wait_until_ready:
            return snapshot
        return self.agents._sandboxes.wait_for_snapshot(
            snapshot.id,
            timeout_ms=timeout_ms,
            poll_interval_ms=poll_interval_ms,
            org_id=org_id,
            project_id=project_id,
        )

    def snapshots(self) -> list[Snapshot]:
        """Lists snapshots taken of the sandbox backing this agent."""
        if self.agents is None:
            raise NeevAIError("Cannot list snapshots on an agent handle with no client context.")
        return self.agents.list_snapshots(
            self.id,
            org_id=self.scope.org_id if self.scope else None,
            project_id=self.scope.project_id if self.scope else None,
        )

    def restore(self, snapshot_id: str, name: str) -> Agent:
        """Restores one of this agent's snapshots into a new agent; this agent is not changed.

        The new agent is Provisioning until it is ready; call ``wait_until_ready()`` on it.
        """
        if self.agents is None:
            raise NeevAIError("Cannot restore an agent handle with no client context.")
        return self.agents.restore(
            self.id,
            snapshot_id,
            name,
            org_id=self.scope.org_id if self.scope else None,
            project_id=self.scope.project_id if self.scope else None,
        )

    def fork(self, name: str) -> Agent:
        """Forks this agent into a new agent seeded from its current state.

        This agent keeps running. The new agent is Provisioning until it is ready;
        call ``wait_until_ready()`` on it before use.
        """
        if self.agents is None:
            raise NeevAIError("Cannot fork an agent handle with no client context.")
        return self.agents.fork(
            self.id,
            name,
            org_id=self.scope.org_id if self.scope else None,
            project_id=self.scope.project_id if self.scope else None,
        )

    def audit(
        self,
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
    ) -> AuditTrail:
        """Reads one page of this agent's audit trail, newest first.

        Takes the same filters as ``audit`` on the resource. Pass the previous page's
        ``next_cursor`` as ``cursor`` to read older events.
        """
        if self.agents is None:
            raise NeevAIError(
                "Cannot read the audit trail of an agent handle with no client context."
            )
        return self.agents.audit(
            self.id,
            from_=from_,
            to=to,
            cursor=cursor,
            limit=limit,
            operation=operation,
            status=status,
            actor_type=actor_type,
            actor_uid=actor_uid,
            credential_uid=credential_uid,
            org_id=self.scope.org_id if self.scope else None,
            project_id=self.scope.project_id if self.scope else None,
        )

    def expose_port(self, port: int, *, slug: str | None = None) -> SandboxPort:
        """Exposes a port for credential-free preview URLs and returns it with its URL.

        Treat the URL as a secret: its slug is the only thing gating it. Omit ``slug``
        for a random one; a different ``slug`` on an exposed port rotates the URL.
        """
        if self.agents is None:
            raise NeevAIError("Cannot expose a port on an agent handle with no client context.")
        return self.agents.expose_port(
            self.id,
            port,
            org_id=self.scope.org_id if self.scope else None,
            project_id=self.scope.project_id if self.scope else None,
            slug=slug,
        )

    def list_ports(self) -> list[SandboxPort]:
        """Lists the ports currently exposed for this agent's preview URLs."""
        if self.agents is None:
            raise NeevAIError("Cannot list ports on an agent handle with no client context.")
        return self.agents.list_ports(
            self.id,
            org_id=self.scope.org_id if self.scope else None,
            project_id=self.scope.project_id if self.scope else None,
        )

    def revoke_port(self, port: int) -> None:
        """Revokes a previously exposed preview port."""
        if self.agents is None:
            raise NeevAIError("Cannot revoke a port on an agent handle with no client context.")
        self.agents.revoke_port(
            self.id,
            port,
            org_id=self.scope.org_id if self.scope else None,
            project_id=self.scope.project_id if self.scope else None,
        )

    def get_url(
        self,
        port: int,
        wait_until_ready: bool = True,
        timeout_ms: int = DEFAULT_PORT_WAIT_TIMEOUT_MS,
        poll_interval_ms: int = DEFAULT_PORT_POLL_INTERVAL_MS,
        *,
        slug: str | None = None,
    ) -> str:
        """Exposes a port and returns its preview URL, waiting until it is routable by default.

        ``slug`` is forwarded to ``expose_port``: omit it for a random one.
        """
        if self.agents is None:
            raise NeevAIError("Cannot get a URL on an agent handle with no client context.")
        return self.agents.get_port_url(
            self.id,
            port,
            wait_until_ready=wait_until_ready,
            timeout_ms=timeout_ms,
            poll_interval_ms=poll_interval_ms,
            org_id=self.scope.org_id if self.scope else None,
            project_id=self.scope.project_id if self.scope else None,
            slug=slug,
        )

    def sandbox(self) -> Sandbox:
        """Resolves the backing sandbox as a Sandbox handle."""
        if self.agents is None:
            raise NeevAIError("Cannot resolve sandbox on an agent handle with no client context.")
        return self.agents.get_sandbox(self.sandbox_id, self.scope)

    def wait_until_ready(
        self,
        timeout_ms: int = DEFAULT_WAIT_TIMEOUT_MS,
        poll_interval_ms: int = DEFAULT_POLL_INTERVAL_MS,
        on_poll: Callable[[Agent], None] | None = None,
    ) -> Agent:
        """Polls until the agent reaches Ready status.

        Fails fast on Failed or Paused, or raises NeevAIError if the timeout is reached.
        """
        _validate_wait_timings(timeout_ms, poll_interval_ms)
        deadline = (time.time() * 1000.0) + timeout_ms
        while True:
            if on_poll is not None:
                on_poll(self)
            if self.status == "Ready":
                return self
            if self.status == "Failed":
                raise NeevAIError(f"Agent {self.id} is in Failed status and will not become Ready.")
            if self.status == "Paused":
                raise NeevAIError(
                    f"Agent {self.id} is Paused and will not become Ready; call resume() first."
                )

            remaining = deadline - (time.time() * 1000.0)
            if remaining <= 0:
                raise NeevAIError(_wait_timeout_message(self, timeout_ms))

            time.sleep(min(poll_interval_ms, remaining) / 1000.0)
            self.refresh()


class AsyncAgent:
    """Asynchronous lifecycle handle for a single agent."""

    def __init__(
        self,
        agents: AsyncAgents | None,
        data: AgentData | Mapping[str, Any],
        scope: Scope | None = None,
    ):
        self.agents = agents
        self._state = _coerce_agent_data(data)
        self.scope = scope

    @property
    def id(self) -> str:
        return str(self._state.id)

    @property
    def name(self) -> str:
        return self._state.name

    @property
    def status(self) -> str:
        return self._state.status

    @property
    def sandbox_id(self) -> str:
        return str(self._state.sandbox_id)

    @property
    def agent_template_id(self) -> str:
        return self._state.agent_template_id

    @property
    def config(self) -> dict[str, Any] | None:
        return self._state.config

    @property
    def last_crash(self) -> AgentLastCrash | None:
        """Most recent unexpected stop, or None if this agent has never had one."""
        return self._state.last_crash

    @property
    def idle_timeout_seconds(self) -> int | None:
        """Idle window in seconds; 0 means no idle limit, None means the account default."""
        return self._state.idle_timeout_seconds

    @property
    def created_at(self) -> str:
        return cast(str, _state_as_json(self._state)["created_at"])

    @property
    def updated_at(self) -> str:
        return cast(str, _state_as_json(self._state)["updated_at"])

    @property
    def data(self) -> dict[str, Any]:
        return _state_as_json(self._state)

    def to_json(self) -> dict[str, Any]:
        return _state_as_json(self._state)

    async def refresh(self) -> AsyncAgent:
        if self.agents is None:
            raise NeevAIError("Cannot refresh an agent handle with no client context.")
        fresh = await self.agents.get(
            self.id,
            org_id=self.scope.org_id if self.scope else None,
            project_id=self.scope.project_id if self.scope else None,
        )
        self._state = fresh._state
        return self

    async def update(
        self,
        params: UpdateAgentParams | Mapping[str, Any],
        *,
        allow_internet: bool | None = None,
        allow_egress: list[str] | None = None,
    ) -> AsyncAgent:
        if self.agents is None:
            raise NeevAIError("Cannot update an agent handle with no client context.")
        next_state = await self.agents.update(
            self.id,
            params,
            org_id=self.scope.org_id if self.scope else None,
            project_id=self.scope.project_id if self.scope else None,
            allow_internet=allow_internet,
            allow_egress=allow_egress,
        )
        self._state = next_state._state
        return self

    async def pause(self) -> AsyncAgent:
        if self.agents is None:
            raise NeevAIError("Cannot pause an agent handle with no client context.")
        next_state = await self.agents.pause(
            self.id,
            org_id=self.scope.org_id if self.scope else None,
            project_id=self.scope.project_id if self.scope else None,
        )
        self._state = next_state._state
        return self

    async def resume(self) -> AsyncAgent:
        if self.agents is None:
            raise NeevAIError("Cannot resume an agent handle with no client context.")
        next_state = await self.agents.resume(
            self.id,
            org_id=self.scope.org_id if self.scope else None,
            project_id=self.scope.project_id if self.scope else None,
        )
        self._state = next_state._state
        return self

    async def delete(self) -> None:
        if self.agents is None:
            raise NeevAIError("Cannot delete an agent handle with no client context.")
        await self.agents.delete(
            self.id,
            org_id=self.scope.org_id if self.scope else None,
            project_id=self.scope.project_id if self.scope else None,
        )

    async def keepalive(self) -> AsyncAgent:
        """Resets this agent's idle timer and updates this handle in place.

        Call it periodically while work is in progress to hold the agent past its idle
        deadline.
        """
        if self.agents is None:
            raise NeevAIError("Cannot keep alive an agent handle with no client context.")
        next_state = await self.agents.keepalive(
            self.id,
            org_id=self.scope.org_id if self.scope else None,
            project_id=self.scope.project_id if self.scope else None,
        )
        self._state = next_state._state
        return self

    async def rollback(self, snapshot_id: str | UUID) -> AsyncAgent:
        """Rolls this agent back in place to a snapshot and updates this handle."""
        if self.agents is None:
            raise NeevAIError("Cannot rollback an agent handle with no client context.")
        next_state = await self.agents.rollback(
            self.id,
            snapshot_id,
            org_id=self.scope.org_id if self.scope else None,
            project_id=self.scope.project_id if self.scope else None,
        )
        self._state = next_state._state
        return self

    async def snapshot(
        self,
        params: CreateSnapshotParams | Mapping[str, Any] | None = None,
        *,
        wait_until_ready: bool = False,
        timeout_ms: int = DEFAULT_SNAPSHOT_WAIT_TIMEOUT_MS,
        poll_interval_ms: int = DEFAULT_SNAPSHOT_POLL_INTERVAL_MS,
    ) -> Snapshot:
        """Captures a snapshot of the sandbox backing this agent asynchronously.

        Returns at once with status Pending; with ``wait_until_ready=True`` it waits
        and returns the Ready snapshot.
        """
        if self.agents is None:
            raise NeevAIError("Cannot snapshot an agent handle with no client context.")
        if wait_until_ready:
            # Reject a bad timing before the snapshot exists, so none is left behind.
            check_snapshot_wait(timeout_ms, poll_interval_ms)
        org_id = self.scope.org_id if self.scope else None
        project_id = self.scope.project_id if self.scope else None
        snapshot = await self.agents.create_snapshot(
            self.id, params, org_id=org_id, project_id=project_id
        )
        if not wait_until_ready:
            return snapshot
        return await self.agents._sandboxes.wait_for_snapshot(
            snapshot.id,
            timeout_ms=timeout_ms,
            poll_interval_ms=poll_interval_ms,
            org_id=org_id,
            project_id=project_id,
        )

    async def snapshots(self) -> list[Snapshot]:
        """Lists snapshots taken of the sandbox backing this agent asynchronously."""
        if self.agents is None:
            raise NeevAIError("Cannot list snapshots on an agent handle with no client context.")
        return await self.agents.list_snapshots(
            self.id,
            org_id=self.scope.org_id if self.scope else None,
            project_id=self.scope.project_id if self.scope else None,
        )

    async def restore(self, snapshot_id: str, name: str) -> AsyncAgent:
        """Restores one of this agent's snapshots into a new agent; this agent is not changed.

        The new agent is Provisioning until it is ready; await ``wait_until_ready()`` on it.
        """
        if self.agents is None:
            raise NeevAIError("Cannot restore an agent handle with no client context.")
        return await self.agents.restore(
            self.id,
            snapshot_id,
            name,
            org_id=self.scope.org_id if self.scope else None,
            project_id=self.scope.project_id if self.scope else None,
        )

    async def fork(self, name: str) -> AsyncAgent:
        """Forks this agent into a new agent seeded from its current state asynchronously.

        This agent keeps running. The new agent is Provisioning until it is ready;
        await ``wait_until_ready()`` on it before use.
        """
        if self.agents is None:
            raise NeevAIError("Cannot fork an agent handle with no client context.")
        return await self.agents.fork(
            self.id,
            name,
            org_id=self.scope.org_id if self.scope else None,
            project_id=self.scope.project_id if self.scope else None,
        )

    async def audit(
        self,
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
    ) -> AuditTrail:
        """Reads one page of this agent's audit trail, newest first.

        Takes the same filters as ``audit`` on the resource. Pass the previous page's
        ``next_cursor`` as ``cursor`` to read older events.
        """
        if self.agents is None:
            raise NeevAIError(
                "Cannot read the audit trail of an agent handle with no client context."
            )
        return await self.agents.audit(
            self.id,
            from_=from_,
            to=to,
            cursor=cursor,
            limit=limit,
            operation=operation,
            status=status,
            actor_type=actor_type,
            actor_uid=actor_uid,
            credential_uid=credential_uid,
            org_id=self.scope.org_id if self.scope else None,
            project_id=self.scope.project_id if self.scope else None,
        )

    async def expose_port(self, port: int, *, slug: str | None = None) -> SandboxPort:
        """Exposes a port for credential-free preview URLs and returns it with its URL.

        Treat the URL as a secret: its slug is the only thing gating it. Omit ``slug``
        for a random one; a different ``slug`` on an exposed port rotates the URL.
        """
        if self.agents is None:
            raise NeevAIError("Cannot expose a port on an agent handle with no client context.")
        return await self.agents.expose_port(
            self.id,
            port,
            org_id=self.scope.org_id if self.scope else None,
            project_id=self.scope.project_id if self.scope else None,
            slug=slug,
        )

    async def list_ports(self) -> list[SandboxPort]:
        """Lists the ports currently exposed for this agent's preview URLs."""
        if self.agents is None:
            raise NeevAIError("Cannot list ports on an agent handle with no client context.")
        return await self.agents.list_ports(
            self.id,
            org_id=self.scope.org_id if self.scope else None,
            project_id=self.scope.project_id if self.scope else None,
        )

    async def revoke_port(self, port: int) -> None:
        """Revokes a previously exposed preview port."""
        if self.agents is None:
            raise NeevAIError("Cannot revoke a port on an agent handle with no client context.")
        await self.agents.revoke_port(
            self.id,
            port,
            org_id=self.scope.org_id if self.scope else None,
            project_id=self.scope.project_id if self.scope else None,
        )

    async def get_url(
        self,
        port: int,
        wait_until_ready: bool = True,
        timeout_ms: int = DEFAULT_PORT_WAIT_TIMEOUT_MS,
        poll_interval_ms: int = DEFAULT_PORT_POLL_INTERVAL_MS,
        *,
        slug: str | None = None,
    ) -> str:
        """Exposes a port and returns its preview URL, waiting until it is routable by default.

        ``slug`` is forwarded to ``expose_port``: omit it for a random one.
        """
        if self.agents is None:
            raise NeevAIError("Cannot get a URL on an agent handle with no client context.")
        return await self.agents.get_port_url(
            self.id,
            port,
            wait_until_ready=wait_until_ready,
            timeout_ms=timeout_ms,
            poll_interval_ms=poll_interval_ms,
            org_id=self.scope.org_id if self.scope else None,
            project_id=self.scope.project_id if self.scope else None,
            slug=slug,
        )

    async def sandbox(self) -> AsyncSandbox:
        if self.agents is None:
            raise NeevAIError("Cannot resolve sandbox on an agent handle with no client context.")
        return await self.agents.get_sandbox(self.sandbox_id, self.scope)

    async def wait_until_ready(
        self,
        timeout_ms: int = DEFAULT_WAIT_TIMEOUT_MS,
        poll_interval_ms: int = DEFAULT_POLL_INTERVAL_MS,
        on_poll: Callable[[AsyncAgent], None] | None = None,
    ) -> AsyncAgent:
        import asyncio

        _validate_wait_timings(timeout_ms, poll_interval_ms)
        deadline = (time.time() * 1000.0) + timeout_ms
        while True:
            if on_poll is not None:
                on_poll(self)
            if self.status == "Ready":
                return self
            if self.status == "Failed":
                raise NeevAIError(f"Agent {self.id} is in Failed status and will not become Ready.")
            if self.status == "Paused":
                raise NeevAIError(
                    f"Agent {self.id} is Paused and will not become Ready; call resume() first."
                )

            remaining = deadline - (time.time() * 1000.0)
            if remaining <= 0:
                raise NeevAIError(_wait_timeout_message(self, timeout_ms))

            await asyncio.sleep(min(poll_interval_ms, remaining) / 1000.0)
            await self.refresh()
