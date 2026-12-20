import os
from collections.abc import AsyncIterator, Iterator

import httpx

from neevai.runtime import _upload
from neevai.runtime._stream import (
    _aiter_exec_stream_events,
    _aiter_watch_events,
    _iter_exec_stream_events,
    _iter_watch_events,
    _prepare_argv,
)
from neevai.runtime._upload import ProgressCallback, UploadData
from neevai.runtime.schemas import (
    FileEntryResponse,
    FileExistsResponse,
    FileListResponse,
    FileWriteResponse,
)
from neevai.transport.runtime import AsyncRuntimeTransport, RuntimeTransport, read_timeout_for
from neevai.types import ExecResult, ExecStreamEvent, FileEntry, WatchEvent


def _entries_from_response(data: object) -> list[FileEntry]:
    parsed = FileListResponse.model_validate(data)
    return [FileEntry.model_validate(entry.model_dump()) for entry in parsed.entries]


def _entry_from_response(data: object) -> FileEntry:
    parsed = FileEntryResponse.model_validate(data)
    return FileEntry.model_validate(parsed.entry.model_dump())


def _prepare_exec_body(
    program: str,
    cmd_args: list[str],
    cwd: str | None,
    env: dict[str, str] | None,
    timeout_ms: int | None,
    stdin: str | None,
) -> dict[str, object]:
    env_list = None
    if env:
        env_list = [f"{k}={v}" for k, v in env.items()]
    return {
        "command": program,
        "args": cmd_args,
        "cwd": cwd,
        "env": env_list,
        "timeout_ms": timeout_ms,
        "stdin": stdin,
    }


class SandboxFiles:
    """Synchronous file operations on the sandbox runtime."""

    def __init__(self, connection: "SandboxConnection"):
        self._conn = connection

    def write(self, path: str, content: str | bytes, cwd: str | None = None) -> dict[str, int]:
        """Writes data to a file in the sandbox, returning the bytes written.

        Paths may be relative to the workspace or absolute within it. Content larger
        than 1 MiB, more than one request carries, is sent with ``upload`` in chunks.
        """
        if isinstance(content, str):
            content = content.encode("utf-8")
        if len(content) > _upload.SINGLE_WRITE_MAX_BYTES:
            return self.upload(path, content, cwd=cwd)
        return self._write_once(path, content, cwd)

    def _write_once(self, path: str, content: bytes, cwd: str | None) -> dict[str, int]:
        """Writes ``content`` in a single request."""
        response = self._conn._transport.request(
            method="POST",
            path="/v1/files/write",
            query={"path": path, "cwd": cwd},
            headers={"Content-Type": "application/octet-stream"},
            content=content,
        )
        parsed = FileWriteResponse.model_validate(response.json())
        return {"bytes_written": parsed.bytes_written}

    def upload(
        self,
        path: str,
        data: UploadData,
        *,
        chunk_size: int | None = None,
        cwd: str | None = None,
        on_progress: ProgressCallback | None = None,
    ) -> dict[str, int]:
        """Uploads a file of any size in chunks, returning the bytes written.

        ``data`` is bytes, str (UTF-8), or a seekable binary file object, which is read
        one chunk at a time and never held whole in memory. ``chunk_size`` is 1 MiB by
        default (the most one request can carry) and may be 64 KiB to 1 MiB. A chunk lost to a dropped connection or a
        brief outage resumes from the last byte the sandbox received.
        ``on_progress(bytes_sent, total_bytes)`` is called after each accepted chunk.
        A failed upload is discarded on the sandbox before the error is raised.
        """
        return _upload.upload(
            self._conn._transport, self._write_once, path, data, chunk_size, cwd, on_progress
        )

    def upload_file(
        self,
        local_path: str | os.PathLike[str],
        remote_path: str,
        *,
        chunk_size: int | None = None,
        cwd: str | None = None,
        on_progress: ProgressCallback | None = None,
    ) -> dict[str, int]:
        """Uploads a local file to ``remote_path`` in chunks (see ``upload``)."""
        with open(os.fspath(local_path), "rb") as handle:
            return self.upload(
                remote_path, handle, chunk_size=chunk_size, cwd=cwd, on_progress=on_progress
            )

    def download_file(
        self,
        remote_path: str,
        local_path: str | os.PathLike[str],
        *,
        cwd: str | None = None,
    ) -> dict[str, int]:
        """Streams a sandbox file to a local path and returns ``{"bytes_written": n}``.

        The file is written beside ``local_path`` and moved into place once complete,
        so a failed download leaves no partial file.
        """
        return {
            "bytes_written": _upload.download(self._conn._transport, remote_path, local_path, cwd)
        }

    def read(
        self,
        path: str,
        cwd: str | None = None,
        offset: int | None = None,
        length: int | None = None,
    ) -> bytes:
        """Reads a file from the sandbox and returns its raw binary bytes.

        With ``offset`` or ``length``, returns at most ``length`` bytes starting at
        ``offset`` (default 0), streaming only as far as the range needs.

        Raises:
            ValueError: ``offset`` is negative or ``length`` is below 1.
        """
        if offset is not None or length is not None:
            _upload.check_range(offset, length)
            return _upload.read_range(self._conn._transport, path, cwd, offset or 0, length)
        response = self._conn._transport.request(
            method="POST",
            path="/v1/files/read",
            headers={
                "Content-Type": "application/json",
                "Accept": "application/octet-stream",
            },
            body={"path": path, "cwd": cwd},
        )
        return response.content

    def read_text(
        self,
        path: str,
        cwd: str | None = None,
        offset: int | None = None,
        length: int | None = None,
    ) -> str:
        """Reads a file from the sandbox and decodes it as UTF-8 string.

        ``offset`` and ``length`` select a byte range as for ``read``, so a range that
        splits a character fails to decode.
        """
        return self.read(path, cwd=cwd, offset=offset, length=length).decode("utf-8")

    def list(
        self,
        path: str,
        cwd: str | None = None,
        recursive: bool = False,
        max_count: int | None = None,
    ) -> list[FileEntry]:
        """Lists directory entries at a path in the sandbox."""
        body = {
            "path": path,
            "cwd": cwd,
            "recursive": recursive,
            "max_count": max_count,
        }
        response = self._conn._transport.request(
            method="POST",
            path="/v1/files/list",
            headers={"Content-Type": "application/json"},
            body=body,
        )
        return _entries_from_response(response.json())

    def stat(self, path: str, cwd: str | None = None) -> FileEntry:
        """Returns metadata for a single path in the sandbox."""
        response = self._conn._transport.request(
            method="POST",
            path="/v1/files/stat",
            headers={"Content-Type": "application/json"},
            body={"path": path, "cwd": cwd},
        )
        return _entry_from_response(response.json())

    def exists(self, path: str, cwd: str | None = None) -> bool:
        """Reports whether a path exists in the sandbox."""
        response = self._conn._transport.request(
            method="POST",
            path="/v1/files/exists",
            headers={"Content-Type": "application/json"},
            body={"path": path, "cwd": cwd},
        )
        return FileExistsResponse.model_validate(response.json()).exists

    def mkdir(self, path: str, cwd: str | None = None) -> FileEntry:
        """Creates a directory (and parents) in the sandbox, returning its entry."""
        response = self._conn._transport.request(
            method="POST",
            path="/v1/files/mkdir",
            headers={"Content-Type": "application/json"},
            body={"path": path, "cwd": cwd},
        )
        return _entry_from_response(response.json())

    def move(self, source: str, destination: str, cwd: str | None = None) -> FileEntry:
        """Moves or renames a path in the sandbox, returning the destination entry."""
        response = self._conn._transport.request(
            method="POST",
            path="/v1/files/move",
            headers={"Content-Type": "application/json"},
            body={"source": source, "destination": destination, "cwd": cwd},
        )
        return _entry_from_response(response.json())

    def remove(self, path: str, cwd: str | None = None, recursive: bool = False) -> None:
        """Removes a file or directory from the sandbox."""
        self._conn._transport.request(
            method="POST",
            path="/v1/files/remove",
            headers={"Content-Type": "application/json"},
            body={"path": path, "cwd": cwd, "recursive": recursive},
        )

    def watch(
        self,
        path: str,
        cwd: str | None = None,
        recursive: bool = False,
        timeout_ms: int | None = None,
    ) -> Iterator[WatchEvent]:
        """Streams filesystem change events under a path until the watch ends."""
        headers = {"Content-Type": "application/json", "Accept": "application/x-ndjson"}
        body = {"path": path, "cwd": cwd, "recursive": recursive, "timeout_ms": timeout_ms}
        lines = self._conn._transport.stream_request(
            "POST",
            "/v1/files/watch",
            headers=headers,
            body=body,
            read_timeout_ms=read_timeout_for(timeout_ms),
        )
        yield from _iter_watch_events(iter(lines))


class SandboxConnection:
    """Synchronous connection to sandbox runtime."""

    def __init__(
        self,
        connect_url: str,
        api_key: str,
        timeout_ms: int = 60000,
        client: httpx.Client | None = None,
        sandbox_id: str | None = None,
    ):
        self._transport = RuntimeTransport(
            connect_url, api_key, timeout_ms, client=client, sandbox_id=sandbox_id
        )
        self.files = SandboxFiles(self)
        from neevai.runtime.browser import SandboxBrowser
        from neevai.runtime.code import SandboxCode
        from neevai.runtime.computer import SandboxComputer
        from neevai.runtime.processes import SandboxProcesses
        from neevai.runtime.pty import SandboxPty
        from neevai.runtime.ssh import SandboxSsh

        self.processes = SandboxProcesses(self)
        self.code = SandboxCode(self)
        self.computer = SandboxComputer(self)
        self.browser = SandboxBrowser(self)
        self.pty = SandboxPty(self)
        self.ssh = SandboxSsh(self)

    def close(self) -> None:
        """Closes the underlying transport connection."""
        self._transport.close()

    def exec_stream(
        self,
        command: str | list[str],
        args: list[str] | None = None,
        cwd: str | None = None,
        env: dict[str, str] | None = None,
        timeout_ms: int | None = None,
        stdin: str | None = None,
    ) -> Iterator[ExecStreamEvent]:
        """Runs a command and yields stdout/stderr chunks as they arrive."""
        return self._exec_events(command, args, cwd, env, timeout_ms, stdin)

    def _exec_events(
        self,
        command: str | list[str],
        args: list[str] | None,
        cwd: str | None,
        env: dict[str, str] | None,
        timeout_ms: int | None,
        stdin: str | None,
        errors: str = "strict",
    ) -> Iterator[ExecStreamEvent]:
        program, cmd_args = _prepare_argv(command, args, prefix="exec")
        body = _prepare_exec_body(program, cmd_args, cwd, env, timeout_ms, stdin)
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/x-ndjson",
        }
        lines = self._transport.stream_request(
            "POST",
            "/v1/exec",
            headers=headers,
            body=body,
            read_timeout_ms=read_timeout_for(timeout_ms),
        )
        yield from _iter_exec_stream_events(iter(lines), errors)

    def exec(
        self,
        command: str | list[str],
        args: list[str] | None = None,
        cwd: str | None = None,
        env: dict[str, str] | None = None,
        timeout_ms: int | None = None,
        stdin: str | None = None,
    ) -> ExecResult:
        """Runs a shell command inside the sandbox synchronously, parsing NDJSON output."""
        return self._exec(command, args, cwd, env, timeout_ms, stdin)

    def _exec(
        self,
        command: str | list[str],
        args: list[str] | None = None,
        cwd: str | None = None,
        env: dict[str, str] | None = None,
        timeout_ms: int | None = None,
        stdin: str | None = None,
        errors: str = "strict",
    ) -> ExecResult:
        """Like exec, decoding output with the given codec error handler."""
        stdout_chunks: list[str] = []
        stderr_chunks: list[str] = []
        exit_code = 0
        for event in self._exec_events(command, args, cwd, env, timeout_ms, stdin, errors):
            if event["type"] == "stdout":
                stdout_chunks.append(event["data"])
            elif event["type"] == "stderr":
                stderr_chunks.append(event["data"])
            else:
                exit_code = event["exit_code"]
        return ExecResult(
            stdout="".join(stdout_chunks),
            stderr="".join(stderr_chunks),
            exit_code=exit_code,
        )


class AsyncSandboxFiles:
    """Asynchronous file operations on the sandbox runtime."""

    def __init__(self, connection: "AsyncSandboxConnection"):
        self._conn = connection

    async def write(
        self, path: str, content: str | bytes, cwd: str | None = None
    ) -> dict[str, int]:
        """Writes data to a file asynchronously, returning the bytes written.

        Paths may be relative to the workspace or absolute within it. Content larger
        than 1 MiB, more than one request carries, is sent with ``upload`` in chunks.
        """
        if isinstance(content, str):
            content = content.encode("utf-8")
        if len(content) > _upload.SINGLE_WRITE_MAX_BYTES:
            return await self.upload(path, content, cwd=cwd)
        return await self._write_once(path, content, cwd)

    async def _write_once(self, path: str, content: bytes, cwd: str | None) -> dict[str, int]:
        """Writes ``content`` in a single request."""
        response = await self._conn._transport.request(
            method="POST",
            path="/v1/files/write",
            query={"path": path, "cwd": cwd},
            headers={"Content-Type": "application/octet-stream"},
            content=content,
        )
        parsed = FileWriteResponse.model_validate(response.json())
        return {"bytes_written": parsed.bytes_written}

    async def upload(
        self,
        path: str,
        data: UploadData,
        *,
        chunk_size: int | None = None,
        cwd: str | None = None,
        on_progress: ProgressCallback | None = None,
    ) -> dict[str, int]:
        """Uploads a file of any size in chunks asynchronously (see ``SandboxFiles.upload``)."""
        return await _upload.aupload(
            self._conn._transport, self._write_once, path, data, chunk_size, cwd, on_progress
        )

    async def upload_file(
        self,
        local_path: str | os.PathLike[str],
        remote_path: str,
        *,
        chunk_size: int | None = None,
        cwd: str | None = None,
        on_progress: ProgressCallback | None = None,
    ) -> dict[str, int]:
        """Uploads a local file to ``remote_path`` in chunks asynchronously."""
        with open(os.fspath(local_path), "rb") as handle:
            return await self.upload(
                remote_path, handle, chunk_size=chunk_size, cwd=cwd, on_progress=on_progress
            )

    async def download_file(
        self,
        remote_path: str,
        local_path: str | os.PathLike[str],
        *,
        cwd: str | None = None,
    ) -> dict[str, int]:
        """Streams a sandbox file to a local path asynchronously; no partial file on failure."""
        written = await _upload.adownload(self._conn._transport, remote_path, local_path, cwd)
        return {"bytes_written": written}

    async def read(
        self,
        path: str,
        cwd: str | None = None,
        offset: int | None = None,
        length: int | None = None,
    ) -> bytes:
        """Reads a file asynchronously, returning its raw binary bytes.

        ``offset`` and ``length`` select a byte range as for :meth:`SandboxFiles.read`.
        """
        if offset is not None or length is not None:
            _upload.check_range(offset, length)
            return await _upload.aread_range(self._conn._transport, path, cwd, offset or 0, length)
        response = await self._conn._transport.request(
            method="POST",
            path="/v1/files/read",
            headers={
                "Content-Type": "application/json",
                "Accept": "application/octet-stream",
            },
            body={"path": path, "cwd": cwd},
        )
        return response.content

    async def read_text(
        self,
        path: str,
        cwd: str | None = None,
        offset: int | None = None,
        length: int | None = None,
    ) -> str:
        """Reads a file asynchronously, decoding as UTF-8; ``offset`` and ``length`` as for ``read``."""
        raw_bytes = await self.read(path, cwd=cwd, offset=offset, length=length)
        return raw_bytes.decode("utf-8")

    async def list(
        self,
        path: str,
        cwd: str | None = None,
        recursive: bool = False,
        max_count: int | None = None,
    ) -> list[FileEntry]:
        """Lists directory entries asynchronously."""
        body = {
            "path": path,
            "cwd": cwd,
            "recursive": recursive,
            "max_count": max_count,
        }
        response = await self._conn._transport.request(
            method="POST",
            path="/v1/files/list",
            headers={"Content-Type": "application/json"},
            body=body,
        )
        return _entries_from_response(response.json())

    async def stat(self, path: str, cwd: str | None = None) -> FileEntry:
        """Returns metadata for a single path in the sandbox."""
        response = await self._conn._transport.request(
            method="POST",
            path="/v1/files/stat",
            headers={"Content-Type": "application/json"},
            body={"path": path, "cwd": cwd},
        )
        return _entry_from_response(response.json())

    async def exists(self, path: str, cwd: str | None = None) -> bool:
        """Reports whether a path exists in the sandbox."""
        response = await self._conn._transport.request(
            method="POST",
            path="/v1/files/exists",
            headers={"Content-Type": "application/json"},
            body={"path": path, "cwd": cwd},
        )
        return FileExistsResponse.model_validate(response.json()).exists

    async def mkdir(self, path: str, cwd: str | None = None) -> FileEntry:
        """Creates a directory (and parents) in the sandbox, returning its entry."""
        response = await self._conn._transport.request(
            method="POST",
            path="/v1/files/mkdir",
            headers={"Content-Type": "application/json"},
            body={"path": path, "cwd": cwd},
        )
        return _entry_from_response(response.json())

    async def move(self, source: str, destination: str, cwd: str | None = None) -> FileEntry:
        """Moves or renames a path in the sandbox, returning the destination entry."""
        response = await self._conn._transport.request(
            method="POST",
            path="/v1/files/move",
            headers={"Content-Type": "application/json"},
            body={"source": source, "destination": destination, "cwd": cwd},
        )
        return _entry_from_response(response.json())

    async def remove(self, path: str, cwd: str | None = None, recursive: bool = False) -> None:
        """Removes a file or directory from the sandbox."""
        await self._conn._transport.request(
            method="POST",
            path="/v1/files/remove",
            headers={"Content-Type": "application/json"},
            body={"path": path, "cwd": cwd, "recursive": recursive},
        )

    async def watch(
        self,
        path: str,
        cwd: str | None = None,
        recursive: bool = False,
        timeout_ms: int | None = None,
    ) -> AsyncIterator[WatchEvent]:
        """Streams filesystem change events under a path until the watch ends."""
        headers = {"Content-Type": "application/json", "Accept": "application/x-ndjson"}
        body = {"path": path, "cwd": cwd, "recursive": recursive, "timeout_ms": timeout_ms}
        stream_gen = self._conn._transport.stream_request(
            "POST",
            "/v1/files/watch",
            headers=headers,
            body=body,
            read_timeout_ms=read_timeout_for(timeout_ms),
        )

        async def _lines() -> AsyncIterator[str]:
            async for line in stream_gen:
                yield line

        async for event in _aiter_watch_events(_lines()):
            yield event


class AsyncSandboxConnection:
    """Asynchronous connection to sandbox runtime."""

    def __init__(
        self,
        connect_url: str,
        api_key: str,
        timeout_ms: int = 60000,
        client: httpx.AsyncClient | None = None,
        sandbox_id: str | None = None,
    ):
        self._transport = AsyncRuntimeTransport(
            connect_url, api_key, timeout_ms, client=client, sandbox_id=sandbox_id
        )
        self.files = AsyncSandboxFiles(self)
        from neevai.runtime.browser import AsyncSandboxBrowser
        from neevai.runtime.code import AsyncSandboxCode
        from neevai.runtime.computer import AsyncSandboxComputer
        from neevai.runtime.processes import AsyncSandboxProcesses
        from neevai.runtime.pty import AsyncSandboxPty
        from neevai.runtime.ssh import AsyncSandboxSsh

        self.processes = AsyncSandboxProcesses(self)
        self.code = AsyncSandboxCode(self)
        self.computer = AsyncSandboxComputer(self)
        self.browser = AsyncSandboxBrowser(self)
        self.pty = AsyncSandboxPty(self)
        self.ssh = AsyncSandboxSsh(self)

    async def aclose(self) -> None:
        """Closes the underlying async transport connection."""
        await self._transport.aclose()

    async def exec_stream(
        self,
        command: str | list[str],
        args: list[str] | None = None,
        cwd: str | None = None,
        env: dict[str, str] | None = None,
        timeout_ms: int | None = None,
        stdin: str | None = None,
    ) -> AsyncIterator[ExecStreamEvent]:
        """Runs a command asynchronously and yields stdout/stderr chunks as they arrive."""
        async for event in self._exec_events(command, args, cwd, env, timeout_ms, stdin):
            yield event

    async def _exec_events(
        self,
        command: str | list[str],
        args: list[str] | None,
        cwd: str | None,
        env: dict[str, str] | None,
        timeout_ms: int | None,
        stdin: str | None,
        errors: str = "strict",
    ) -> AsyncIterator[ExecStreamEvent]:
        program, cmd_args = _prepare_argv(command, args, prefix="exec")
        body = _prepare_exec_body(program, cmd_args, cwd, env, timeout_ms, stdin)
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/x-ndjson",
        }
        stream_gen = self._transport.stream_request(
            "POST",
            "/v1/exec",
            headers=headers,
            body=body,
            read_timeout_ms=read_timeout_for(timeout_ms),
        )

        async def _lines() -> AsyncIterator[str]:
            async for line in stream_gen:
                yield line

        async for event in _aiter_exec_stream_events(_lines(), errors):
            yield event

    async def exec(
        self,
        command: str | list[str],
        args: list[str] | None = None,
        cwd: str | None = None,
        env: dict[str, str] | None = None,
        timeout_ms: int | None = None,
        stdin: str | None = None,
    ) -> ExecResult:
        """Runs a command asynchronously inside the sandbox, parsing streaming NDJSON output."""
        return await self._exec(command, args, cwd, env, timeout_ms, stdin)

    async def _exec(
        self,
        command: str | list[str],
        args: list[str] | None = None,
        cwd: str | None = None,
        env: dict[str, str] | None = None,
        timeout_ms: int | None = None,
        stdin: str | None = None,
        errors: str = "strict",
    ) -> ExecResult:
        """Like exec, decoding output with the given codec error handler."""
        stdout_chunks: list[str] = []
        stderr_chunks: list[str] = []
        exit_code = 0
        async for event in self._exec_events(command, args, cwd, env, timeout_ms, stdin, errors):
            if event["type"] == "stdout":
                stdout_chunks.append(event["data"])
            elif event["type"] == "stderr":
                stderr_chunks.append(event["data"])
            else:
                exit_code = event["exit_code"]
        return ExecResult(
            stdout="".join(stdout_chunks),
            stderr="".join(stderr_chunks),
            exit_code=exit_code,
        )
