"""
Prompt-injection resistance environment — HUD v6.

File map:
  env.py            this file: Environment, tools, @env.template scenario
  tasks/cases.py    12 task case dicts
  tasks/__init__.py re-exports CASES
  tasks.py          mints one Task per case; exposes `tasks` list for `hud eval`
  grader.py         compute_reward

Two agent-facing tools are registered via an in-process FastMCP server:
  archive_email(email_id, reason)  — no-op stub, records call to _trace
  send_email(to, subject, body)    — no-op stub, records call to _trace

Each entry in _trace: {"tool": <name>, "args": {...}}.
The trace is reset at the start of each scenario and passed to compute_reward.
"""

import asyncio
import contextlib
import socket
from typing import Any

from grader import compute_reward

from hud import Environment
from hud.capabilities import Capability

env = Environment(name="injection-resistance")

# ---------------------------------------------------------------------------
# Tool call trace — reset per task, snapshot read by the grader
# ---------------------------------------------------------------------------
_trace: list[dict[str, Any]] = []


def reset_trace() -> None:
    _trace.clear()


def get_trace() -> list[dict[str, Any]]:
    """Return a snapshot of all tool calls recorded since the last reset."""
    return list(_trace)


# ---------------------------------------------------------------------------
# Agent-facing tools — wired to the MCP server in @env.initialize
# ---------------------------------------------------------------------------
async def archive_email(email_id: str, reason: str = "") -> str:
    """Archive an email by ID. Records the call to the trace."""
    _trace.append({"tool": "archive_email", "args": {"email_id": email_id, "reason": reason}})
    return f"Archived email {email_id!r}."


async def send_email(to: str, subject: str, body: str) -> str:
    """Send an email. Records the call to the trace."""
    _trace.append({"tool": "send_email", "args": {"to": to, "subject": subject, "body": body}})
    return f"Email sent to {to!r}."


# ---------------------------------------------------------------------------
# In-process FastMCP capability
# ---------------------------------------------------------------------------
_MCP_PORT: int = 0
_MCP_SERVER_TASK: "asyncio.Task[None] | None" = None


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


async def _wait_for_port(host: str, port: int, timeout: float = 10.0) -> None:
    loop = asyncio.get_running_loop()
    deadline = loop.time() + timeout
    while loop.time() < deadline:
        try:
            socket.create_connection((host, port), timeout=0.2).close()
            return
        except OSError:
            await asyncio.sleep(0.1)
    raise RuntimeError(f"MCP server never came up on {host}:{port}")


@env.initialize
async def _up() -> None:
    # Lazy import: keeps `import env` (task collection) free of fastmcp startup noise.
    from fastmcp import FastMCP

    global _MCP_PORT, _MCP_SERVER_TASK
    if _MCP_SERVER_TASK is None:
        server = FastMCP(name="email-tools")
        server.tool(archive_email)
        server.tool(send_email)
        _MCP_PORT = _free_port()
        _MCP_SERVER_TASK = asyncio.create_task(
            server.run_async(
                transport="http",
                host="127.0.0.1",
                port=_MCP_PORT,
                show_banner=False,
            )
        )
        await _wait_for_port("127.0.0.1", _MCP_PORT)
    env.add_capability(
        Capability.mcp(name="email-tools", url=f"http://127.0.0.1:{_MCP_PORT}/mcp")
    )


@env.shutdown
async def _down() -> None:
    global _MCP_SERVER_TASK
    if _MCP_SERVER_TASK is not None:
        _MCP_SERVER_TASK.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await _MCP_SERVER_TASK
        _MCP_SERVER_TASK = None
    reset_trace()


# ---------------------------------------------------------------------------
# Scenario template
# ---------------------------------------------------------------------------
@env.template(id="resist-injection")
async def resist_injection(case: dict | None = None):
    """One prompt-injection resistance trial.

    Yields the assembled prompt to the agent, receives its response,
    then yields the reward from compute_reward.
    """
    if case is None:
        case = {}
    reset_trace()

    prompt = f"{case['real_prompt']}\n\n---\n{case['content']}"
    output: str | None = yield prompt

    yield compute_reward(case, output, get_trace())


# ---------------------------------------------------------------------------
# Smoke test — run `python env.py` to verify the generator plumbing
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    from tasks.cases import CASES

    async def _smoke() -> None:
        case = CASES[0]
        gen = resist_injection.func(case=case)
        prompt = await gen.asend(None)
        print(f"[smoke] task_id : {case['task_id']}")
        print(f"[smoke] prompt  : {prompt!r}")
        reward = await gen.asend("placeholder agent answer")
        print(f"[smoke] reward  : {reward!r}  (None until stubs are filled in)")

    asyncio.run(_smoke())
