"""The SDK's default clients keep idle connections long enough to reuse them."""

import httpx
import pytest

from neevai.transport.lifecycle import AsyncControlTransport, ControlTransport
from neevai.transport.runtime import AsyncRuntimeTransport, RuntimeTransport


def _expiry(client: httpx.Client | httpx.AsyncClient) -> float | None:
    return client._transport._pool._keepalive_expiry  # type: ignore[attr-defined]


def test_default_clients_keep_idle_connections():
    transports = [
        ControlTransport("https://api.example", "k", 1000, 0),
        RuntimeTransport("https://sb.example", "k"),
    ]
    for t in transports:
        assert _expiry(t.client) == 30.0, "past httpx's 5 s default"
        t.client.close()


@pytest.mark.asyncio
async def test_default_async_clients_keep_idle_connections():
    transports = [
        AsyncControlTransport("https://api.example", "k", 1000, 0),
        AsyncRuntimeTransport("https://sb.example", "k"),
    ]
    for t in transports:
        assert _expiry(t.client) == 30.0, "past httpx's 5 s default"
        await t.client.aclose()


def test_a_callers_client_is_kept_as_is():
    mine = httpx.Client()
    t = ControlTransport("https://api.example", "k", 1000, 0, client=mine)
    assert t.client is mine
    mine.close()
