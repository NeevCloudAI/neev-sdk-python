"""DevTools access to the browser running in the sandbox, for Playwright or any CDP client."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Protocol

from neevai.errors import BrowserNotRunningError, PreconditionFailedError
from neevai.types import BrowserCDPEndpoint

if TYPE_CHECKING:
    from neevai.runtime.connection import AsyncSandboxConnection, SandboxConnection

_CDP_PATH = "/v1/browser/cdp"
_NOT_RUNNING_REASON = "browser_not_running"


class _Chromium(Protocol):
    def connect_over_cdp(self, endpoint_url: str, **kwargs: Any) -> Any: ...


def _endpoint(connect_url: str, headers: dict[str, str]) -> BrowserCDPEndpoint:
    return BrowserCDPEndpoint(url=connect_url + _CDP_PATH, headers=dict(headers))


def _not_running(err: PreconditionFailedError) -> Exception:
    return BrowserNotRunningError() if err.reason == _NOT_RUNNING_REASON else err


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
        """Returns the https DevTools URL and the headers to send with it.

        Pass both to a CDP client as they are, such as Playwright's
        ``chromium.connect_over_cdp(e.url, headers=e.headers)``; it finds the WebSocket itself.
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

    def connect_playwright(self, chromium: _Chromium, **kwargs: Any) -> Any:
        """Connects Playwright's sync ``chromium`` to the sandbox's browser and returns the ``Browser``.

        ``kwargs`` go to ``connect_over_cdp``. The SDK does not depend on Playwright;
        install it yourself.

        Raises:
            BrowserNotRunningError: No browser in the sandbox is open to DevTools.
        """
        self.version()
        endpoint = self.cdp_url()
        return chromium.connect_over_cdp(endpoint.url, headers=endpoint.headers, **kwargs)


class AsyncSandboxBrowser:
    """Async variant of :class:`SandboxBrowser`. Reached via ``sandbox.browser``."""

    def __init__(self, connection: AsyncSandboxConnection):
        self._conn = connection

    def cdp_url(self) -> BrowserCDPEndpoint:
        """Returns the DevTools URL and headers. See :meth:`SandboxBrowser.cdp_url`."""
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

    async def connect_playwright(self, chromium: _Chromium, **kwargs: Any) -> Any:
        """Connects Playwright's async ``chromium`` and returns the ``Browser``. See :meth:`SandboxBrowser.connect_playwright`."""
        await self.version()
        endpoint = self.cdp_url()
        return await chromium.connect_over_cdp(endpoint.url, headers=endpoint.headers, **kwargs)
