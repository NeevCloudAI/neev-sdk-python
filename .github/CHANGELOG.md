# Changelog

All notable changes to this project are documented here. The format is based on
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres
to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.11.0] - 2026-12-24

### Added

- Computer use: `sandbox.computer` takes screenshots and drives the mouse and keyboard of a sandbox created with `desktop={"enabled": True}` (`status`, `screenshot`, `move`, `click`, `drag`, `scroll`, `type`, `key`, `batch`). It raises `ComputerUseNotEnabledError` on a sandbox without a desktop. Sync and async.
- `desktop` on `CreateSandboxParams`, and `desktop` on a sandbox's data.
- `sandbox.computer.is_enabled()` reports whether the sandbox has a desktop without raising, and `move`, `click`, `drag` and `scroll` return the pointer position as `ComputerPoint`.
- Agent tools: `computer_screenshot`, `computer_click`, `computer_type` and `computer_key` let a model see and drive the desktop. `SandboxTools.create(sandbox)` and `await AsyncSandboxTools.create(sandbox)` add them when the sandbox has one. The Claude Agent SDK, OpenAI Agents and LangChain adapters return the screenshot to the model as an image. Descriptions and schemas match the JS SDK.
- Screenshots: `sandbox.computer.screenshot()` returns a `ComputerScreenshot` with the image `data`, its `token`, `scale`, display size and `changed_region`. `scale_to` or `max_long_edge` shrink it, `region` captures part of the screen, and `if_changed_since` with an earlier token comes back `unchanged=True` with no image when nothing changed (`changed_region_only` returns just the changed part).
- Pointer calls take `coordinate_space="scaled"` with the screenshot's `scale_to` or `max_long_edge`, and `ComputerPoint` adds `display_x` and `display_y`. `screenshot_after` on `move`, `click`, `drag`, `scroll`, `type` and `key` returns the screen after the call as `screenshot`; `type` and `key` now return `ComputerInputResult`.
- `sandbox.computer.cursor_position()` and `sandbox.computer.windows()`. Window titles are set by apps in the sandbox; treat them as untrusted.
- Batch steps: `wait_stable` (`quiet_ms`, `timeout_ms`), `key` with `hold: "down"` or `"up"`, and screenshot steps with `region`, `if_changed_since` and `changed_region_only`.
- Browser DevTools: `sandbox.browser.cdp_url()` returns the DevTools WebSocket URL (`wss://…/v1/browser/cdp`) and headers for Playwright or any CDP client, `connect_playwright(chromium)` connects Playwright to the sandbox's browser, waiting up to `start_timeout` seconds (15 by default) for it to start listening, and `version()` reports it. They raise `BrowserNotRunningError` when no browser listens for DevTools: start any Chromium-based browser with `--remote-debugging-port=9222`, its own `--user-data-dir` and `--no-sandbox` (in the Playwright template, `chromium` does this). Works on your own images and without a desktop. Playwright is not a dependency. Sync and async.
- Agent tools: `computer_cursor_position` and `computer_windows`, and the computer tools match the sandbox MCP server's: `computer_screenshot` takes `scale_to`, `max_long_edge`, `region`, `if_changed_since` and `changed_region_only` and returns a token; `computer_click`, `computer_type` and `computer_key` take `screenshot_after`, `format`, `scale_to` and `max_long_edge`. The adapters return an unchanged screen as text only and `screenshot_after` as an image.
- Desktop handoff: `sandbox.handoff(message, timeout_seconds=None)` hands the desktop to a person and returns a `Handoff` with the `url` to send them; `wait_for_handoff(handoff_id, timeout_ms=None)` returns once the desktop is released, `cancel_handoff(handoff_id)` takes it back and `get_handoff(handoff_id)` reads one. The same calls are on `client.sandboxes` by id, sync and async. A second handoff raises `ConflictError` with code `handoff_active`, and a computer call while a person has control raises `ConflictError`.
- Agent tools: on a sandbox with a desktop, `create()` also adds `computer_request_handoff`, `computer_wait_for_control` and `computer_take_back_control`, matching the sandbox MCP server.
- Agents: `agent.restore(snapshot_id, name)` and `client.agents.restore(id, snapshot_id, name)` make a new agent from one of an agent's Ready snapshots.
- `GoneError` for HTTP 410, and the `Handoff` and `HandoffStatus` types.

### Changed

- The default HTTP clients keep idle connections for 30 s instead of 5 s, so calls a few seconds apart reuse the connection instead of paying a new TLS handshake. A client you pass in is used as is.
- The docs are organized by product.

### Fixed

- `connect_playwright()` accepts Playwright's `chromium` under pyright and mypy, sync and async, and waits up to `start_timeout` seconds for a browser that is still starting instead of failing at once. A `headers=` argument no longer raises; those headers are sent with the sandbox's own, which win.
- `ComputerScreenshotData.data` is `bytes`, decoded from base64, so a model built from raw bytes works.
- After `screenshot_after`, the adapters send the desktop's reply as compact JSON, `{}` for `computer_type` and `computer_key`, matching the MCP server.

## [0.9.0] - 2026-11-10

### Breaking changes

- The audit trail returns OCSF events. `AuditTrail.records` is now `data: list[AuditEvent]`, and `AuditRecord` and `AuditTrail.sandbox_id` are removed. Each event has `time` (ms), `actor`, `status`, `device` and `cloud.org`; `api` and `resources` are set on API Activity events only, so check `e.api` before reading `e.api.operation`.
- `Sandbox.replicas` and `AsyncSandbox.replicas` are removed. Read `phase` instead, which is `"Paused"` while a sandbox is paused.
- `APIError.body` on runtime errors is now the full parsed response body, not just `code` and `message`.

### Added

- Agent tools: `SandboxTools` and `AsyncSandboxTools` in `neevai.agent_tools` give a model sandbox tools to run commands, read, write, stat, move and delete files, expose ports, checkpoint and roll back, and run background processes. Descriptions, schemas and error text match the JS SDK.
- `specs()` and `FatalGuard` plug the tools into any framework, with ready adapters for the Claude Agent SDK, OpenAI Agents and LangChain (`neevai.agent_tools.claude`, `.openai_agents`, `.langchain`; install the `claude`, `openai-agents` or `langchain` extra).
- Code interpreter: `sandbox.code.run(code)` runs Python in a persistent kernel on the interpreter template, and `sandbox.code.create_context()`, `list_contexts`, `restart_context` and `delete_context` manage separate kernels. Sync and async.
- Sandbox labels: `labels=` on create and list, and `sandbox.labels`.
- `client.sandboxes.wait_for_snapshot(id)` and `sandbox.snapshot(params, wait_until_ready=True)` wait for a snapshot to be Ready.
- The audit trail records the programs a sandbox runs (Process Activity, `class_uid` 1007) and the connections they open (Network Activity, 4001) alongside API calls (API Activity, 6003), with new `AuditProcess`, `AuditFile`, `AuditDstEndpoint` and `AuditDevice` models. `sandboxes.update(id, {"execution_trace": False})` turns this off without a restart, and `sandbox.execution_trace` reports the setting.
- Audit filters: `operation`, `status`, `actor_type`, `actor_uid` and `credential_uid`.
- Agent snapshots and forks: `client.agents.create_snapshot`, `list_snapshots` and `fork`, and `snapshot()`, `snapshots()` and `fork(name)` on the `Agent` and `AsyncAgent` handles.
- `files.read` and `files.read_text` take `offset` and `length` to read a byte range.
- Snapshots have an optional `trigger` (`manual` or `memory_pressure`), and `snapshot_type` adds `"filesystem"` for a /workspace-only snapshot that restores onto any sandbox image.

### Changed

- HTTP 425, such as calling an agent that is still provisioning, raises the new `TooEarlyError` (an `APIError`).
- API errors are parsed the same way for every call. `code` falls back to the sandbox's `reason_code`, and a body that isn't a JSON object is kept as raw `details` instead of raising `AttributeError`.
- Examples and docs use the `sb-ubuntu-26-04-dev` template, and `examples/docker.py` is new.

### Fixed

- `exec`, `exec_stream`, `files.watch` and `processes.get(id, wait=True)` no longer time out at the client's 60 s read timeout when given a longer `timeout_ms`.
- `get_url` / `get_port_url` no longer wait out their timeout when the app itself answers 403 or 404.

## [0.8.2] - 2026-10-05

### Fixed

- String enums from the API now subclass `str`, so they compare equal to their values. `client.sandboxes.get_snapshot(id).status == "Ready"` is `True` once a snapshot is ready. Before, it was always `False`, so a `while ... != "Ready"` poll never ended. The same applies to `outcome` on audit records, a sandbox's phase, agent status, and the other enums.
- Request bodies are encoded the way the API expects, so IDs straight from SDK models work. `sandbox.rollback(snap.id)` and `client.sandboxes.rollback(id, snap.id)` raised `TypeError: Object of type UUID is not JSON serializable`, because a snapshot's `id` is a `UUID`. UUIDs, enums and datetimes inside any request body now serialise to their API form. `snapshot_id` parameters accept `str | UUID`, so passing `snap.id` also type-checks.

## [0.8.1] - 2026-10-05

### Changed

- `APIError.code` is now the API's machine-readable code (`not_found`, `sandbox_quota_exceeded`, …). In 0.8.0 it held the human-readable message text, so code that compares `code` against message text must switch to the new codes. The text itself is in `error.body["message"]`. `APIError.scope` names the limit a quota refusal hit, and the message comes from the API's `message`. A `503` raises the new `ServiceUnavailableError`, a subclass of `InternalServerError`.

### Added

- `sandbox.audit()` / `client.sandboxes.audit(id)` and `agent.audit()` / `client.agents.audit(id)` read one page of what ran inside a sandbox — program names (never arguments), process and file operations, the credential each was made under, and how it ended. Page with `cursor=trail.next_cursor`.
- Preview URLs are gated by a per-port slug. `expose_port(port, slug=...)` and `get_url(port, slug=...)` choose one; exposing an exposed port with a different slug rotates it and breaks the old URL. `SandboxPort` now carries `slug`.
- `update()` accepts `egress_add` / `egress_remove` to edit the allow-list in place without restating it. Combining them with `egress` (or `allow_internet` / `allow_egress`) is rejected before the request.
- Sandboxes and agents can be addressed by name wherever an id is accepted.
- `sandbox.addressable` reports whether a new sandbox can be reached yet; `wait_until_ready()` now waits for it.
- Agents gain `keepalive()`, `rollback(snapshot_id)`, preview ports (`expose_port` / `list_ports` / `revoke_port` / `get_url`), and an idle window: `idle_timeout_seconds` on create and update, read back as `agent.idle_timeout_seconds`.
- `sandbox.files.upload(path, data)` sends bytes, str, or a seekable file in resumable chunks with progress; `files.write` uses it automatically above 1 MiB, so large writes no longer fail. `files.upload_file(local_path, remote_path)` and `files.download_file(remote_path, local_path)` move files to and from local disk without buffering them, and a failed download leaves no partial file.
- Sandbox templates carry an `icon`. `last_crash` is cleared once a restore from a snapshot taken before the crash completes.

## [0.8.0] - 2026-09-23

### Changed

- **Breaking:** the in-place snapshot revert is renamed from `restore` to `rollback`, and the create-from-snapshot field from `from_snapshot` to `restore`. Callers using `restore` to revert in place must switch to `rollback`.
- **Breaking:** `pause()` no longer takes `preserve_memory`. A pause always captures full state and a resume always restores from it.
- `0.8.0` drops the pre-release suffix, so it is the first version a plain `pip install neevai` resolves to.

### Added

- In-place resize and live egress update with `sandboxes.update` / `sandbox.update`, on the sync and async clients, and the same `allow_internet` / `allow_egress` convenience on `agents.update`.
- Lifecycle windows: `keepalive`, `update_timeout`, and `lifecycle` plus your own `image` / `command` at create time.
- `last_crash` on the sandbox and agent handles.
- `name`, `status`, and `sandbox_id` filters on `sandboxes.list()`.

## [0.7.0b0] - 2026-07-22

### Added

- Interactive PTY sessions with `sandbox.pty.create(...)`, on the sync and async clients. Output streams to the `on_data` callback; drive the session with `send_input` / `resize` / `kill`, wait for its exit code with `wait()`, and reattach with `pty.create(id=...)`. Adds a `websockets` dependency, used only for PTY.
- Preview ports on the sandbox handle: `expose_port(port)` / `list_ports()` / `revoke_port(port)`, and `get_url(port)`, which exposes the port and waits until its preview URL is reachable.
- Filesystem control and watch on `sandbox.files`: `stat`, `mkdir`, `move`, `exists`, `remove(path, recursive=False)`, and `watch(path, recursive=False, timeout_ms=None)`, which streams a `WatchEvent` per change.

## [0.6.0b0] - 2026-06-22

### Changed

- Renamed `examples/agents/` â†’ `examples/agent_patterns/`.
- Renamed `examples/use_cases/` â†’ `examples/workflow_examples/`.
- Renamed `ai_interpreter.py` â†’ `minimal_agent.py`.
- Renamed `NEEVAI_USE_CASE_MAX_STEPS` â†’ `NEEVAI_WORKFLOW_MAX_STEPS`.

### Added

- `client.agents` resource â€” `create`, `list`, `get`, `update`, `pause`, `resume`, `delete` for platform agents in a project scope.
- `client.agent_templates` resource â€” read-only `list()` and `get()` for the global agent template catalogue.
- `Agent` / `AsyncAgent` handle â€” `refresh`, `wait_until_ready`, `update`, `pause`, `resume`, `delete`, `sandbox()`, and `to_json()`.
- Runnable example [`examples/create_agent.py`](examples/create_agent.py) â€” agent template catalogue, create, sandbox exec, update, pause, delete.
- `sandbox.exec_stream()` on sync and async handles â€” yields incremental stdout/stderr/exit NDJSON events; buffered `exec()` now drains `exec_stream()` internally.
- `client.templates` resource â€” `list()` and `get()` for platform sandbox-template catalogue.
- Runnable examples: `parallel_fanout.py`, `sandbox_metrics.py`, `streaming_exec.py`, and agent demos under `examples/agent_patterns/`.
- Optional dependency group `agents` (`langchain`, `langchain-openai`, `langgraph`) for LangChain example.
- Initial SDK scaffold: `NeevAI` and `AsyncNeevAI` client with env/option config resolution.
- `neev.sandboxes` resource â€” `create`, `list`, `get`, `pause`, `resume`, `delete`, `metrics`.
- `Sandbox` handle with `refresh`, `wait_until_ready`, `pause`, `resume`, `delete`, `metrics`.
- Typed error hierarchy (`NeevAIError` and HTTP-status subclasses).
- HTTP transport with timeout and exponential-backoff retries on network errors, `429`, and `5xx`.
- Generated Python types from the AI Agent Service OpenAPI spec via `datamodel-code-generator`.
- Sandbox files: `sandbox.files.write()`, `sandbox.files.read()`, `sandbox.files.read_text()`, `sandbox.files.list()`.
- Sandbox exec: `sandbox.exec()` runs a command in a running sandbox and returns `{ stdout, stderr, exit_code }`.
- CI workflows (`python-ci.yml`, `release.yml`), Ruff lint/format config, project docs and examples.

### Fixed

- CI: `gen_types.py` now uses the `typing.TypedDict` model type expected by current
  `datamodel-code-generator`, strips the volatile generation timestamp, and runs
  `ruff format` on the output so generated code matches project style.
- Lint: replaced `raise X(..., cause=e)` with `raise X(...) from e` throughout the
  transport layer to satisfy `B904`.
- Lint: applied Ruff's safe auto-fixes (unused imports, `dict | None` syntax,
  import sorting, deprecated `typing` aliases) and formatters across the codebase.
