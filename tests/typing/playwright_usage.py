"""Type-checked against real Playwright in CI; never run."""

from __future__ import annotations

from playwright.async_api import Browser as AsyncBrowser
from playwright.async_api import async_playwright
from playwright.sync_api import Browser, sync_playwright

from neevai import AsyncSandbox, Sandbox


def connect(sandbox: Sandbox) -> None:
    with sync_playwright() as p:
        browser: Browser = sandbox.browser.connect_playwright(p.chromium)
        browser.close()


async def connect_async(sandbox: AsyncSandbox) -> None:
    async with async_playwright() as p:
        browser: AsyncBrowser = await sandbox.browser.connect_playwright(p.chromium)
        await browser.close()
