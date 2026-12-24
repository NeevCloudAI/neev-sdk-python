"""Tests for handing a sandbox's desktop to a person, and the handoff agent tools."""

from __future__ import annotations

import json
from types import SimpleNamespace
from typing import Any

import httpx
import pytest

from neevai import GoneError
from neevai.agent_tools import AsyncSandboxTools, SandboxTools
from neevai.client import AsyncNeevAI, NeevAI
from neevai.errors import ConflictError, NeevAIError, error_from_status

SANDBOX_ID = "22222222-2222-2222-2222-222222222222"
HANDOFF_ID = "66666666-6666-6666-6666-666666666666"
PATH = f"/api/v1beta1/orgs/org1/projects/proj1/sandboxes/{SANDBOX_ID}/handoffs"
SANDBOX = {
    "id": SANDBOX_ID,
    "org_id": "org1",
    "project_id": "proj1",
    "name": "sb",
    "image": "ubuntu",
    "phase": "Ready",
    "region": "as-south-1",
    "created_at": "2026-01-01T00:00:00Z",
    "updated_at": "2026-01-01T00:00:00Z",
}


def _handoff(**fields: Any) -> dict[str, Any]:
    return {
        "id": HANDOFF_ID,
        "status": "active",
        "message": "Log in, then press Done",
        "expires_at": "2026-12-24T12:30:00Z",
        "created_at": "2026-12-24T12:00:00Z",
        "released": False,
        **fields,
    }


class Server:
    """Answers the handoff routes; waits stay active until ``releases_after`` wait calls."""

    def __init__(self, releases_after: int = 1, conflict: bool = False) -> None:
        self.sent: list[tuple[str, str, Any, dict[str, str]]] = []
        self.releases_after = releases_after
        self.conflict = conflict
        self.waits = 0

    def __call__(self, request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content) if request.content else None
        path = request.url.path
        self.sent.append((request.method, path, body, dict(request.url.params)))
        if self.conflict and path.startswith(PATH):
            return httpx.Response(
                409, json={"code": "handoff_active", "message": "a person has the desktop"}
            )
        if path == PATH and request.method == "POST":
            return httpx.Response(201, json=_handoff(url="https://handoff.example/h/abc"))
        if path == f"{PATH}/{HANDOFF_ID}/wait":
            self.waits += 1
            if self.waits >= self.releases_after:
                return httpx.Response(200, json=_handoff(status="done", released=True))
            return httpx.Response(200, json=_handoff())
        if path == f"{PATH}/{HANDOFF_ID}/cancel":
            return httpx.Response(200, json=_handoff(status="cancelled", released=False))
        if path == f"{PATH}/{HANDOFF_ID}":
            return httpx.Response(200, json=_handoff())
        return httpx.Response(200, json=SANDBOX)


def _client(server: Server) -> NeevAI:
    return NeevAI(
        api_key="k",
        base_url="https://api.example.com",
        org_id="org1",
        project_id="proj1",
        client=httpx.Client(transport=httpx.MockTransport(server)),
    )


def _async_client(server: Server) -> AsyncNeevAI:
    return AsyncNeevAI(
        api_key="k",
        base_url="https://api.example.com",
        org_id="org1",
        project_id="proj1",
        client=httpx.AsyncClient(transport=httpx.MockTransport(server)),
    )


def test_create_get_wait_and_cancel_a_handoff():
    server = Server()
    client = _client(server)
    created = client.sandboxes.create_handoff(SANDBOX_ID, "Log in, then press Done", 600)
    assert created.url == "https://handoff.example/h/abc"
    assert client.sandboxes.get_handoff(SANDBOX_ID, HANDOFF_ID).status.value == "active"
    assert client.sandboxes.wait_for_handoff(SANDBOX_ID, HANDOFF_ID).released
    assert client.sandboxes.cancel_handoff(SANDBOX_ID, HANDOFF_ID).status.value == "cancelled"
    assert server.sent == [
        ("POST", PATH, {"message": "Log in, then press Done", "timeout_seconds": 600}, {}),
        ("GET", f"{PATH}/{HANDOFF_ID}", None, {}),
        ("GET", f"{PATH}/{HANDOFF_ID}/wait", None, {"timeout_seconds": "20"}),
        ("POST", f"{PATH}/{HANDOFF_ID}/cancel", None, {}),
    ]
    client.close()


def test_handle_hands_off_and_waits_across_calls():
    server = Server(releases_after=3)
    client = _client(server)
    sandbox = client.sandboxes.get(SANDBOX_ID)
    created = sandbox.handoff("again")
    assert created.url
    done = sandbox.wait_for_handoff(HANDOFF_ID)
    assert done.released and server.waits == 3
    assert sandbox.get_handoff(HANDOFF_ID).released is False
    assert sandbox.cancel_handoff(HANDOFF_ID).released is False
    assert server.sent[1][2] == {"message": "again"}
    client.close()


def test_wait_returns_still_active_once_timeout_passes():
    server = Server(releases_after=99)
    client = _client(server)
    h = client.sandboxes.wait_for_handoff(SANDBOX_ID, HANDOFF_ID, timeout_ms=0)
    assert h.released is False
    assert server.sent[-1][3] == {"timeout_seconds": "1"}
    client.close()


@pytest.mark.parametrize("timeout_ms", [-1, float("nan"), float("inf"), True])
def test_wait_refuses_a_bad_timeout_before_calling(timeout_ms: Any):
    server = Server()
    client = _client(server)
    with pytest.raises(NeevAIError, match="timeout_ms"):
        client.sandboxes.wait_for_handoff(SANDBOX_ID, HANDOFF_ID, timeout_ms=timeout_ms)
    assert server.sent == []
    client.close()


def test_a_second_handoff_is_a_conflict():
    client = _client(Server(conflict=True))
    with pytest.raises(ConflictError) as info:
        client.sandboxes.create_handoff(SANDBOX_ID, "x")
    assert info.value.code == "handoff_active"
    client.close()


async def test_async_handoff_round_trip():
    server = Server(releases_after=2)
    client = _async_client(server)
    sandbox = await client.sandboxes.get(SANDBOX_ID)
    assert (await sandbox.handoff("Log in", 120)).url
    assert (await sandbox.get_handoff(HANDOFF_ID)).status.value == "active"
    assert (await sandbox.wait_for_handoff(HANDOFF_ID)).released
    assert (await sandbox.cancel_handoff(HANDOFF_ID)).status.value == "cancelled"
    h = await client.sandboxes.wait_for_handoff(SANDBOX_ID, HANDOFF_ID, timeout_ms=0)
    assert h.released
    assert server.sent[1][2] == {"message": "Log in", "timeout_seconds": 120}
    await client.aclose()


def test_handle_without_client_context_refuses():
    from neevai.handles.sandbox import Sandbox

    sandbox = Sandbox(None, _client(Server()).sandboxes.get(SANDBOX_ID).data, None)
    for call in (
        lambda: sandbox.handoff("x"),
        lambda: sandbox.get_handoff(HANDOFF_ID),
        lambda: sandbox.wait_for_handoff(HANDOFF_ID),
        lambda: sandbox.cancel_handoff(HANDOFF_ID),
    ):
        with pytest.raises(NeevAIError, match="no client context"):
            call()


def test_410_is_gone():
    err = error_from_status(410, {"code": "gone", "message": "the handoff ended"}, "req-1")
    assert isinstance(err, GoneError) and err.code == "gone"


def _tools(server: Server) -> SandboxTools:
    sandbox = _client(server).sandboxes.get(SANDBOX_ID)
    tools = SandboxTools(sandbox)
    tools._computer = True
    return tools


def test_tools_hand_off_wait_and_take_back():
    server = Server()
    tools = _tools(server)
    assert tools.call(
        "computer_request_handoff", {"message": "Log in, then press Done", "timeout_seconds": "600"}
    ) == {
        "handoff_id": HANDOFF_ID,
        "status": "active",
        "released": False,
        "url": "https://handoff.example/h/abc",
        "expires_at": "2026-12-24T12:30:00Z",
    }
    assert tools.call("computer_wait_for_control", {"handoff_id": HANDOFF_ID}) == {
        "handoff_id": HANDOFF_ID,
        "status": "done",
        "released": True,
    }
    tools.call("computer_wait_for_control", {"handoff_id": HANDOFF_ID, "timeout_seconds": 99})
    assert tools.call("computer_take_back_control", {"handoff_id": HANDOFF_ID}) == {
        "handoff_id": HANDOFF_ID,
        "status": "cancelled",
        "released": False,
    }
    sent = [(m, p.removeprefix(PATH), b, q) for m, p, b, q in server.sent[1:]]
    assert sent == [
        ("POST", "", {"message": "Log in, then press Done", "timeout_seconds": 600}, {}),
        ("GET", f"/{HANDOFF_ID}/wait", None, {"timeout_seconds": "20"}),
        ("GET", f"/{HANDOFF_ID}/wait", None, {"timeout_seconds": "25"}),
        ("POST", f"/{HANDOFF_ID}/cancel", None, {}),
    ]


def test_tools_answer_a_conflict_with_an_error_result():
    tools = _tools(Server(conflict=True))
    assert tools.call("computer_request_handoff", {"message": "again"}) == {
        "error": "HTTP 409 handoff_active: a person has the desktop"
    }
    assert "error" in tools.call("computer_wait_for_control", {})


def test_tools_are_offered_only_with_a_client_to_make_the_call():
    handoff_tools = [
        "computer_request_handoff",
        "computer_wait_for_control",
        "computer_take_back_control",
    ]
    assert _tools(Server()).names()[-3:] == handoff_tools
    bare = SandboxTools(SimpleNamespace(sandboxes=None))  # type: ignore[arg-type]
    bare._computer = True
    assert bare.names()[-1] == "computer_windows"


def test_tools_are_disabled_without_a_desktop():
    sandbox = SimpleNamespace(sandboxes=None)
    tools = SandboxTools(sandbox)  # type: ignore[arg-type]
    for name in (
        "computer_request_handoff",
        "computer_wait_for_control",
        "computer_take_back_control",
    ):
        assert getattr(tools, name)(
            **({"message": "x"} if "request" in name else {"handoff_id": "h"})
        ) == {"error": f"{name} is not enabled for this agent"}


async def test_async_tools_hand_off_wait_and_take_back():
    server = Server()
    client = _async_client(server)
    tools = AsyncSandboxTools(await client.sandboxes.get(SANDBOX_ID))
    tools._computer = True
    created = await tools.call("computer_request_handoff", {"message": "Log in"})
    assert created["url"] == "https://handoff.example/h/abc"  # type: ignore[typeddict-item]
    assert (await tools.call("computer_wait_for_control", {"handoff_id": HANDOFF_ID}))["released"]  # type: ignore[typeddict-item]
    taken = await tools.call("computer_take_back_control", {"handoff_id": HANDOFF_ID})
    assert taken["status"] == "cancelled"  # type: ignore[typeddict-item]
    disabled = AsyncSandboxTools(await client.sandboxes.get(SANDBOX_ID))
    for name in (
        "computer_request_handoff",
        "computer_wait_for_control",
        "computer_take_back_control",
    ):
        args = {"message": "x"} if "request" in name else {"handoff_id": "h"}
        assert await getattr(disabled, name)(**args) == {
            "error": f"{name} is not enabled for this agent"
        }
    await client.aclose()
