"""
Drive the sandbox's browser with Playwright over DevTools.

Creates a sandbox from the Playwright template, starts its browser with ``chromium``,
then connects Playwright, which waits for the browser to listen, fills a page and reads it back.
Needs Playwright on this machine (``pip install playwright``); no local browser is used.

Run::

    NEEV_API_KEY=... NEEV_ORG_ID=... NEEV_PROJECT_ID=... \\
        uv run --with playwright python examples/browser_devtools.py
"""

from __future__ import annotations

from playwright.sync_api import sync_playwright

from neevai import NeevAI


def main() -> None:
    with NeevAI() as client:
        sandbox = client.sandboxes.create({"sandbox_template_id": "sb-ubuntu-26-04-playwright"})
        try:
            sandbox.wait_until_ready()
            # Headless: no window on the desktop is needed.
            sandbox.processes.start("chromium", ["--headless=new", "about:blank"])

            print("devtools:", sandbox.browser.cdp_url().url)
            with sync_playwright() as p:
                # Waits up to start_timeout (15 s) for the browser to start listening.
                browser = sandbox.browser.connect_playwright(p.chromium)
                print("browser:", browser.version)
                page = browser.contexts[0].pages[0]
                page.set_content("<title>hello from NeevCloud</title><h1>hi</h1>")
                print("title:", page.title(), "heading:", page.inner_text("h1"))
                browser.close()
        finally:
            sandbox.delete()


if __name__ == "__main__":
    main()
