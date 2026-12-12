"""Decide whether an agent may use a tool call. Used by the runner hook and `guildforge guard`."""

from __future__ import annotations

import os
from pathlib import Path

from .model import Agent, Team, normalize

WRITE_TOOLS = {"Write": "file_path", "Edit": "file_path", "MultiEdit": "file_path", "NotebookEdit": "notebook_path"}
SHELL_TOOLS = {"Bash", "PowerShell"}
RESERVED = (".guildforge/",)
# Characters that would let one allowed command run another.
SHELL_CHAINING = (";", "&", "|", "`", "$(", ">", "<", "\n")


def check(team: Team, agent: Agent, root: Path, tool_name: str, tool_input: dict) -> str | None:
    """None if allowed, otherwise the reason for denying the call."""
    if tool_name in WRITE_TOOLS:
        raw = tool_input.get(WRITE_TOOLS[tool_name]) or ""
        return check_write(team, agent, root, raw)
    if tool_name in SHELL_TOOLS:
        return check_command(agent, tool_input.get("command") or "")
    return None


def check_write(team: Team, agent: Agent, root: Path, raw_path: str) -> str | None:
    rel = relative_to_root(root, raw_path)
    if rel is None:
        return f"{agent.name} may not write outside the project: {raw_path}"
    if any(rel.startswith(r) for r in RESERVED):
        return f"{agent.name} may not write GuildForge's records in {rel}"
    allowed = team.writable_paths(agent)
    for p in allowed:
        if (p.endswith("/") and rel.startswith(p)) or rel == p:
            return None
    return f"{agent.name} may write only to {', '.join(allowed)}; denied: {rel}"


def check_command(agent: Agent, command: str) -> str | None:
    cmd = command.strip()
    if not agent.commands:
        return f"{agent.name} has no permission to run commands"
    if any(c in cmd for c in SHELL_CHAINING):
        return f"{agent.name} may run only single allowlisted commands, without chaining or redirection"
    for allowed in agent.commands:
        if cmd == allowed or cmd.startswith(allowed + " "):
            return None
    return f"{agent.name} may run only: {', '.join(agent.commands)}; denied: {cmd}"


def relative_to_root(root: Path, raw_path: str) -> str | None:
    """Host-relative POSIX path, or None if the path leaves the project."""
    if not raw_path:
        return None
    p = Path(raw_path)
    if not p.is_absolute():
        p = root / p
    try:
        real_root = Path(os.path.realpath(root))
        real = Path(os.path.realpath(p))
        rel = real.relative_to(real_root)
    except ValueError:
        return None
    return normalize(rel.as_posix())
