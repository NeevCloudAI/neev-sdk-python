"""Tests for sandbox computer use."""

from __future__ import annotations

import json
from collections.abc import Callable
from typing import Any

import httpx
import pytest

from neevai.errors import (
    ComputerUseNotEnabledError,
    NotFoundError,
    PreconditionFailedError,
    ServiceUnavailableError,
)
from neevai.runtime.connection import AsyncSandboxConnection, SandboxConnection
from neevai.types import ComputerBatchError, ComputerDisplay, ComputerPoint

CONNECT_URL = "https://sbx.example.com"
PNG = b"\x89PNG\r\n\x1a\nfake"
CAPS = {"protocol_version": 1, "features": ["fs", "exec", "computeruse"]}
NOT_ENABLED_MESSAGE = (
    "computer use is not enabled on this sandbox; "
    'create it with desktop={"enabled": True} (at least 2 GB)'
)


def _desktop(request: httpx.Request) -> httpx.Response:
    path = request.url.path
    if path == "/capabilities":
        return httpx.Response(200, json=CAPS)
    if path == "/v1/computeruse/status":
        return httpx.Response(
            200, json={"ready": True, "display": {"kind": "x11", "width": 1280, "height": 800}}
        )
    if path == "/v1/computeruse/screenshot":
        return httpx.Response(200, content=PNG, headers={"Content-Type": "image/png"})
    if path == "/v1/computeruse/batch":
        return httpx.Response(
            200,
            json={
                "results": [{"x": 1, "y": 2}, {}],
                "failed_at": 1,
                "error": {"reason": "out_of_bounds", "message": "x is off screen"},
            },
        )
    return httpx.Response(200, json={"x": 1, "y": 2})


class Recorder:
    """Answers each request with handle and records what was sent."""

    def __init__(self, handle: Callable[[httpx.Request], httpx.Response]):
        self.handle = handle
        self.sent: list[tuple[str, str, Any]] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        assert request.headers["Authorization"] == "Bearer k"
        body = json.loads(request.content) if request.content else None
        self.sent.append((request.method, request.url.path, body))
        return self.handle(request)

    def paths(self) -> list[str]:
        return [path for _, path, _ in self.sent]


def _sync(
    handle: Callable[[httpx.Request], httpx.Response] = _desktop,
) -> tuple[SandboxConnection, Recorder]:
    rec = Recorder(handle)
    client = httpx.Client(transport=httpx.MockTransport(rec))
    return SandboxConnection(CONNECT_URL, "k", 5000, client=client), rec


def _async(
    handle: Callable[[httpx.Request], httpx.Response] = _desktop,
) -> tuple[AsyncSandboxConnection, Recorder]:
    rec = Recorder(handle)
    client = httpx.AsyncClient(transport=httpx.MockTransport(rec))
    return AsyncSandboxConnection(CONNECT_URL, "k", 5000, client=client), rec


def _without_capability(status: int) -> Callable[[httpx.Request], httpx.Response]:
    def handle(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/capabilities":
            if status == 404:
                return httpx.Response(404, text="404 page not found\n")
            return httpx.Response(200, json={"features": ["fs", "exec"]})
        raise AssertionError(f"unexpected call to {request.url.path}")

    return handle


def _refused(reason: str) -> Callable[[httpx.Request], httpx.Response]:
    def handle(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/capabilities":
            return httpx.Response(200, json=CAPS)
        return httpx.Response(
            412,
            json={"reason_code": "failed_precondition", "reason": reason, "message": "no desktop"},
        )

    return handle


EXPECTED_CALLS: list[tuple[str, Any]] = [
    ("/v1/computeruse/mouse/move", {"x": 10, "y": 20}),
    ("/v1/computeruse/mouse/click", {"x": 10, "y": 20, "button": "left", "double": False}),
    ("/v1/computeruse/mouse/click", {"x": 5, "y": 6, "button": "right", "double": True}),
    (
        "/v1/computeruse/mouse/drag",
        {"x": 1, "y": 2, "to_x": 3, "to_y": 4, "button": "left"},
    ),
    (
        "/v1/computeruse/mouse/scroll",
        {"x": 7, "y": 8, "direction": "down", "amount": 3},
    ),
    ("/v1/computeruse/keyboard/type", {"text": "héllo"}),
    ("/v1/computeruse/keyboard/key", {"key": "ctrl+a"}),
]


def test_each_method_sends_its_route_and_body() -> None:
    conn, rec = _sync()
    pc = conn.computer
    assert pc.move(10, 20) == ComputerPoint(x=1, y=2)
    pc.click(10, 20)
    pc.click(5, 6, button="right", double=True)
    pc.drag(1, 2, 3, 4)
    pc.scroll(7, 8, "down", 3)
    pc.type("héllo")
    pc.key("ctrl+a")

    assert rec.sent[0] == ("GET", "/capabilities", None)
    assert [(path, body) for _, path, body in rec.sent[1:]] == EXPECTED_CALLS
    assert {method for method, _, _ in rec.sent[1:]} == {"POST"}


def test_capabilities_are_checked_once() -> None:
    conn, rec = _sync()
    conn.computer.move(1, 1)
    conn.computer.move(2, 2)
    assert rec.paths().count("/capabilities") == 1


def test_status() -> None:
    conn, _ = _sync()
    status = conn.computer.status()
    assert status.ready is True
    assert status.display == ComputerDisplay(kind="x11", width=1280, height=800)


def test_screenshot_returns_image_bytes() -> None:
    conn, rec = _sync()
    assert conn.computer.screenshot() == PNG
    conn.computer.screenshot("jpeg", quality=60)
    assert rec.sent[1:] == [
        ("POST", "/v1/computeruse/screenshot", {"format": "png"}),
        ("POST", "/v1/computeruse/screenshot", {"format": "jpeg", "quality": 60}),
    ]


def test_batch_passes_steps_through() -> None:
    conn, rec = _sync()
    steps: list[dict[str, object]] = [
        {"action": "click", "x": 1, "y": 2},
        {"action": "wait", "wait_ms": 500},
        {"action": "screenshot"},
    ]
    result = conn.computer.batch(steps)
    assert rec.sent[-1] == ("POST", "/v1/computeruse/batch", {"steps": steps})
    assert result.results == [{"x": 1, "y": 2}, {}]
    assert result.failed_at == 1
    assert result.error == ComputerBatchError(reason="out_of_bounds", message="x is off screen")


@pytest.mark.parametrize("status", [200, 404])
def test_missing_capability_raises_before_any_call(status: int) -> None:
    conn, rec = _sync(_without_capability(status))
    with pytest.raises(ComputerUseNotEnabledError) as exc:
        conn.computer.screenshot()
    assert str(exc.value) == NOT_ENABLED_MESSAGE
    with pytest.raises(ComputerUseNotEnabledError):
        conn.computer.click(1, 1)
    assert rec.paths() == ["/capabilities"]


def test_sandbox_not_found_is_not_reported_as_not_enabled() -> None:
    calls = {"n": 0}

    def handle(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/capabilities":
            calls["n"] += 1
            if calls["n"] == 1:
                return httpx.Response(404, json={"error": "sandbox not found"})
        return _desktop(request)

    conn, _ = _sync(handle)
    with pytest.raises(NotFoundError) as exc:
        conn.computer.move(1, 1)
    assert not isinstance(exc.value, ComputerUseNotEnabledError)
    conn.computer.move(1, 1)
    assert calls["n"] == 2


async def test_async_sandbox_not_found_is_raised() -> None:
    def handle(request: httpx.Request) -> httpx.Response:
        return httpx.Response(404, json={"error": "sandbox not found"})

    conn, _ = _async(handle)
    with pytest.raises(NotFoundError):
        await conn.computer.status()


def test_not_enabled_refusal_raises_typed_error() -> None:
    conn, rec = _sync(_refused("computeruse_not_enabled"))
    with pytest.raises(ComputerUseNotEnabledError) as exc:
        conn.computer.type("x")
    assert str(exc.value) == NOT_ENABLED_MESSAGE
    assert isinstance(exc.value.__cause__, PreconditionFailedError)
    with pytest.raises(ComputerUseNotEnabledError):
        conn.computer.type("x")
    assert rec.paths() == ["/capabilities", "/v1/computeruse/keyboard/type"]


def test_other_refusals_are_raised_as_is() -> None:
    conn, _ = _sync(_refused("something_else"))
    with pytest.raises(PreconditionFailedError) as exc:
        conn.computer.key("enter")
    assert not isinstance(exc.value, ComputerUseNotEnabledError)
    assert exc.value.reason == "something_else"


def test_capabilities_failure_is_not_cached() -> None:
    calls = {"n": 0}

    def handle(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/capabilities":
            calls["n"] += 1
            if calls["n"] == 1:
                return httpx.Response(503, json={"reason_code": "unavailable", "message": "x"})
        return _desktop(request)

    conn, _ = _sync(handle)
    with pytest.raises(ServiceUnavailableError):
        conn.computer.move(1, 1)
    conn.computer.move(1, 1)
    assert calls["n"] == 2


async def test_async_methods() -> None:
    conn, rec = _async()
    pc = conn.computer
    await pc.move(10, 20)
    assert await pc.click(10, 20) == ComputerPoint(x=1, y=2)
    await pc.click(5, 6, button="right", double=True)
    await pc.drag(1, 2, 3, 4)
    await pc.scroll(7, 8, "down", 3)
    await pc.type("héllo")
    await pc.key("ctrl+a")
    assert [(path, body) for _, path, body in rec.sent[1:]] == EXPECTED_CALLS

    assert (await pc.status()).ready is True
    assert await pc.screenshot("jpeg", quality=60) == PNG
    result = await pc.batch([{"action": "key", "key": "enter"}])
    assert result.failed_at == 1
    assert rec.paths().count("/capabilities") == 1


@pytest.mark.parametrize("status", [200, 404])
async def test_async_missing_capability(status: int) -> None:
    conn, rec = _async(_without_capability(status))
    with pytest.raises(ComputerUseNotEnabledError):
        await conn.computer.status()
    assert rec.paths() == ["/capabilities"]


async def test_async_not_enabled_refusal() -> None:
    conn, _ = _async(_refused("computeruse_not_enabled"))
    with pytest.raises(ComputerUseNotEnabledError):
        await conn.computer.screenshot()


async def test_async_other_refusals_are_raised_as_is() -> None:
    conn, _ = _async(_refused("something_else"))
    with pytest.raises(PreconditionFailedError) as exc:
        await conn.computer.move(1, 1)
    assert not isinstance(exc.value, ComputerUseNotEnabledError)


@pytest.mark.parametrize("status", [200, 404])
def test_is_enabled_reports_a_missing_desktop_without_raising(status: int) -> None:
    conn, rec = _sync(_without_capability(status))
    assert conn.computer.is_enabled() is False
    assert conn.computer.is_enabled() is False
    assert rec.paths() == ["/capabilities"]


def test_is_enabled_reports_a_desktop_and_shares_the_check_with_calls() -> None:
    conn, rec = _sync()
    assert conn.computer.is_enabled() is True
    conn.computer.key("enter")
    assert rec.paths() == ["/capabilities", "/v1/computeruse/keyboard/key"]


async def test_async_is_enabled() -> None:
    conn, rec = _async()
    assert await conn.computer.is_enabled() is True
    assert await conn.computer.is_enabled() is True
    absent, _ = _async(_without_capability(200))
    assert await absent.computer.is_enabled() is False
    assert rec.paths() == ["/capabilities"]
