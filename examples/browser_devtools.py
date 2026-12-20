"""
Drive the sandbox's browser with Playwright over DevTools.

Creates a sandbox from the Playwright template, starts its browser with ``chromium``,
waits until DevTools answers, then connects Playwright, fills a page and reads it back.
Needs Playwright on this machine (``pip install playwright``); no local browser is used.

Run::

    NEEV_API_KEY=... NEEV_ORG_ID=... NEEV_PROJECT_ID=... \\
        uv run --with playwright python examples/browser_devtools.py
"""

from __future__ import annotations

import time

from playwright.sync_api import sync_playwright

from neevai import BrowserNotRunningError, NeevAI


def main() -> None:
    with NeevAI() as client:
        sandbox = client.sandboxes.create({"sandbox_template_id": "sb-ubuntu-26-04-playwright"})
        try:
            sandbox.wait_until_ready()
            # Headless, since this sandbox has no desktop to draw on.
            sandbox.processes.start("chromium", ["--headless=new", "about:blank"])
            for _ in range(30):
                try:
                    print("browser:", sandbox.browser.version()["Browser"])
                    break
                except BrowserNotRunningError:
                    time.sleep(1)
            else:
                raise RuntimeError("the browser never started")

            with sync_playwright() as p:
                browser = sandbox.browser.connect_playwright(p.chromium)
                page = browser.contexts[0].pages[0]
                page.set_content("<title>hello from NeevCloud</title><h1>hi</h1>")
                print("title:", page.title(), "heading:", page.inner_text("h1"))
                browser.close()
        finally:
            sandbox.delete()


if __name__ == "__main__":
    main()
