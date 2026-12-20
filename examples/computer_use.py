"""
Drive a sandbox's desktop: open Chromium, type into a page, and save a screenshot.

Creates a sandbox with a desktop from the Playwright template and starts its Chromium on
a page that is one full-window text box. Clicks into it and types, checking the page
title until the text has arrived, then saves the screen to ``computer_use.png`` and runs
a few more steps in one batch call.

Run::

    NEEV_API_KEY=... NEEV_ORG_ID=... NEEV_PROJECT_ID=... \\
        uv run python examples/computer_use.py
"""

from __future__ import annotations

import json
import time

from neevai import NeevAI, Sandbox

TEXT = "hello from NeevCloud"
# One full-window text box, so any click inside the window lands in it; the title echoes it.
PAGE = (
    "data:text/html,<style>body{margin:0}</style><title>typed:</title>"
    '<textarea style="box-sizing:border-box;width:100vw;height:100vh" '
    "oninput=\"document.title='typed:'+this.value\"></textarea>"
)


def page_title(sandbox: Sandbox) -> str:
    out = sandbox.exec(["curl", "-s", "http://127.0.0.1:9222/json"], timeout_ms=5000)
    if out.exit_code != 0:
        return ""
    try:
        pages = json.loads(out.stdout)
    except ValueError:
        return ""
    for page in pages:
        if page.get("type") == "page" and page.get("title", "").startswith("typed:"):
            return str(page["title"])
    return ""


def main() -> None:
    with NeevAI() as client:
        sandbox = client.sandboxes.create(
            {
                "sandbox_template_id": "sb-ubuntu-26-04-playwright",
                "desktop": {"enabled": True},
                # A desktop needs at least 2 GB.
                "resources": {"memory_gb": 2},
            }
        )
        try:
            sandbox.wait_until_ready()

            status = sandbox.computer.status()
            print("desktop ready:", status.ready, "display:", status.display)

            chrome = sandbox.exec(
                ["sh", "-c", "ls -d /ms-playwright/chromium-*/chrome-linux64/chrome | head -1"]
            ).stdout.strip()
            # Chromium's own sandbox cannot start inside the sandbox; the sandbox is the boundary.
            sandbox.processes.start(
                chrome,
                [
                    "--no-sandbox",
                    "--no-first-run",
                    "--remote-debugging-port=9222",
                    "--user-data-dir=/tmp/chromium",
                    "--window-position=0,0",
                    "--window-size=1280,720",
                    PAGE,
                ],
            )

            # The window maps seconds after start and focus begins in the address bar, so
            # retry until the title shows the text; select-all makes a retry replace, not append.
            for _ in range(15):
                sandbox.computer.click(640, 400)
                sandbox.computer.key("ctrl+a")
                sandbox.computer.type(TEXT)
                time.sleep(1)
                if page_title(sandbox) == f"typed:{TEXT}":
                    break
            else:
                raise RuntimeError("the typed text never reached the page")
            print("typed into the page:", TEXT)

            with open("computer_use.png", "wb") as f:
                f.write(sandbox.computer.screenshot().data)
            print("saved computer_use.png")

            result = sandbox.computer.batch(
                [
                    {"action": "key", "key": "end"},
                    {"action": "type", "text": "!"},
                    {"action": "wait", "wait_ms": 200},
                    {"action": "screenshot", "format": "jpeg", "quality": 70},
                ]
            )
            print("batch steps run:", len(result.results), "failed at:", result.failed_at)
            print("page title:", page_title(sandbox))
        finally:
            sandbox.delete()


if __name__ == "__main__":
    main()
