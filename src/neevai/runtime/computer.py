"""Computer use on the sandbox runtime: screenshots, mouse and keyboard on the sandbox
desktop, in sandboxes created with a desktop."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import TYPE_CHECKING, Any, Literal, cast

import httpx

from neevai.errors import ComputerUseNotEnabledError, NotFoundError, PreconditionFailedError
from neevai.types import ComputerBatchResult, ComputerPoint, ComputerStatus

if TYPE_CHECKING:
    from neevai.runtime.connection import AsyncSandboxConnection, SandboxConnection

_JSON_HEADERS = {"Content-Type": "application/json"}
_FEATURE = "computeruse"
_NOT_ENABLED_REASON = "computeruse_not_enabled"

Button = Literal["left", "right", "middle"]
Direction = Literal["up", "down", "left", "right"]
ImageFormat = Literal["png", "jpeg"]


def _has_feature(response: httpx.Response) -> bool:
    data: Any = response.json()
    if not isinstance(data, dict):
        return False
    features = cast(dict[str, Any], data).get("features")
    return isinstance(features, list) and _FEATURE in features


def _route_missing(err: NotFoundError) -> bool:
    # An older daemon's mux answers plain text; a JSON 404 means the sandbox itself is gone.
    return not err.body or set(err.body) == {"details"}


def _screenshot_body(format: ImageFormat, quality: int | None) -> dict[str, object]:
    body: dict[str, object] = {"format": format}
    if quality is not None:
        body["quality"] = quality
    return body


def _click_body(x: int, y: int, button: Button, double: bool) -> dict[str, object]:
    return {"x": x, "y": y, "button": button, "double": double}


def _drag_body(x: int, y: int, to_x: int, to_y: int, button: Button) -> dict[str, object]:
    return {"x": x, "y": y, "to_x": to_x, "to_y": to_y, "button": button}


def _scroll_body(x: int, y: int, direction: Direction, amount: int) -> dict[str, object]:
    return {"x": x, "y": y, "direction": direction, "amount": amount}


def _batch_body(steps: Sequence[Mapping[str, object]]) -> dict[str, object]:
    return {"steps": [dict(step) for step in steps]}


class SandboxComputer:
    """Sees and drives the sandbox desktop. Reached via ``sandbox.computer``."""

    def __init__(self, connection: SandboxConnection):
        self._conn = connection
        # The desktop is fixed at create, so one capability check holds for the connection.
        self._enabled: bool | None = None

    def status(self) -> ComputerStatus:
        """Reports whether the desktop is up and its size in pixels."""
        return ComputerStatus.model_validate(self._post("status", {}).json())

    def screenshot(self, format: ImageFormat = "png", quality: int | None = None) -> bytes:
        """Returns the whole screen as PNG or JPEG bytes; ``quality`` applies to JPEG."""
        return self._post("screenshot", _screenshot_body(format, quality)).content

    def move(self, x: int, y: int) -> ComputerPoint:
        """Moves the pointer to ``x``, ``y``."""
        return ComputerPoint.model_validate(self._post("mouse/move", {"x": x, "y": y}).json())

    def click(
        self, x: int, y: int, *, button: Button = "left", double: bool = False
    ) -> ComputerPoint:
        """Clicks ``button`` at ``x``, ``y``, twice when ``double`` is true."""
        return ComputerPoint.model_validate(
            self._post("mouse/click", _click_body(x, y, button, double)).json()
        )

    def drag(
        self, x: int, y: int, to_x: int, to_y: int, *, button: Button = "left"
    ) -> ComputerPoint:
        """Presses ``button`` at ``x``, ``y``, moves to ``to_x``, ``to_y`` and releases."""
        return ComputerPoint.model_validate(
            self._post("mouse/drag", _drag_body(x, y, to_x, to_y, button)).json()
        )

    def scroll(self, x: int, y: int, direction: Direction, amount: int = 1) -> ComputerPoint:
        """Scrolls ``amount`` notches (at most 50) in ``direction`` with the pointer at ``x``, ``y``."""
        return ComputerPoint.model_validate(
            self._post("mouse/scroll", _scroll_body(x, y, direction, amount)).json()
        )

    def type(self, text: str) -> None:
        """Types ``text``, up to 4096 characters, into the focused window."""
        self._post("keyboard/type", {"text": text})

    def key(self, key: str) -> None:
        """Presses one key or combination, such as ``enter`` or ``ctrl+l``."""
        self._post("keyboard/key", {"key": key})

    def batch(self, steps: Sequence[Mapping[str, object]]) -> ComputerBatchResult:
        """Runs up to 32 ``{"action": ..., **fields}`` steps in order, stopping at the first that fails.

        A step that fails while running comes back in ``failed_at`` and ``error``; a malformed
        batch (an invalid step, over 32 steps, too much typed text) is refused with a 4xx and raises.
        """
        return ComputerBatchResult.model_validate(self._post("batch", _batch_body(steps)).json())

    def is_enabled(self) -> bool:
        """Reports whether the sandbox has a desktop, asking the runtime once per connection."""
        if self._enabled is None:
            try:
                self._enabled = _has_feature(
                    self._conn._transport.request(method="GET", path="/capabilities")
                )
            except NotFoundError as err:
                if not _route_missing(err):
                    raise
                self._enabled = False
        return self._enabled

    def _post(self, route: str, body: dict[str, object]) -> httpx.Response:
        self._require_enabled()
        try:
            return self._conn._transport.request(
                method="POST",
                path=f"/v1/computeruse/{route}",
                headers=_JSON_HEADERS,
                body=body,
            )
        except PreconditionFailedError as err:
            if err.reason != _NOT_ENABLED_REASON:
                raise
            self._enabled = False
            raise ComputerUseNotEnabledError() from err

    def _require_enabled(self) -> None:
        if not self.is_enabled():
            raise ComputerUseNotEnabledError()


class AsyncSandboxComputer:
    """Async variant of :class:`SandboxComputer`. Reached via ``sandbox.computer``."""

    def __init__(self, connection: AsyncSandboxConnection):
        self._conn = connection
        # The desktop is fixed at create, so one capability check holds for the connection.
        self._enabled: bool | None = None

    async def status(self) -> ComputerStatus:
        """Reports whether the desktop is up and its size in pixels."""
        return ComputerStatus.model_validate((await self._post("status", {})).json())

    async def screenshot(self, format: ImageFormat = "png", quality: int | None = None) -> bytes:
        """Returns the whole screen as PNG or JPEG bytes; ``quality`` applies to JPEG."""
        return (await self._post("screenshot", _screenshot_body(format, quality))).content

    async def move(self, x: int, y: int) -> ComputerPoint:
        """Moves the pointer to ``x``, ``y``."""
        response = await self._post("mouse/move", {"x": x, "y": y})
        return ComputerPoint.model_validate(response.json())

    async def click(
        self, x: int, y: int, *, button: Button = "left", double: bool = False
    ) -> ComputerPoint:
        """Clicks ``button`` at ``x``, ``y``, twice when ``double`` is true."""
        response = await self._post("mouse/click", _click_body(x, y, button, double))
        return ComputerPoint.model_validate(response.json())

    async def drag(
        self, x: int, y: int, to_x: int, to_y: int, *, button: Button = "left"
    ) -> ComputerPoint:
        """Presses ``button`` at ``x``, ``y``, moves to ``to_x``, ``to_y`` and releases."""
        response = await self._post("mouse/drag", _drag_body(x, y, to_x, to_y, button))
        return ComputerPoint.model_validate(response.json())

    async def scroll(self, x: int, y: int, direction: Direction, amount: int = 1) -> ComputerPoint:
        """Scrolls ``amount`` notches (at most 50) in ``direction`` with the pointer at ``x``, ``y``."""
        response = await self._post("mouse/scroll", _scroll_body(x, y, direction, amount))
        return ComputerPoint.model_validate(response.json())

    async def type(self, text: str) -> None:
        """Types ``text``, up to 4096 characters, into the focused window."""
        await self._post("keyboard/type", {"text": text})

    async def key(self, key: str) -> None:
        """Presses one key or combination, such as ``enter`` or ``ctrl+l``."""
        await self._post("keyboard/key", {"key": key})

    async def batch(self, steps: Sequence[Mapping[str, object]]) -> ComputerBatchResult:
        """Runs up to 32 steps in order; failures as for ``SandboxComputer.batch``."""
        response = await self._post("batch", _batch_body(steps))
        return ComputerBatchResult.model_validate(response.json())

    async def is_enabled(self) -> bool:
        """Reports whether the sandbox has a desktop. See :meth:`SandboxComputer.is_enabled`."""
        if self._enabled is None:
            try:
                self._enabled = _has_feature(
                    await self._conn._transport.request(method="GET", path="/capabilities")
                )
            except NotFoundError as err:
                if not _route_missing(err):
                    raise
                self._enabled = False
        return self._enabled

    async def _post(self, route: str, body: dict[str, object]) -> httpx.Response:
        await self._require_enabled()
        try:
            return await self._conn._transport.request(
                method="POST",
                path=f"/v1/computeruse/{route}",
                headers=_JSON_HEADERS,
                body=body,
            )
        except PreconditionFailedError as err:
            if err.reason != _NOT_ENABLED_REASON:
                raise
            self._enabled = False
            raise ComputerUseNotEnabledError() from err

    async def _require_enabled(self) -> None:
        if not await self.is_enabled():
            raise ComputerUseNotEnabledError()
