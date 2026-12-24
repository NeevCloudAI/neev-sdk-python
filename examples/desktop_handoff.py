"""
Hand a sandbox's desktop to a person for a step an agent can't do, then take it back.

Creates a sandbox with a desktop, starts a handoff and prints its link, waits up to two
minutes for the person to press Done, takes the desktop back if they haven't, and takes a
screenshot to see what they did. Open the printed link in a browser to try it.

Run::

    NEEV_API_KEY=... NEEV_ORG_ID=... NEEV_PROJECT_ID=... \\
        uv run python examples/desktop_handoff.py
"""

from __future__ import annotations

from neevai import NeevAI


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

            handoff = sandbox.handoff(
                "Open the browser, look around, then press Done", timeout_seconds=600
            )
            print("open this link:", handoff.url)

            h = sandbox.wait_for_handoff(handoff.id, timeout_ms=120_000)
            if not h.released:
                print("no answer after two minutes; taking the desktop back")
                h = sandbox.cancel_handoff(handoff.id)
                if not h.released:
                    h = sandbox.wait_for_handoff(handoff.id)
            print("handoff ended:", h.status.value)

            shot = sandbox.computer.screenshot(format="jpeg")
            if shot.data:
                print("screenshot:", len(shot.data), "bytes")
        finally:
            sandbox.delete()


if __name__ == "__main__":
    main()
