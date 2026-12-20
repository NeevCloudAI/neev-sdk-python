"""Tests for DevTools access to the sandbox's browser."""

from __future__ import annotations

import sys
from typing import Any

import httpx
import pytest

from neevai.client import AsyncNeevAI, NeevAI
from neevai.errors import BrowserNotRunningError, PreconditionFailedError
from neevai.runtime.connection import AsyncSandboxConnection, SandboxConnection
from neevai.types import BrowserCDPEndpoint
from tests.test_sandbox import _mark_ready

CONNECT_URL = "https://sbx.example.com"
VERSION = {
    "Browser": "Chrome/140.0",
    "webSocketDebuggerUrl": "wss://sbx.example.com/v1/browser/cdp",
}
NOT_RUNNING_MESSAGE = (
    "no browser is listening for DevTools in this sandbox: start a Chromium-based browser "
    "with --remote-debugging-port=9222, its own --user-data-dir and --no-sandbox, "
    "or run `chromium` in the Playwright template"
)


def running(request: httpx.Request) -> httpx.Response:
    assert request.method == "GET"
    assert request.url.path == "/v1/browser/cdp/json/version"
    assert request.headers["Authorization"] == "Bearer k"
    return httpx.Response(200, json=VERSION)


def refused(reason: str) -> Any:
    def handle(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            412,
            json={"reason_code": "failed_precondition", "reason": reason, "message": "no browser"},
        )

    return handle


def sync_conn(handle: Any = running) -> SandboxConnection:
    client = httpx.Client(transport=httpx.MockTransport(handle))
    return SandboxConnection(CONNECT_URL + "/", "k", 5000, client=client, sandbox_id="sb-1")


def async_conn(handle: Any = running) -> AsyncSandboxConnection:
    client = httpx.AsyncClient(transport=httpx.MockTransport(handle))
    return AsyncSandboxConnection(CONNECT_URL, "k", 5000, client=client, sandbox_id="sb-1")


EXPECTED = BrowserCDPEndpoint(
    url="https://sbx.example.com/v1/browser/cdp",
    headers={"Authorization": "Bearer k", "X-Sandbox-Id": "sb-1"},
)


class FakeChromium:
    def __init__(self) -> None:
        self.calls: list[tuple[str, dict[str, Any]]] = []

    def connect_over_cdp(self, endpoint_url: str, **kwargs: Any) -> str:
        self.calls.append((endpoint_url, kwargs))
        return "browser"


class AsyncFakeChromium(FakeChromium):
    async def connect_over_cdp(self, endpoint_url: str, **kwargs: Any) -> str:  # type: ignore[override]
        return super().connect_over_cdp(endpoint_url, **kwargs)


def test_cdp_url_is_the_https_route_with_the_runtime_auth_headers():
    endpoint = sync_conn().browser.cdp_url()
    assert endpoint == EXPECTED
    endpoint.headers["Authorization"] = "changed"
    assert sync_conn().browser.cdp_url() == EXPECTED


def test_version_returns_the_browser_fields():
    assert sync_conn().browser.version() == VERSION


def test_browser_not_running_is_a_typed_error():
    with pytest.raises(BrowserNotRunningError) as exc:
        sync_conn(refused("browser_not_running")).browser.version()
    assert str(exc.value) == NOT_RUNNING_MESSAGE
    assert isinstance(exc.value.__cause__, PreconditionFailedError)


def test_other_412s_are_raised_as_is():
    with pytest.raises(PreconditionFailedError) as exc:
        sync_conn(refused("something_else")).browser.version()
    assert exc.value.reason == "something_else"


def test_connect_playwright_passes_the_url_and_headers():
    chromium = FakeChromium()
    assert sync_conn().browser.connect_playwright(chromium, timeout=5000) == "browser"
    assert chromium.calls == [(EXPECTED.url, {"headers": EXPECTED.headers, "timeout": 5000})]


def test_connect_playwright_fails_fast_without_a_browser():
    chromium = FakeChromium()
    with pytest.raises(BrowserNotRunningError):
        sync_conn(refused("browser_not_running")).browser.connect_playwright(chromium)
    assert chromium.calls == []


async def test_async_browser():
    conn = async_conn()
    assert conn.browser.cdp_url() == EXPECTED
    assert await conn.browser.version() == VERSION
    chromium = AsyncFakeChromium()
    assert await conn.browser.connect_playwright(chromium) == "browser"
    assert chromium.calls == [(EXPECTED.url, {"headers": EXPECTED.headers})]


async def test_async_errors():
    with pytest.raises(BrowserNotRunningError):
        await async_conn(refused("browser_not_running")).browser.version()
    chromium = AsyncFakeChromium()
    with pytest.raises(PreconditionFailedError) as exc:
        await async_conn(refused("other")).browser.connect_playwright(chromium)
    assert not isinstance(exc.value, BrowserNotRunningError)
    assert chromium.calls == []


def test_playwright_is_never_imported():
    sync_conn().browser.connect_playwright(FakeChromium())
    assert "playwright" not in sys.modules


def test_sandbox_handle_exposes_the_browser(mock_transport: httpx.Client):
    client = NeevAI(api_key="test", org_id="org1", project_id="proj1", client=mock_transport)
    sb = client.sandboxes.create({"name": "s1", "sandbox_template_id": "sb-ubuntu-26-04-dev"})
    _mark_ready(sb, connect_url="https://sbx.example.com")
    assert sb.browser.cdp_url().url == "https://sbx.example.com/v1/browser/cdp"
    assert sb.browser is sb._connection().browser
    client.close()


async def test_async_sandbox_handle_exposes_the_browser(async_mock_transport: httpx.AsyncClient):
    from tests.conftest import _FAKE_DB

    client = AsyncNeevAI(
        api_key="test", org_id="org1", project_id="proj1", client=async_mock_transport
    )
    sb = await client.sandboxes.create({"sandbox_template_id": "sb-x"})
    _FAKE_DB["sandboxes"][sb.id].update(phase="Ready", connect_url="https://sbx.example.com")
    await sb.refresh()
    assert sb.browser.cdp_url().url == "https://sbx.example.com/v1/browser/cdp"
    await client.aclose()
