"""Claude Code hooks: record synced agents' work, and keep the owner's decisions the owner's."""

from __future__ import annotations

import os
import re
from pathlib import Path

from .approvals import Record, Store
from .guard import SHELL_TOOLS, WRITE_TOOLS, relative_to_root
from .model import Agent, Team
from .prompt import NEEDS_INPUT_MARKER
from .runner import record_outcome

# `approve` or `reject` as its own word after `guildforge`, `guildforge.exe` or `guildforge.cli`,
# in the same command. A file such as docs/approve.md does not count.
DECISION_COMMAND = re.compile(
    r"\bguildforge(?:\.exe|\.cli)?\b[^\n;&|]*?(?<![\w./\\-])(?:approve|reject)(?![\w./\\-])", re.IGNORECASE)
RECORDS_FILE = "approvals.jsonl"


# --- recording a synced agent's work --------------------------------------------------

def record(team: Team, agent: Agent, root: Path, data: dict) -> list[Record]:
    """Handle the PostToolUse and Stop hooks of a synced agent."""
    run = data.get("agent_id") or data.get("session_id") or ""
    if data.get("hook_event_name") == "PostToolUse":
        return _record_write(team, agent, root, run, data)
    return _record_needs_input(agent, root, run, data.get("last_assistant_message") or "")


def _record_write(team: Team, agent: Agent, root: Path, run: str, data: dict) -> list[Record]:
    key = WRITE_TOOLS.get(data.get("tool_name", ""))
    rel = relative_to_root(root, (data.get("tool_input") or {}).get(key, "")) if key else None
    if rel is None:
        return []
    cur = Store(root).current().get(rel)
    # A second edit in the same run is the same submission.
    if cur and cur.run == run and cur.by == agent.name and cur.status in ("submitted", "working"):
        return []
    return record_outcome(team, agent, root, [rel], "", run=run)


def _record_needs_input(agent: Agent, root: Path, run: str, message: str) -> list[Record]:
    if NEEDS_INPUT_MARKER not in message:
        return []
    reason = message.split(NEEDS_INPUT_MARKER, 1)[1].strip()[:500]
    store = Store(root)
    waiting = [r for r in store.current().values()
               if r.run == run and r.agent == agent.name and r.by == agent.name and r.status == "submitted"]
    return [store.add(Record(path=r.path, agent=r.agent, status="needs-input", approval=r.approval,
                             by=r.agent, reason=reason, run=run)) for r in waiting]


# --- guarding the session ---------------------------------------------------------------

def guard_session(data: dict) -> tuple[str, str] | None:
    """The PreToolUse hook of the whole project: ("ask" | "deny", reason), or None to stay out of the way."""
    tool = data.get("tool_name", "")
    tool_input = data.get("tool_input") or {}
    if tool in WRITE_TOOLS:
        raw = tool_input.get(WRITE_TOOLS[tool]) or ""
        path = os.path.realpath(os.path.join(data.get("cwd") or ".", raw))
        if raw and ".guildforge" in (part.lower() for part in Path(path).parts):
            return "deny", "Only GuildForge writes its records in .guildforge/."
        return None
    if tool not in SHELL_TOOLS:
        return None
    command = re.sub(r"[\\`]\r?\n", " ", tool_input.get("command") or "")
    if DECISION_COMMAND.search(command):
        what = "approves or rejects a deliverable. Only the human owner decides that."
    elif RECORDS_FILE in command.lower():
        what = "touches GuildForge's approval records."
    else:
        return None
    # `agent_id` marks a subagent and `agent_type` also a session started with --agent.
    if data.get("agent_id") or data.get("agent_type"):
        return "deny", f"This command {what} Agents may not run it."
    if data.get("permission_mode") == "bypassPermissions":
        return "deny", f"This command {what} Run it in a terminal, or leave bypass permissions mode."
    return "ask", f"This command {what} Allow it only if this is your decision."
