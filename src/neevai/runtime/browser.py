"""DevTools access to the browser running in the sandbox, for Playwright or any CDP client."""

from __future__ import annotations

import asyncio
import re
import time
from typing import TYPE_CHECKING, Any

from neevai.errors import BrowserNotRunningError, PreconditionFailedError
from neevai.types import BrowserCDPEndpoint

if TYPE_CHECKING:
    from neevai.runtime.connection import AsyncSandboxConnection, SandboxConnection

_CDP_PATH = "/v1/browser/cdp"
_NOT_RUNNING_REASON = "browser_not_running"
_RETRY_EVERY_S = 0.5
_DEFAULT_START_TIMEOUT_S = 15.0


def _sleep(seconds: float) -> None:
    time.sleep(seconds)


async def _async_sleep(seconds: float) -> None:
    await asyncio.sleep(seconds)


def _now() -> float:
    return time.monotonic()


def _endpoint(connect_url: str, headers: dict[str, str]) -> BrowserCDPEndpoint:
    ws_base = re.sub(r"^http", "ws", connect_url.rstrip("/"))
    return BrowserCDPEndpoint(url=ws_base + _CDP_PATH, headers=dict(headers))


def _not_running(err: PreconditionFailedError) -> Exception:
    return BrowserNotRunningError() if err.reason == _NOT_RUNNING_REASON else err


def _cdp_kwargs(endpoint: BrowserCDPEndpoint, kwargs: dict[str, Any]) -> dict[str, Any]:
    extra: dict[str, str] = kwargs.pop("headers", None) or {}
    # Header names are case-insensitive, so the sandbox's auth headers replace any spelling.
    ours = {name.lower() for name in endpoint.headers}
    kept = {k: v for k, v in extra.items() if k.lower() not in ours}
    return {**kwargs, "headers": {**kept, **endpoint.headers}}


def _retry_in(deadline: float) -> float | None:
    """Returns how long to wait before asking again, or None once the deadline has passed."""
    left = deadline - _now()
    return min(_RETRY_EVERY_S, left) if left > 0 else None


class SandboxBrowser:
    """Connects DevTools clients to the sandbox's browser. Reached via ``sandbox.browser``.

    Any Chromium-based browser in the sandbox started with ``--remote-debugging-port=9222``,
    its own ``--user-data-dir`` and ``--no-sandbox`` works, headless or on a desktop.
    In the Playwright template (``sb-ubuntu-26-04-playwright``), ``chromium`` starts one that way.
    At most four DevTools connections per sandbox are open at once.
    """

    def __init__(self, connection: SandboxConnection):
        self._conn = connection

    def cdp_url(self) -> BrowserCDPEndpoint:
        """Returns the DevTools WebSocket URL (``wss://``) and the headers to send with it.

        Pass both to a CDP client as they are, such as Playwright's
        ``chromium.connect_over_cdp(e.url, headers=e.headers)``.
        """
        transport = self._conn._transport
        return _endpoint(transport.connect_url, transport._auth_headers())

    def version(self) -> dict[str, Any]:
        """Returns the browser's DevTools version, including ``Browser``.

        Raises:
            BrowserNotRunningError: No browser in the sandbox is open to DevTools.
        """
        try:
            response = self._conn._transport.request(method="GET", path=f"{_CDP_PATH}/json/version")
        except PreconditionFailedError as err:
            raise _not_running(err) from err
        data: dict[str, Any] = response.json()
        return data

    def connect_playwright(
        self, chromium: Any, *, start_timeout: float = _DEFAULT_START_TIMEOUT_S, **kwargs: Any
    ) -> Any:
        """Connects Playwright's sync ``chromium`` to the sandbox's browser and returns the ``Browser``.

        A browser started just before may not listen yet, so this asks again about every
        0.5 s for up to ``start_timeout`` seconds; 0 asks once. ``kwargs`` go to
        ``connect_over_cdp``, and ``headers`` there are sent along with the sandbox's own.
        The SDK does not depend on Playwright; install it yourself.

        Raises:
            BrowserNotRunningError: No browser listened for DevTools within ``start_timeout``.
        """
        deadline = _now() + start_timeout
        while True:
            try:
                self.version()
                break
            except BrowserNotRunningError:
                wait = _retry_in(deadline)
                if wait is None:
                    raise
                _sleep(wait)
        endpoint = self.cdp_url()
        return chromium.connect_over_cdp(endpoint.url, **_cdp_kwargs(endpoint, kwargs))


class AsyncSandboxBrowser:
    """Async variant of :class:`SandboxBrowser`. Reached via ``sandbox.browser``."""

    def __init__(self, connection: AsyncSandboxConnection):
        self._conn = connection

    def cdp_url(self) -> BrowserCDPEndpoint:
        """Returns the DevTools WebSocket URL and headers. See :meth:`SandboxBrowser.cdp_url`."""
        transport = self._conn._transport
        return _endpoint(transport.connect_url, transport._auth_headers())

    async def version(self) -> dict[str, Any]:
        """Returns the browser's DevTools version. See :meth:`SandboxBrowser.version`."""
        try:
            response = await self._conn._transport.request(
                method="GET", path=f"{_CDP_PATH}/json/version"
            )
        except PreconditionFailedError as err:
            raise _not_running(err) from err
        data: dict[str, Any] = response.json()
        return data

    async def connect_playwright(
        self, chromium: Any, *, start_timeout: float = _DEFAULT_START_TIMEOUT_S, **kwargs: Any
    ) -> Any:
        """Connects Playwright's async ``chromium`` and returns the ``Browser``. See :meth:`SandboxBrowser.connect_playwright`."""
        deadline = _now() + start_timeout
        while True:
            try:
                await self.version()
                break
            except BrowserNotRunningError:
                wait = _retry_in(deadline)
                if wait is None:
                    raise
                await _async_sleep(wait)
        endpoint = self.cdp_url()
        return await chromium.connect_over_cdp(endpoint.url, **_cdp_kwargs(endpoint, kwargs))
