"""Claude Code hooks: record synced agents' work, and keep the owner's decisions the owner's."""

from __future__ import annotations

import os
import re
from pathlib import Path

from .approvals import Record, Store
from .context import DECISIONS
from .guard import SHELL_TOOLS, WRITE_TOOLS, relative_to_root
from .model import Agent, Team
from .runner import record_outcome, waiting_for

# `approve`, `reject` or `remember` as its own word after `guildforge`, `guildforge.exe` or `guildforge.cli`,
# in the same command. A file such as docs/approve.md does not count.
DECISION_COMMAND = re.compile(
    r"\bguildforge(?:\.exe|\.cli)?\b[^\n;&|]*?(?<![\w./\\-])(approve|reject|remember)(?![\w./\\-])", re.IGNORECASE)
RECORDS_FILE = "approvals.jsonl"


# --- recording a synced agent's work --------------------------------------------------

def record(team: Team, agent: Agent, root: Path, data: dict) -> list[Record]:
    """Handle the PostToolUse and Stop hooks of a synced agent."""
    run = data.get("agent_id") or data.get("session_id") or ""
    if data.get("hook_event_name") == "PostToolUse":
        return _record_write(team, agent, root, run, data)
    return _record_needs_input(agent, root, run, data.get("last_assistant_message") or "")


def unrecorded_warning(team: Team, agent: Agent, root: Path, data: dict) -> str | None:
    """What to tell an agent that wrote a file in its output folder which gets no approval record."""
    if data.get("hook_event_name") != "PostToolUse":
        return None
    rel = _written_path(root, data)
    # Files in a write scope, such as code and assets, are never recorded, so they are not news.
    if rel is None or not rel.startswith(team.writable_paths(agent)[0]):
        return None
    found = team.find_deliverable(rel)
    if found and found[0].name == agent.name:
        return None
    listed = ", ".join(path for path, _ in team.deliverable_paths(agent))
    return (f"{rel} is not one of your deliverables, so it was not recorded and cannot be reviewed or approved. "
            f"Your deliverables are: {listed or 'none'}. If this work needs approval, write it as one of them; "
            "otherwise say in your report that it is not recorded.")


def _written_path(root: Path, data: dict) -> str | None:
    key = WRITE_TOOLS.get(data.get("tool_name", ""))
    return relative_to_root(root, (data.get("tool_input") or {}).get(key, "")) if key else None


def _record_write(team: Team, agent: Agent, root: Path, run: str, data: dict) -> list[Record]:
    rel = _written_path(root, data)
    if rel is None:
        return []
    cur = Store(root).current().get(rel)
    # A second edit in the same run is the same submission.
    if cur and cur.run == run and cur.by == agent.name and cur.status in ("submitted", "working"):
        return []
    return record_outcome(team, agent, root, [rel], "", run=run)


def _record_needs_input(agent: Agent, root: Path, run: str, message: str) -> list[Record]:
    reason = waiting_for(message)
    if reason is None:
        return []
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
        parts = [part.lower() for part in Path(path).parts]
        if raw and ".guildforge" in parts:
            return "deny", "Only GuildForge writes its records in .guildforge/."
        if raw and "/".join(parts).endswith("/" + DECISIONS):
            return "deny", f"Only 'guildforge remember' writes the owner's decisions in {DECISIONS}."
        return None
    if tool not in SHELL_TOOLS:
        return None
    command = re.sub(r"[\\`]\r?\n", " ", tool_input.get("command") or "")
    match = DECISION_COMMAND.search(command)
    if match and match.group(1).lower() == "remember":
        what = "saves a decision in your name. Check that it says what you answered."
    elif match:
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
