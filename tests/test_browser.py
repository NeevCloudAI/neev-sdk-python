"""Tests for DevTools access to the sandbox's browser."""

from __future__ import annotations

import importlib.abc
import importlib.machinery
import sys
from collections.abc import Sequence
from types import ModuleType
from typing import Any

import httpx
import pytest

from neevai.client import AsyncNeevAI, NeevAI
from neevai.errors import BrowserNotRunningError, PreconditionFailedError
from neevai.runtime import browser as browser_module
from neevai.runtime.connection import AsyncSandboxConnection, SandboxConnection
from neevai.types import BrowserCDPEndpoint
from tests.test_sandbox import _mark_ready

CONNECT_URL = "https://sbx.example.com"
VERSION = {"Browser": "Chrome/140.0", "Protocol-Version": "1.3"}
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


def not_running_then_running(failures: int) -> Any:
    calls = {"n": 0}
    refuse = refused("browser_not_running")

    def handle(request: httpx.Request) -> httpx.Response:
        calls["n"] += 1
        return refuse(request) if calls["n"] <= failures else running(request)

    handle.calls = calls  # type: ignore[attr-defined]
    return handle


class FakeClock:
    """Stands in for the module's clock and sleeps so waits take no real time."""

    def __init__(self) -> None:
        self.now = 1000.0
        self.sleeps: list[float] = []

    def sleep(self, seconds: float) -> None:
        self.sleeps.append(seconds)
        self.now += seconds

    async def async_sleep(self, seconds: float) -> None:
        self.sleep(seconds)


@pytest.fixture
def clock(monkeypatch: pytest.MonkeyPatch) -> FakeClock:
    fake = FakeClock()
    monkeypatch.setattr(browser_module, "_now", lambda: fake.now)
    monkeypatch.setattr(browser_module, "_sleep", fake.sleep)
    monkeypatch.setattr(browser_module, "_async_sleep", fake.async_sleep)
    return fake


def sync_conn(handle: Any = running) -> SandboxConnection:
    client = httpx.Client(transport=httpx.MockTransport(handle))
    return SandboxConnection(CONNECT_URL + "/", "k", 5000, client=client, sandbox_id="sb-1")


def async_conn(handle: Any = running) -> AsyncSandboxConnection:
    client = httpx.AsyncClient(transport=httpx.MockTransport(handle))
    return AsyncSandboxConnection(CONNECT_URL, "k", 5000, client=client, sandbox_id="sb-1")


EXPECTED = BrowserCDPEndpoint(
    url="wss://sbx.example.com/v1/browser/cdp",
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


@pytest.mark.parametrize(
    "connect_url,url",
    [
        ("https://sbx.example.com", "wss://sbx.example.com/v1/browser/cdp"),
        ("https://sbx.example.com/", "wss://sbx.example.com/v1/browser/cdp"),
        ("http://127.0.0.1:8080", "ws://127.0.0.1:8080/v1/browser/cdp"),
    ],
)
def test_cdp_url_is_the_websocket_route(connect_url: str, url: str):
    client = httpx.Client(transport=httpx.MockTransport(running))
    conn = SandboxConnection(connect_url, "k", 5000, client=client)
    assert conn.browser.cdp_url() == BrowserCDPEndpoint(
        url=url, headers={"Authorization": "Bearer k"}
    )
    aclient = httpx.AsyncClient(transport=httpx.MockTransport(running))
    aconn = AsyncSandboxConnection(connect_url, "k", 5000, client=aclient)
    assert aconn.browser.cdp_url().url == url


def test_cdp_url_carries_the_runtime_auth_headers():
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
    assert chromium.calls[0][0] == "wss://sbx.example.com/v1/browser/cdp"


def test_callers_headers_are_sent_and_auth_wins():
    chromium = FakeChromium()
    headers = {"X-Trace": "t1", "authorization": "Bearer other", "x-sandbox-id": "sb-2"}
    sync_conn().browser.connect_playwright(chromium, headers=headers)
    assert chromium.calls == [(EXPECTED.url, {"headers": {"X-Trace": "t1", **EXPECTED.headers}})]
    assert headers["authorization"] == "Bearer other"


def test_connect_playwright_waits_for_the_browser_to_start(clock: FakeClock):
    handle = not_running_then_running(3)
    chromium = FakeChromium()
    assert sync_conn(handle).browser.connect_playwright(chromium) == "browser"
    assert handle.calls["n"] == 4
    assert clock.sleeps == [0.5, 0.5, 0.5]


def test_connect_playwright_times_out(clock: FakeClock):
    chromium = FakeChromium()
    with pytest.raises(BrowserNotRunningError):
        sync_conn(refused("browser_not_running")).browser.connect_playwright(
            chromium, start_timeout=1.2
        )
    assert clock.sleeps == [0.5, 0.5, pytest.approx(0.2)]
    assert chromium.calls == []


def test_a_zero_start_timeout_asks_once(clock: FakeClock):
    handle = not_running_then_running(1)
    with pytest.raises(BrowserNotRunningError):
        sync_conn(handle).browser.connect_playwright(FakeChromium(), start_timeout=0)
    assert handle.calls["n"] == 1
    assert clock.sleeps == []


@pytest.mark.parametrize(
    "handle,error",
    [
        (refused("other"), PreconditionFailedError),
        (lambda r: httpx.Response(401, json={"message": "bad key"}), Exception),
    ],
)
def test_other_errors_are_not_retried(clock: FakeClock, handle: Any, error: type[Exception]):
    calls = {"n": 0}

    def counted(request: httpx.Request) -> httpx.Response:
        calls["n"] += 1
        return handle(request)

    with pytest.raises(error) as exc:
        sync_conn(counted).browser.connect_playwright(FakeChromium())
    assert not isinstance(exc.value, BrowserNotRunningError)
    assert calls["n"] == 1
    assert clock.sleeps == []


async def test_async_browser():
    conn = async_conn()
    assert conn.browser.cdp_url() == EXPECTED
    assert await conn.browser.version() == VERSION
    chromium = AsyncFakeChromium()
    assert await conn.browser.connect_playwright(chromium) == "browser"
    assert chromium.calls == [(EXPECTED.url, {"headers": EXPECTED.headers})]


async def test_async_waits_times_out_and_merges_headers(clock: FakeClock):
    handle = not_running_then_running(2)
    chromium = AsyncFakeChromium()
    browser = async_conn(handle).browser
    assert await browser.connect_playwright(chromium, headers={"X-Trace": "t1"}) == "browser"
    assert chromium.calls == [(EXPECTED.url, {"headers": {"X-Trace": "t1", **EXPECTED.headers}})]
    assert clock.sleeps == [0.5, 0.5]
    with pytest.raises(BrowserNotRunningError):
        await async_conn(refused("browser_not_running")).browser.connect_playwright(
            chromium, start_timeout=0.7
        )
    assert clock.sleeps[2:] == [0.5, pytest.approx(0.2)]


async def test_async_errors(clock: FakeClock):
    with pytest.raises(BrowserNotRunningError):
        await async_conn(refused("browser_not_running")).browser.version()
    chromium = AsyncFakeChromium()
    with pytest.raises(PreconditionFailedError) as exc:
        await async_conn(refused("other")).browser.connect_playwright(chromium)
    assert not isinstance(exc.value, BrowserNotRunningError)
    assert chromium.calls == []


class _NoPlaywright(importlib.abc.MetaPathFinder):
    def find_spec(
        self, name: str, path: Sequence[str] | None, target: ModuleType | None = None
    ) -> importlib.machinery.ModuleSpec | None:
        if name == "playwright" or name.startswith("playwright."):
            raise AssertionError(f"the SDK imported {name}")
        return None


async def test_playwright_is_never_imported(monkeypatch: pytest.MonkeyPatch):
    for name in [m for m in sys.modules if m == "playwright" or m.startswith("playwright.")]:
        monkeypatch.delitem(sys.modules, name)
    monkeypatch.setattr(sys, "meta_path", [_NoPlaywright(), *sys.meta_path])
    with pytest.raises(AssertionError, match="imported playwright"):
        __import__("playwright")
    sync = sync_conn().browser
    sync.cdp_url()
    sync.version()
    sync.connect_playwright(FakeChromium())
    asynchronous = async_conn().browser
    await asynchronous.version()
    await asynchronous.connect_playwright(AsyncFakeChromium())


def test_sandbox_handle_exposes_the_browser(mock_transport: httpx.Client):
    client = NeevAI(api_key="test", org_id="org1", project_id="proj1", client=mock_transport)
    sb = client.sandboxes.create({"name": "s1", "sandbox_template_id": "sb-ubuntu-26-04-dev"})
    _mark_ready(sb, connect_url="https://sbx.example.com")
    assert sb.browser.cdp_url().url == "wss://sbx.example.com/v1/browser/cdp"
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
    assert sb.browser.cdp_url().url == "wss://sbx.example.com/v1/browser/cdp"
    await client.aclose()


async def test_real_sleeps_and_clock_advance():
    before = browser_module._now()
    browser_module._sleep(0.01)
    await browser_module._async_sleep(0.01)
    assert browser_module._now() - before >= 0.02
