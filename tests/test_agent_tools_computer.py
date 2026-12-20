"""Tests for the computer_* agent tools over a mocked sandbox runtime."""

from __future__ import annotations

import base64
import json
from collections.abc import Callable
from types import SimpleNamespace
from typing import Any

import httpx
import pytest

from neevai.agent_tools import FATAL_RESULT, AsyncSandboxTools, SandboxTools
from neevai.errors import AuthenticationError, ServiceUnavailableError
from tests.test_agent_tools import SAFE_TOOLS
from tests.test_computer import (
    NOT_ENABLED_MESSAGE,
    PNG,
    SHOT,
    TOKEN,
    WINDOWS,
    Recorder,
    _async,
    _desktop,
    _refused,
    _sync,
    _without_capability,
)

COMPUTER_TOOLS = [
    "computer_screenshot",
    "computer_click",
    "computer_type",
    "computer_key",
    "computer_cursor_position",
    "computer_windows",
]
PNG_B64 = base64.b64encode(PNG).decode()
TOKEN_NOTE = f" Token: {TOKEN}; pass it as if_changed_since next time."
SCREENSHOT_TEXT = (
    "Screenshot of 1024x576 pixels. computer_click takes x and y in these pixels, "
    "from the top left corner, with the same scale_to or max_long_edge." + TOKEN_NOTE
)
SCREENSHOT = {
    "data": PNG_B64,
    "media_type": "image/jpeg",
    "width": 1024,
    "height": 576,
    "text": SCREENSHOT_TEXT,
    "token": TOKEN,
}
IMAGE = {"data": PNG_B64, "media_type": "image/jpeg", "width": 1024, "height": 576}
POINT = {"x": 1, "y": 2, "display_x": 3, "display_y": 4}
SIZE_TEXT = SCREENSHOT_TEXT.replace(TOKEN_NOTE, "")
UNCHANGED_TEXT = "The screen has not changed since that token." + TOKEN_NOTE
DESKTOP_NOT_READY = {"error": "the desktop is not ready; try again shortly"}
Handler = Callable[[httpx.Request], httpx.Response]


def sync_tools(handle: Handler = _desktop) -> tuple[SandboxTools, Recorder]:
    conn, rec = _sync(handle)
    sandbox = SimpleNamespace(computer=conn.computer, sandboxes=None)
    return SandboxTools.create(sandbox), rec  # type: ignore[arg-type]


async def async_tools(handle: Handler = _desktop) -> tuple[AsyncSandboxTools, Recorder]:
    conn, rec = _async(handle)
    sandbox = SimpleNamespace(computer=conn.computer, sandboxes=None)
    return await AsyncSandboxTools.create(sandbox), rec  # type: ignore[arg-type]


def posts(rec: Recorder) -> list[tuple[str, Any]]:
    return [(path, body) for method, path, body in rec.sent if method == "POST"]


def failing_capabilities(request: httpx.Request) -> httpx.Response:
    return httpx.Response(503, json={"reason_code": "unavailable", "message": "down"})


def unauthorized_capabilities(request: httpx.Request) -> httpx.Response:
    return httpx.Response(401, json={"message": "bad key"})


def unauthorized_actions(request: httpx.Request) -> httpx.Response:
    if request.url.path == "/capabilities":
        return _desktop(request)
    return httpx.Response(401, json={"message": "bad key"})


def desktop_down(reason: str) -> Handler:
    def handle(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/capabilities":
            return _desktop(request)
        return httpx.Response(
            503, json={"reason_code": "unavailable", "reason": reason, "message": "restarting"}
        )

    return handle


def disabled(name: str) -> dict[str, str]:
    return {"error": f"{name} is not enabled for this agent"}


@pytest.mark.parametrize(
    "handle",
    [
        _without_capability(200),
        _without_capability(404),
        failing_capabilities,
        unauthorized_capabilities,
    ],
)
def test_create_leaves_the_tools_out_without_a_desktop(handle: Handler):
    tools, rec = sync_tools(handle)
    assert tools.names() == SAFE_TOOLS
    assert tools.call("computer_click", {"x": 1, "y": 2}) == disabled("computer_click")
    assert tools.computer_screenshot() == disabled("computer_screenshot")
    assert tools.computer_click(1, 1) == disabled("computer_click")
    assert tools.computer_type("x") == disabled("computer_type")
    assert tools.computer_key("enter") == disabled("computer_key")
    assert tools.computer_cursor_position() == disabled("computer_cursor_position")
    assert tools.computer_windows() == disabled("computer_windows")
    assert rec.paths() == ["/capabilities"]


def test_create_on_a_handle_without_computer_use_leaves_them_out():
    tools = SandboxTools.create(SimpleNamespace(sandboxes=None))  # type: ignore[arg-type]
    assert tools.names() == SAFE_TOOLS


def test_the_constructor_never_checks_or_offers_them():
    conn, rec = _sync()
    tools = SandboxTools(SimpleNamespace(computer=conn.computer, sandboxes=None))  # type: ignore[arg-type]
    assert tools.names() == SAFE_TOOLS
    assert rec.sent == []


def test_create_offers_the_tools_with_a_desktop_and_keeps_the_options():
    tools, rec = sync_tools()
    assert tools.names() == [*SAFE_TOOLS, *COMPUTER_TOOLS]
    assert [s.name for s in tools.specs()] == [*SAFE_TOOLS, *COMPUTER_TOOLS]
    tools.call("computer_key", {"key": "enter"})
    assert rec.paths().count("/capabilities") == 1
    conn, _ = _sync()
    sandbox = SimpleNamespace(computer=conn.computer, sandboxes=None)
    with_processes = SandboxTools.create(sandbox, allow_processes=True)  # type: ignore[arg-type]
    assert "start_process" in with_processes.names()
    assert with_processes.names()[-6:] == COMPUTER_TOOLS


def shot_step(**fields: Any) -> tuple[str, Any]:
    return ("/v1/computeruse/batch", {"steps": [{"action": "screenshot", **fields}]})


def test_screenshot_defaults_to_jpeg_at_80_and_returns_the_text_and_token():
    tools, rec = sync_tools()
    assert tools.call("computer_screenshot", {}) == SCREENSHOT
    assert posts(rec) == [shot_step(format="jpeg", quality=80)]


@pytest.mark.parametrize(
    "args,step,media_type",
    [
        ({"format": "png", "quality": 10}, {"format": "png"}, "image/png"),
        ({"quality": 500}, {"format": "jpeg", "quality": 100}, "image/jpeg"),
        ({"quality": "30"}, {"format": "jpeg", "quality": 30}, "image/jpeg"),
        ({"quality": 0}, {"format": "jpeg", "quality": 1}, "image/jpeg"),
        (
            {"scale_to": "xga", "max_long_edge": "1024", "if_changed_since": TOKEN},
            {
                "format": "jpeg",
                "quality": 80,
                "scale_to": "xga",
                "max_long_edge": 1024,
                "if_changed_since": TOKEN,
            },
            "image/jpeg",
        ),
        (
            {"changed_region_only": False, "region": None},
            {"format": "jpeg", "quality": 80},
            "image/jpeg",
        ),
    ],
)
def test_screenshot_options(args: dict[str, Any], step: dict[str, Any], media_type: str):
    tools, rec = sync_tools()
    result = tools.call("computer_screenshot", args)
    assert result["media_type"] == media_type  # type: ignore[typeddict-item]
    assert posts(rec) == [shot_step(**step)]


def shot_answer(answer: dict[str, Any]) -> Handler:
    def handle(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/v1/computeruse/batch":
            return httpx.Response(200, json=answer)
        return _desktop(request)

    return handle


CHANGED = {"x": 32, "y": 64, "w": 96, "h": 128}
DO_NOT_CLICK = "Do not click on its pixels: take a full computer_screenshot to find where to click."


@pytest.mark.parametrize(
    "args,answer,expected",
    [
        (
            {"if_changed_since": TOKEN},
            {"results": [{"token": TOKEN, "unchanged": True}]},
            {
                "unchanged": True,
                "text": "The screen has not changed since that token." + TOKEN_NOTE,
                "token": TOKEN,
            },
        ),
        (
            {"if_changed_since": TOKEN},
            {"results": [{"unchanged": True}]},
            {"unchanged": True, "text": "The screen has not changed since that token."},
        ),
        (
            {"region": {"x": 0, "y": 0, "w": 100, "h": 100}},
            {"results": [SHOT]},
            {
                **SCREENSHOT,
                "text": "Zoomed view of the requested region. " + DO_NOT_CLICK + TOKEN_NOTE,
            },
        ),
        (
            {"if_changed_since": TOKEN, "changed_region_only": True},
            {"results": [{**SHOT, "changed": CHANGED}]},
            {
                **SCREENSHOT,
                "text": "Only the part that changed since that token: the 96x128 area at 32,64 "
                "in display pixels. " + DO_NOT_CLICK + TOKEN_NOTE,
                "changed": CHANGED,
            },
        ),
        (
            {"if_changed_since": TOKEN},
            {"results": [{**SHOT, "changed": CHANGED}]},
            {
                **SCREENSHOT,
                "text": SCREENSHOT_TEXT.replace(
                    TOKEN_NOTE,
                    " Changed since that token: the 96x128 area at 32,64 in display pixels."
                    + TOKEN_NOTE,
                ),
                "changed": CHANGED,
            },
        ),
        (
            {"if_changed_since": TOKEN, "changed_region_only": True},
            {"results": [{**SHOT, "token": None}]},
            {
                **SCREENSHOT,
                "text": SCREENSHOT_TEXT.replace(TOKEN_NOTE, ""),
                "token": None,
            },
        ),
        (
            {},
            {"results": [], "failed_at": 0, "error": {"reason": "out_of_bounds", "message": "m"}},
            {"error": "the desktop refused the screenshot (out_of_bounds)"},
        ),
        ({}, {"results": []}, {"error": "the desktop did not return one screenshot"}),
        (
            {},
            {"results": [{**SHOT, "format": "gif"}]},
            {"error": "the desktop returned a screenshot in an unexpected format"},
        ),
    ],
)
def test_screenshot_results_match_the_mcp_text(
    args: dict[str, Any], answer: dict[str, Any], expected: dict[str, Any]
):
    tools, _ = sync_tools(shot_answer(answer))
    expected = {k: v for k, v in expected.items() if v is not None}
    assert tools.call("computer_screenshot", args) == expected


def test_screenshot_region_must_be_an_object():
    tools, rec = sync_tools()
    assert tools.call("computer_screenshot", {"region": "0,0,1,1"}) == {
        "error": "invalid arguments for computer_screenshot: region must be object"
    }
    assert posts(rec) == []


def test_click_returns_the_point_and_type_and_key_return_ok():
    tools, rec = sync_tools()
    assert tools.call("computer_click", {"x": 10, "y": 20}) == POINT
    assert (
        tools.call("computer_click", {"x": 5, "y": 6, "button": "right", "double": True}) == POINT
    )
    assert tools.call("computer_type", {"text": "héllo"}) == {"ok": True}
    assert tools.call("computer_key", {"key": "ctrl+l"}) == {"ok": True}
    assert posts(rec) == [
        ("/v1/computeruse/mouse/click", {"x": 10, "y": 20, "button": "left", "double": False}),
        ("/v1/computeruse/mouse/click", {"x": 5, "y": 6, "button": "right", "double": True}),
        ("/v1/computeruse/keyboard/type", {"text": "héllo"}),
        ("/v1/computeruse/keyboard/key", {"key": "ctrl+l"}),
    ]


def test_screenshot_after_scale_cursor_and_windows():
    tools, rec = sync_tools()
    assert tools.call(
        "computer_click",
        {"x": 1, "y": 2, "screenshot_after": True, "format": "png", "scale_to": "xga"},
    ) == {**POINT, "screenshot": IMAGE}
    assert tools.call("computer_type", {"text": "x", "screenshot_after": True}) == {
        "ok": True,
        "screenshot": IMAGE,
    }
    assert tools.call(
        "computer_key", {"key": "a", "screenshot_after": True, "max_long_edge": 640}
    ) == {
        "ok": True,
        "screenshot": IMAGE,
    }
    assert tools.call("computer_cursor_position", {}) == POINT
    assert tools.call("computer_cursor_position", {"max_long_edge": 800}) == POINT
    assert tools.call("computer_windows", {}) == WINDOWS
    assert posts(rec) == [
        (
            "/v1/computeruse/mouse/click",
            {
                "x": 1,
                "y": 2,
                "button": "left",
                "double": False,
                "coordinate_space": "scaled",
                "scale_to": "xga",
                "screenshot_after": True,
                "format": "png",
            },
        ),
        (
            "/v1/computeruse/keyboard/type",
            {"text": "x", "screenshot_after": True, "format": "jpeg", "quality": 80},
        ),
        (
            "/v1/computeruse/keyboard/key",
            {
                "key": "a",
                "screenshot_after": True,
                "format": "jpeg",
                "quality": 80,
                "max_long_edge": 640,
            },
        ),
        ("/v1/computeruse/mouse/position", {}),
        ("/v1/computeruse/mouse/position", {"coordinate_space": "scaled", "max_long_edge": 800}),
        ("/v1/computeruse/display/windows", {}),
    ]


def test_a_point_without_display_coordinates_leaves_them_out():
    def old_desktop(request: httpx.Request) -> httpx.Response:
        if request.url.path.startswith("/v1/computeruse/mouse/"):
            return httpx.Response(200, json={"x": 1, "y": 2})
        return _desktop(request)

    tools, _ = sync_tools(old_desktop)
    assert tools.call("computer_click", {"x": 1, "y": 2}) == {"x": 1, "y": 2}
    assert tools.call("computer_cursor_position", {}) == {"x": 1, "y": 2}


def test_bad_arguments_are_error_results_before_any_call():
    tools, rec = sync_tools()
    assert tools.call("computer_click", {"x": 1}) == {
        "error": 'invalid arguments for computer_click: missing a required argument: "y"'
    }
    assert tools.call("computer_click", {"x": 1.5, "y": 2}) == {
        "error": "invalid arguments for computer_click: x must be integer"
    }
    assert posts(rec) == []


def test_a_desktop_refusal_mid_run_is_the_not_enabled_error():
    tools, _ = sync_tools(_refused("computeruse_not_enabled"))
    assert tools.call("computer_type", {"text": "x"}) == {"error": NOT_ENABLED_MESSAGE}


@pytest.mark.parametrize("reason", ["display_unavailable", "desktop_unavailable"])
def test_a_desktop_that_is_down_is_not_ready(reason: str):
    tools, _ = sync_tools(desktop_down(reason))
    for name, args in (
        ("computer_screenshot", {}),
        ("computer_click", {"x": 1, "y": 1}),
        ("computer_type", {"text": "x"}),
        ("computer_key", {"key": "a"}),
        ("computer_cursor_position", {}),
        ("computer_windows", {}),
    ):
        assert tools.call(name, args) == DESKTOP_NOT_READY, name


def test_other_503s_still_raise():
    tools, _ = sync_tools(desktop_down("something_else"))
    with pytest.raises(ServiceUnavailableError):
        tools.call("computer_key", {"key": "a"})


def test_runtime_rejections_are_error_results():
    def rejected(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/capabilities":
            return _desktop(request)
        return httpx.Response(
            400, json={"reason_code": "out_of_bounds", "message": "x is off screen"}
        )

    tools, _ = sync_tools(rejected)
    assert tools.call("computer_click", {"x": 9999, "y": 1}) == {
        "error": "HTTP 400 out_of_bounds: x is off screen"
    }


def test_auth_failures_raise():
    tools, _ = sync_tools(unauthorized_actions)
    with pytest.raises(AuthenticationError):
        tools.call("computer_key", {"key": "enter"})


async def test_async_create_runs_the_check_once():
    tools, rec = await async_tools()
    assert tools.names() == [*SAFE_TOOLS, *COMPUTER_TOOLS]
    assert rec.paths() == ["/capabilities"]
    conn, rec = _async()
    plain = AsyncSandboxTools(SimpleNamespace(computer=conn.computer, sandboxes=None))  # type: ignore[arg-type]
    assert plain.names() == SAFE_TOOLS
    assert await plain.computer_screenshot() == disabled("computer_screenshot")
    assert await plain.computer_click(1, 1) == disabled("computer_click")
    assert await plain.computer_type("x") == disabled("computer_type")
    assert await plain.computer_key("a") == disabled("computer_key")
    assert await plain.computer_cursor_position() == disabled("computer_cursor_position")
    assert await plain.computer_windows() == disabled("computer_windows")
    assert rec.sent == []


@pytest.mark.parametrize(
    "handle", [_without_capability(404), failing_capabilities, unauthorized_capabilities]
)
async def test_async_tools_are_left_out_without_a_desktop(handle: Handler):
    tools, _ = await async_tools(handle)
    assert tools.names() == SAFE_TOOLS
    assert await tools.call("computer_key", {"key": "a"}) == disabled("computer_key")


async def test_async_tools_send_their_calls():
    tools, rec = await async_tools()
    assert await tools.call("computer_screenshot", {"format": "png"}) == {
        **SCREENSHOT,
        "media_type": "image/png",
    }
    assert await tools.call("computer_click", {"x": 1, "y": 2, "double": True}) == POINT
    assert await tools.call("computer_type", {"text": "hi"}) == {"ok": True}
    assert await tools.call("computer_key", {"key": "tab"}) == {"ok": True}
    assert await tools.call("computer_cursor_position", {"scale_to": "xga"}) == POINT
    assert await tools.call("computer_windows", {}) == WINDOWS
    assert await tools.call(
        "computer_click", {"x": 1, "y": 2, "screenshot_after": True, "max_long_edge": 1024}
    ) == {**POINT, "screenshot": IMAGE}
    assert await tools.call("computer_type", {"text": "x", "screenshot_after": True}) == {
        "ok": True,
        "screenshot": IMAGE,
    }
    assert await tools.call(
        "computer_key", {"key": "a", "screenshot_after": True, "format": "png"}
    ) == {"ok": True, "screenshot": IMAGE}
    assert posts(rec) == [
        shot_step(format="png"),
        ("/v1/computeruse/mouse/click", {"x": 1, "y": 2, "button": "left", "double": True}),
        ("/v1/computeruse/keyboard/type", {"text": "hi"}),
        ("/v1/computeruse/keyboard/key", {"key": "tab"}),
        ("/v1/computeruse/mouse/position", {"coordinate_space": "scaled", "scale_to": "xga"}),
        ("/v1/computeruse/display/windows", {}),
        (
            "/v1/computeruse/mouse/click",
            {
                "x": 1,
                "y": 2,
                "button": "left",
                "double": False,
                "coordinate_space": "scaled",
                "max_long_edge": 1024,
                "screenshot_after": True,
                "format": "jpeg",
                "quality": 80,
            },
        ),
        (
            "/v1/computeruse/keyboard/type",
            {"text": "x", "screenshot_after": True, "format": "jpeg", "quality": 80},
        ),
        ("/v1/computeruse/keyboard/key", {"key": "a", "screenshot_after": True, "format": "png"}),
    ]


async def test_async_refusal_desktop_down_and_auth_failure():
    tools, _ = await async_tools(_refused("computeruse_not_enabled"))
    assert await tools.call("computer_click", {"x": 1, "y": 1}) == {"error": NOT_ENABLED_MESSAGE}
    tools, _ = await async_tools(desktop_down("display_unavailable"))
    assert await tools.call("computer_screenshot", {}) == DESKTOP_NOT_READY
    tools, _ = await async_tools(desktop_down("something_else"))
    with pytest.raises(ServiceUnavailableError):
        await tools.call("computer_key", {"key": "a"})
    tools, _ = await async_tools(unauthorized_actions)
    with pytest.raises(AuthenticationError):
        await tools.call("computer_screenshot", {})


class TestClaudeAgentSdk:
    sdk = pytest.importorskip("claude_agent_sdk")

    def handlers(self, monkeypatch: pytest.MonkeyPatch, handle: Handler = _desktop) -> Any:
        from neevai.agent_tools import claude as adapter

        captured: dict[str, Any] = {}
        monkeypatch.setattr(adapter, "create_sdk_mcp_server", lambda **kw: captured.update(kw))
        claude = adapter.to_claude(sync_tools(handle)[0])
        claude.options()
        return claude, {t.name: t.handler for t in captured["tools"]}

    async def test_screenshot_is_an_image_block_with_the_size_as_text(
        self, monkeypatch: pytest.MonkeyPatch
    ):
        _, handlers = self.handlers(monkeypatch)
        result = await handlers["computer_screenshot"]({})
        assert result == {
            "content": [
                {"type": "image", "data": PNG_B64, "mimeType": "image/jpeg"},
                {"type": "text", "text": SCREENSHOT_TEXT},
            ]
        }
        # The SDK's own conversion keeps the image, so it reaches Claude as one.
        converted = self.sdk._convert_tool_content(result["content"])
        assert converted[0] == {"type": "image", "data": PNG_B64, "mimeType": "image/jpeg"}

    async def test_screenshot_after_and_unchanged(self, monkeypatch: pytest.MonkeyPatch):
        _, handlers = self.handlers(monkeypatch)
        assert await handlers["computer_key"]({"key": "a", "screenshot_after": True}) == {
            "content": [
                {"type": "image", "data": PNG_B64, "mimeType": "image/jpeg"},
                {"type": "text", "text": SIZE_TEXT},
                {"type": "text", "text": json.dumps({"ok": True})},
            ]
        }
        unchanged = shot_answer({"results": [{"token": TOKEN, "unchanged": True}]})
        _, handlers = self.handlers(monkeypatch, unchanged)
        assert await handlers["computer_screenshot"]({"if_changed_since": TOKEN}) == {
            "content": [{"type": "text", "text": UNCHANGED_TEXT}]
        }

    async def test_other_results_stay_json_text(self, monkeypatch: pytest.MonkeyPatch):
        _, handlers = self.handlers(monkeypatch)
        assert await handlers["computer_key"]({"key": "enter"}) == {
            "content": [{"type": "text", "text": json.dumps({"ok": True})}],
            "is_error": False,
        }
        _, handlers = self.handlers(monkeypatch, desktop_down("display_unavailable"))
        assert await handlers["computer_screenshot"]({}) == {
            "content": [{"type": "text", "text": json.dumps(DESKTOP_NOT_READY)}],
            "is_error": False,
        }

    async def test_a_fatal_screenshot_is_the_fatal_text(self, monkeypatch: pytest.MonkeyPatch):
        claude, handlers = self.handlers(monkeypatch, unauthorized_actions)
        assert await handlers["computer_screenshot"]({}) == {
            "content": [{"type": "text", "text": json.dumps(FATAL_RESULT)}],
            "is_error": True,
        }
        assert isinstance(claude.guard.error, AuthenticationError)


class TestOpenAIAgents:
    agents = pytest.importorskip("agents")

    async def test_screenshot_is_an_image_output(self):
        from agents.items import ItemHelpers

        from neevai.agent_tools.openai_agents import to_openai_agents

        built = {t.name: t for t in to_openai_agents(sync_tools()[0])}
        out = await built["computer_screenshot"].on_invoke_tool(None, "{}")  # type: ignore[arg-type]
        assert out == [
            self.agents.ToolOutputImage(image_url=f"data:image/jpeg;base64,{PNG_B64}"),
            self.agents.ToolOutputText(text=SCREENSHOT_TEXT),
        ]
        assert ItemHelpers._convert_tool_output(out) == [
            {"type": "input_image", "image_url": f"data:image/jpeg;base64,{PNG_B64}"},
            {"type": "input_text", "text": SCREENSHOT_TEXT},
        ]
        click = await built["computer_click"].on_invoke_tool(None, '{"x": 1, "y": 2}')  # type: ignore[arg-type]
        assert json.loads(click) == POINT
        after = await built["computer_click"].on_invoke_tool(
            None,  # type: ignore[arg-type]
            '{"x": 1, "y": 2, "screenshot_after": true}',
        )
        assert after == [
            self.agents.ToolOutputImage(image_url=f"data:image/jpeg;base64,{PNG_B64}"),
            self.agents.ToolOutputText(text=SIZE_TEXT),
            self.agents.ToolOutputText(text=json.dumps(POINT)),
        ]

    async def test_an_unchanged_screen_is_text_only(self):
        from neevai.agent_tools.openai_agents import to_openai_agents

        tools, _ = sync_tools(shot_answer({"results": [{"token": TOKEN, "unchanged": True}]}))
        built = {t.name: t for t in to_openai_agents(tools)}
        out = await built["computer_screenshot"].on_invoke_tool(None, "{}")  # type: ignore[arg-type]
        assert out == [self.agents.ToolOutputText(text=UNCHANGED_TEXT)]

    async def test_a_screenshot_error_stays_json_text(self):
        from neevai.agent_tools.openai_agents import to_openai_agents

        tools, _ = sync_tools(desktop_down("desktop_unavailable"))
        built = {t.name: t for t in to_openai_agents(tools)}
        out = await built["computer_screenshot"].on_invoke_tool(None, "{}")  # type: ignore[arg-type]
        assert json.loads(out) == DESKTOP_NOT_READY


class TestLangChain:
    tools_module = pytest.importorskip("langchain_core.tools")

    def test_screenshot_is_a_tool_message_with_an_image_block(self):
        from neevai.agent_tools.langchain import to_langchain

        built = {t.name: t for t in to_langchain(sync_tools()[0])}
        message = built["computer_screenshot"].invoke(
            {"name": "computer_screenshot", "args": {}, "id": "c1", "type": "tool_call"}
        )
        assert message.tool_call_id == "c1"
        assert message.content == [
            {"type": "image", "base64": PNG_B64, "mime_type": "image/jpeg"},
            {"type": "text", "text": SCREENSHOT_TEXT},
        ]
        assert json.loads(built["computer_type"].invoke({"text": "hi"})) == {"ok": True}
        assert built["computer_type"].invoke({"text": "hi", "screenshot_after": True}) == [
            {"type": "image", "base64": PNG_B64, "mime_type": "image/jpeg"},
            {"type": "text", "text": SIZE_TEXT},
            {"type": "text", "text": json.dumps({"ok": True})},
        ]
        windows = json.loads(built["computer_windows"].invoke({}))
        assert windows == WINDOWS

    def test_an_unchanged_screen_is_text_only(self):
        from neevai.agent_tools.langchain import to_langchain

        tools, _ = sync_tools(shot_answer({"results": [{"token": TOKEN, "unchanged": True}]}))
        built = {t.name: t for t in to_langchain(tools)}
        assert built["computer_screenshot"].invoke({}) == [{"type": "text", "text": UNCHANGED_TEXT}]

    def test_a_screenshot_error_stays_json_text(self):
        from neevai.agent_tools.langchain import to_langchain

        tools, _ = sync_tools(desktop_down("display_unavailable"))
        built = {t.name: t for t in to_langchain(tools)}
        assert json.loads(built["computer_screenshot"].invoke({})) == DESKTOP_NOT_READY
