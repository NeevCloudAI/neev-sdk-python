"""
Take a filesystem-only snapshot of a sandbox, then a full one for contrast, and
list the sandbox's snapshots with their types.

A ``filesystem`` snapshot captures ``/workspace`` only, without process memory,
so it can be restored onto any sandbox image. A ``full`` snapshot (the server
default) also captures process memory.

Prerequisites
-------------

Required environment variables:

- ``NEEV_API_KEY`` — API key for your organization
- ``NEEV_ORG_ID`` — organization ID
- ``NEEV_PROJECT_ID`` — project ID

Optional overrides:

- ``NEEV_SANDBOX`` — name or id of an existing, running sandbox to snapshot. Its
  ``/workspace`` must hold at least one file: a filesystem snapshot of an empty
  workspace fails. Unset: the example creates a sandbox, writes a file to
  ``/workspace``, and deletes the sandbox at the end.
- ``NEEV_SANDBOX_TEMPLATE_ID`` — template for the created sandbox (default:
  ``sb-ubuntu-26-04-dev``)
- ``NEEV_SNAPSHOT_NAME`` — name for the filesystem snapshot; the full one gets
  the same name with ``-full`` appended
- ``NEEV_SNAPSHOT_TYPE`` — type of the first snapshot (default ``filesystem``);
  the SDK rejects an invalid value, and the example prints that error and exits 1
- ``NEEV_KEEP_SNAPSHOTS`` — set to ``1`` to keep the snapshots this example
  creates (by default it deletes them at the end)
- ``NEEVAI_WAIT_TIMEOUT_MS`` — max time to wait for the sandbox and each
  snapshot (default: ``300000``)

Flow
----

1. **Sandbox** — get ``NEEV_SANDBOX`` by name or id, or create one and write
   ``demo/message.txt``
2. **Filesystem snapshot** — ``sandbox.snapshot({"snapshot_type": "filesystem"})``
   returns Pending; ``wait_for_snapshot`` waits until it is Ready
3. **Full snapshot** — the same with ``"full"``, for contrast
4. **List** — ``client.sandboxes.list_snapshots(sandbox.id, limit=50)``, with each
   one's type and status
5. **Cleanup** — delete the snapshots (unless ``NEEV_KEEP_SNAPSHOTS=1``) and the
   sandbox if the example created it

Example Output
--------------

::

    [fs-snapshot] created sandbox sb-abc123
    [fs-snapshot] wrote demo/message.txt
    [fs-snapshot] filesystem snapshot pending: snap-1 (status=Pending)
    [fs-snapshot] ready: id=snap-1 type=filesystem status=Ready
    [fs-snapshot] full snapshot pending: snap-2 (status=Pending)
    [fs-snapshot] ready: id=snap-2 type=full status=Ready
    snapshots of fs-snapshot-demo-…:
    * snap-1  filesystem  Ready     fs-demo
    * snap-2  full        Ready     fs-demo-full
    [fs-snapshot] deleting snapshot snap-1
    [fs-snapshot] deleting snapshot snap-2
    [fs-snapshot] deleting sandbox sb-abc123

Stdout / stderr
---------------

- **stdout** — the snapshot list
- **stderr** — ``[fs-snapshot]`` progress lines and any ``NeevAIError`` on failure;
  the example then exits with status 1

Run::

    NEEV_API_KEY=... NEEV_ORG_ID=... NEEV_PROJECT_ID=... \\
    uv run python examples/filesystem_snapshot.py
"""

from __future__ import annotations

import os
import sys
import time
from typing import Any

from neevai import NeevAI, NeevAIError, Sandbox, Snapshot

# Tunable defaults — override via environment variables listed in the docstring.
SANDBOX = os.environ.get("NEEV_SANDBOX") or None
TEMPLATE = os.environ.get("NEEV_SANDBOX_TEMPLATE_ID", "sb-ubuntu-26-04-dev")
SNAPSHOT_NAME = os.environ.get("NEEV_SNAPSHOT_NAME") or None
SNAPSHOT_TYPE = os.environ.get("NEEV_SNAPSHOT_TYPE") or "filesystem"
KEEP_SNAPSHOTS = os.environ.get("NEEV_KEEP_SNAPSHOTS") == "1"
WAIT_TIMEOUT_MS = int(os.environ.get("NEEVAI_WAIT_TIMEOUT_MS", "300000"))

MESSAGE_PATH = "demo/message.txt"
LIST_LIMIT = 50  # one page of the sandbox's snapshots, enough to show the two taken here


def log(message: str) -> None:
    """Print a ``[fs-snapshot]`` progress line to stderr."""
    print(f"[fs-snapshot] {message}", file=sys.stderr)


def snapshot_and_wait(
    client: NeevAI, sandbox: Sandbox, snapshot_type: str, name: str | None, created: list[str]
) -> Snapshot:
    """Create a snapshot, record its id for cleanup, and wait until it is Ready."""
    body: dict[str, Any] = {"snapshot_type": snapshot_type}
    if name:
        body["name"] = name
    # Raises NeevAIError for an invalid snapshot_type before any request is sent.
    pending = sandbox.snapshot(body)
    created.append(str(pending.id))
    log(
        f"{pending.snapshot_type.value} snapshot pending: {pending.id} "
        f"(status={pending.status.value})"
    )
    # Raises if the capture fails or does not finish within WAIT_TIMEOUT_MS.
    snap = client.sandboxes.wait_for_snapshot(pending.id, timeout_ms=WAIT_TIMEOUT_MS)
    log(f"ready: id={snap.id} type={snap.snapshot_type.value} status={snap.status.value}")
    return snap


def main() -> int:
    created: list[str] = []
    owned: Sandbox | None = None  # set only if this example created the sandbox

    with NeevAI() as client:
        try:
            # --- Sandbox: an existing one, or a new one with a file in /workspace ---
            if SANDBOX:
                sandbox = client.sandboxes.get(SANDBOX)  # by name or id
                log(f"using sandbox {sandbox.name} ({sandbox.id}) phase={sandbox.phase}")
            else:
                owned = sandbox = client.sandboxes.create(
                    {
                        "name": f"fs-snapshot-demo-{int(time.time())}",
                        "sandbox_template_id": TEMPLATE,
                    }
                )
                log(f"created sandbox {sandbox.id}")
                sandbox.wait_until_ready(timeout_ms=WAIT_TIMEOUT_MS)
                sandbox.files.write(MESSAGE_PATH, "captured by a filesystem snapshot")
                log(f"wrote {MESSAGE_PATH}")

            # --- Snapshot of type NEEV_SNAPSHOT_TYPE ("filesystem" by default) ---
            fs_snap = snapshot_and_wait(client, sandbox, SNAPSHOT_TYPE, SNAPSHOT_NAME, created)
            if fs_snap.snapshot_type.value != SNAPSHOT_TYPE:
                raise NeevAIError(
                    f"expected snapshot_type {SNAPSHOT_TYPE}, got {fs_snap.snapshot_type.value}"
                )

            # --- Full snapshot (filesystem + process memory), for contrast ---
            full_name = f"{SNAPSHOT_NAME}-full" if SNAPSHOT_NAME else None
            snapshot_and_wait(client, sandbox, "full", full_name, created)

            # --- List the sandbox's snapshots with their types ---
            snapshots = client.sandboxes.list_snapshots(sandbox.id, limit=LIST_LIMIT)
            print(f"snapshots of {sandbox.name}:")
            for snap in snapshots:
                mark = "*" if str(snap.id) in created else " "
                print(
                    f"{mark} {snap.id}  {snap.snapshot_type.value:<10}  "
                    f"{snap.status.value:<8}  {snap.name or ''}"
                )
        except NeevAIError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 1
        finally:
            # --- Cleanup: the snapshots (they count toward the project's snapshot
            # quota) unless NEEV_KEEP_SNAPSHOTS=1, then the sandbox if this example
            # created it ---
            if not KEEP_SNAPSHOTS:
                for snap_id in created:
                    log(f"deleting snapshot {snap_id}")
                    try:
                        client.sandboxes.delete_snapshot(snap_id)
                    except NeevAIError as exc:
                        log(f"could not delete snapshot {snap_id}: {exc}")
            if owned is not None:
                log(f"deleting sandbox {owned.id}")
                try:
                    owned.delete()
                except NeevAIError as exc:
                    log(f"could not delete sandbox {owned.id}: {exc}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
