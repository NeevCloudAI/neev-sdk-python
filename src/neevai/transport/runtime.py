from collections.abc import AsyncGenerator, Generator
from typing import Any

import httpx

from neevai.errors import error_from_status, parse_error_body
from neevai.transport.limits import DEFAULT_LIMITS

SANDBOX_ID_HEADER = "X-Sandbox-Id"

# A call bounded by a server-side deadline (exec timeout_ms, a blocking process
# get) can stay silent until that deadline, so its read timeout must outlast it
# by this margin or the client gives up before the server answers.
READ_TIMEOUT_GRACE_MS = 30_000


def read_timeout_for(server_deadline_ms: int | None) -> int | None:
    """Returns the read timeout that outlasts a server-side deadline, or None when there is none."""
    if server_deadline_ms is None or server_deadline_ms <= 0:
        return None
    return server_deadline_ms + READ_TIMEOUT_GRACE_MS


def _extend_read(timeout: httpx.Timeout, read_timeout_ms: int | None) -> httpx.Timeout:
    """Returns timeout with its read timeout raised to read_timeout_ms; never lowers it."""
    if read_timeout_ms is None or timeout.read is None:
        return timeout
    read = read_timeout_ms / 1000.0
    if timeout.read >= read:
        return timeout
    return httpx.Timeout(connect=timeout.connect, read=read, write=timeout.write, pool=timeout.pool)


class RuntimeTransport:
    """Synchronous HTTP transport for sandbox runtime."""

    def __init__(
        self,
        connect_url: str,
        api_key: str,
        timeout_ms: int = 60000,
        client: httpx.Client | None = None,
        sandbox_id: str | None = None,
    ):
        self.connect_url = connect_url.rstrip("/")
        self.api_key = api_key
        self.sandbox_id = sandbox_id
        self.timeout = httpx.Timeout(timeout_ms / 1000.0)
        self.client = client or httpx.Client(limits=DEFAULT_LIMITS)

    def _auth_headers(self) -> dict[str, str]:
        headers = {"Authorization": f"Bearer {self.api_key}"}
        if self.sandbox_id:
            headers[SANDBOX_ID_HEADER] = self.sandbox_id
        return headers

    def close(self) -> None:
        self.client.close()

    def request(
        self,
        method: str,
        path: str,
        query: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
        content: str | bytes | None = None,
        body: Any | None = None,
        read_timeout_ms: int | None = None,
        timeout_s: float | None = None,
        ok_statuses: tuple[int, ...] = (),
    ) -> httpx.Response:
        """Sends a request to the sandbox runtime without retries; ``ok_statuses`` are returned, not raised."""
        url = f"{self.connect_url}/{path.lstrip('/')}"

        req_headers = self._auth_headers()
        if headers:
            req_headers.update(headers)

        filtered_query = None
        if query:
            filtered_query = {k: str(v) for k, v in query.items() if v is not None}

        try:
            response = self.client.request(
                method=method,
                url=url,
                params=filtered_query,
                headers=req_headers,
                content=content,
                json=body,
                timeout=(
                    httpx.Timeout(timeout_s)
                    if timeout_s is not None
                    else _extend_read(self.timeout, read_timeout_ms)
                ),
            )
        except httpx.TimeoutException as e:
            from neevai.errors import APITimeoutError

            raise APITimeoutError("Sandbox runtime request timed out") from e
        except httpx.RequestError as e:
            from neevai.errors import APIConnectionError

            raise APIConnectionError("Failed to reach the sandbox runtime") from e

        if not response.is_success and response.status_code not in ok_statuses:
            raise self._runtime_error(response)

        return response

    def stream_request(
        self,
        method: str,
        path: str,
        headers: dict[str, str] | None = None,
        body: Any | None = None,
        read_timeout_ms: int | None = None,
        timeout_s: float | None = None,
    ) -> Generator[str, None, None]:
        """Streams the response body line by line for NDJSON exec streams."""
        url = f"{self.connect_url}/{path.lstrip('/')}"
        req_headers = self._auth_headers()
        if headers:
            req_headers.update(headers)

        try:
            with self.client.stream(
                method=method,
                url=url,
                headers=req_headers,
                json=body,
                timeout=(
                    httpx.Timeout(timeout_s)
                    if timeout_s is not None
                    else _extend_read(self.timeout, read_timeout_ms)
                ),
            ) as response:
                if not response.is_success:
                    response.read()  # Buffer response text for mapping error
                    raise self._runtime_error(response)
                yield from response.iter_lines()
        except httpx.TimeoutException as e:
            from neevai.errors import APITimeoutError

            raise APITimeoutError("Sandbox runtime request timed out during stream") from e
        except httpx.RequestError as e:
            from neevai.errors import APIConnectionError

            raise APIConnectionError("Failed to reach the sandbox runtime during stream") from e

    def stream_bytes(
        self,
        method: str,
        path: str,
        headers: dict[str, str] | None = None,
        body: Any | None = None,
    ) -> Generator[bytes, None, None]:
        """Streams the raw response body in chunks, without buffering it whole."""
        url = f"{self.connect_url}/{path.lstrip('/')}"
        req_headers = self._auth_headers()
        if headers:
            req_headers.update(headers)

        try:
            with self.client.stream(
                method=method,
                url=url,
                headers=req_headers,
                json=body,
                timeout=self.timeout,
            ) as response:
                if not response.is_success:
                    response.read()
                    raise self._runtime_error(response)
                yield from response.iter_bytes()
        except httpx.TimeoutException as e:
            from neevai.errors import APITimeoutError

            raise APITimeoutError("Sandbox runtime request timed out during stream") from e
        except httpx.RequestError as e:
            from neevai.errors import APIConnectionError

            raise APIConnectionError("Failed to reach the sandbox runtime during stream") from e

    def _runtime_error(self, response: httpx.Response) -> Exception:
        body = parse_error_body(response.text)
        request_id = response.headers.get("x-request-id")
        return error_from_status(response.status_code, body, request_id)


class AsyncRuntimeTransport:
    """Asynchronous HTTP transport for sandbox runtime."""

    def __init__(
        self,
        connect_url: str,
        api_key: str,
        timeout_ms: int = 60000,
        client: httpx.AsyncClient | None = None,
        sandbox_id: str | None = None,
    ):
        self.connect_url = connect_url.rstrip("/")
        self.api_key = api_key
        self.sandbox_id = sandbox_id
        self.timeout = httpx.Timeout(timeout_ms / 1000.0)
        self.client = client or httpx.AsyncClient(limits=DEFAULT_LIMITS)

    def _auth_headers(self) -> dict[str, str]:
        headers = {"Authorization": f"Bearer {self.api_key}"}
        if self.sandbox_id:
            headers[SANDBOX_ID_HEADER] = self.sandbox_id
        return headers

    async def aclose(self) -> None:
        await self.client.aclose()

    async def request(
        self,
        method: str,
        path: str,
        query: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
        content: str | bytes | None = None,
        body: Any | None = None,
        read_timeout_ms: int | None = None,
        timeout_s: float | None = None,
        ok_statuses: tuple[int, ...] = (),
    ) -> httpx.Response:
        """Sends an async request to the sandbox runtime without retries. See ``RuntimeTransport.request``."""
        url = f"{self.connect_url}/{path.lstrip('/')}"

        req_headers = self._auth_headers()
        if headers:
            req_headers.update(headers)

        filtered_query = None
        if query:
            filtered_query = {k: str(v) for k, v in query.items() if v is not None}

        try:
            response = await self.client.request(
                method=method,
                url=url,
                params=filtered_query,
                headers=req_headers,
                content=content,
                json=body,
                timeout=(
                    httpx.Timeout(timeout_s)
                    if timeout_s is not None
                    else _extend_read(self.timeout, read_timeout_ms)
                ),
            )
        except httpx.TimeoutException as e:
            from neevai.errors import APITimeoutError

            raise APITimeoutError("Sandbox runtime request timed out") from e
        except httpx.RequestError as e:
            from neevai.errors import APIConnectionError

            raise APIConnectionError("Failed to reach the sandbox runtime") from e

        if not response.is_success and response.status_code not in ok_statuses:
            raise self._runtime_error(response)

        return response

    async def stream_request(
        self,
        method: str,
        path: str,
        headers: dict[str, str] | None = None,
        body: Any | None = None,
        read_timeout_ms: int | None = None,
        timeout_s: float | None = None,
    ) -> AsyncGenerator[str, None]:
        """Streams the response body line by line for NDJSON exec streams."""
        url = f"{self.connect_url}/{path.lstrip('/')}"
        req_headers = self._auth_headers()
        if headers:
            req_headers.update(headers)

        try:
            async with self.client.stream(
                method=method,
                url=url,
                headers=req_headers,
                json=body,
                timeout=(
                    httpx.Timeout(timeout_s)
                    if timeout_s is not None
                    else _extend_read(self.timeout, read_timeout_ms)
                ),
            ) as response:
                if not response.is_success:
                    await response.aread()
                    raise self._runtime_error(response)
                async for line in response.aiter_lines():
                    yield line
        except httpx.TimeoutException as e:
            from neevai.errors import APITimeoutError

            raise APITimeoutError("Sandbox runtime request timed out during stream") from e
        except httpx.RequestError as e:
            from neevai.errors import APIConnectionError

            raise APIConnectionError("Failed to reach the sandbox runtime during stream") from e

    async def stream_bytes(
        self,
        method: str,
        path: str,
        headers: dict[str, str] | None = None,
        body: Any | None = None,
    ) -> AsyncGenerator[bytes, None]:
        """Streams the raw response body in chunks, without buffering it whole."""
        url = f"{self.connect_url}/{path.lstrip('/')}"
        req_headers = self._auth_headers()
        if headers:
            req_headers.update(headers)

        try:
            async with self.client.stream(
                method=method,
                url=url,
                headers=req_headers,
                json=body,
                timeout=self.timeout,
            ) as response:
                if not response.is_success:
                    await response.aread()
                    raise self._runtime_error(response)
                async for chunk in response.aiter_bytes():
                    yield chunk
        except httpx.TimeoutException as e:
            from neevai.errors import APITimeoutError

            raise APITimeoutError("Sandbox runtime request timed out during stream") from e
        except httpx.RequestError as e:
            from neevai.errors import APIConnectionError

            raise APIConnectionError("Failed to reach the sandbox runtime during stream") from e

    def _runtime_error(self, response: httpx.Response) -> Exception:
        body = parse_error_body(response.text)
        request_id = response.headers.get("x-request-id")
        return error_from_status(response.status_code, body, request_id)
