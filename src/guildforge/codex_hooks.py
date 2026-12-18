"""The project-wide Codex hook: each agent's permissions, its approval records, and the owner's decisions.

One handler serves every event. `agent_type` names the subagent making a call; without it, the call is
the main chat's. The owner decides by typing a message such as `approve <path>`: UserPromptSubmit sees
that message before any model does.
"""

from __future__ import annotations

import re
from pathlib import Path

from .approvals import ApprovalError, NoRecord, Store, explain_no_record
from .context import DECISIONS, ContextError, gather, remember
from .guard import check, relative_to_root
from .hooks import guard_session, record, unrecorded_warning
from .loader import LoadError, find_root, load_team
from .model import SKILL_PREFIX

PATCH_TOOL = "apply_patch"
SHELL_TOOL = "Bash"
PATCH_PATH = re.compile(r"^\*\*\* (?:Add File|Update File|Delete File|Move to): (.+)$", re.MULTILINE)


def patched_paths(patch: str) -> list[str]:
    """Every file an apply_patch call adds, changes, deletes or moves to."""
    return [p.strip() for p in PATCH_PATH.findall(patch)]


def handle(data: dict) -> dict | None:
    """The JSON to answer a hook call with, or None to stay out of the way."""
    event = data.get("hook_event_name")
    if event == "PreToolUse":
        return _pre_tool(data)
    if event == "PostToolUse":
        return _post_tool(data)
    if event == "SubagentStart":
        return _subagent_start(data)
    if event == "SubagentStop":
        return _subagent_stop(data)
    if event == "UserPromptSubmit":
        return _owner_message(data)
    return None


def _cwd(data: dict) -> Path:
    return Path(data.get("cwd") or ".")


def _paths(data: dict) -> list[str]:
    # Patch paths are relative to where Codex runs, which is not always the project root.
    patch = (data.get("tool_input") or {}).get("command") or ""
    return [str(_cwd(data) / p) for p in patched_paths(patch)]


def _deny(reason: str) -> dict:
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse",
                                   "permissionDecision": "deny",
                                   "permissionDecisionReason": f"GuildForge: {reason}"}}


def _context(event: str, text: str) -> dict:
    return {"hookSpecificOutput": {"hookEventName": event, "additionalContext": text}}


# --- tool calls -------------------------------------------------------------------------

def _pre_tool(data: dict) -> dict | None:
    tool = data.get("tool_name")
    if tool not in (PATCH_TOOL, SHELL_TOOL):
        return None
    paths = _paths(data) if tool == PATCH_TOOL else []

    # The rules for the whole project come first. Codex hooks cannot ask, so "ask" is a denial too.
    if tool == SHELL_TOOL:
        calls = [{"tool_name": "Bash", "tool_input": data.get("tool_input") or {}}]
    else:
        calls = [{"tool_name": "Write", "tool_input": {"file_path": p}} for p in paths]
    for call in calls:
        verdict = guard_session({**call, "cwd": str(_cwd(data))})
        if verdict:
            decision, reason = verdict
            if decision == "ask":
                reason = ("Only the owner approves, rejects, saves decisions or touches the approval records. "
                          "They can type it in the chat, such as: approve <path>")
            return _deny(reason)

    name = data.get("agent_type")
    if not name:
        return None
    try:
        root = find_root(_cwd(data))
        team = load_team(root)
        agent = team.invoked_agent(name)
        if agent is None:
            if isinstance(name, str) and name.startswith(SKILL_PREFIX):
                return _deny(f"unknown skill route '{name}'. Run 'guildforge sync'.")
            return None  # a built-in agent, or one that is not the team's
        if tool == SHELL_TOOL:
            reason = check(team, agent, root, "Bash", data.get("tool_input") or {})
            return _deny(reason) if reason else None
        if not paths:
            return _deny("could not tell which files this patch changes, so it is not allowed")
        for path in paths:
            reason = check(team, agent, root, "Write", {"file_path": path})
            if reason:
                return _deny(reason)
    except Exception as e:  # Codex lets a call through when its hook crashes, so deny instead
        return _deny(f"could not check {name}'s permissions: {e}")
    return None


def _post_tool(data: dict) -> dict | None:
    name = data.get("agent_type")
    if not name or data.get("tool_name") != PATCH_TOOL:
        return None
    response = str(data.get("tool_response") or "")
    if response.startswith("Exit code:") and not response.startswith("Exit code: 0"):
        return None  # the patch failed, so nothing was written
    root = find_root(_cwd(data))
    team = load_team(root)
    agent = team.invoked_agent(name)
    if agent is None:
        return None
    warnings = []
    for path in _paths(data):
        if not Path(path).is_file():
            continue  # deleted, or the old name of a moved file
        call = {**data, "tool_name": "Write", "tool_input": {"file_path": path}}
        record(team, agent, root, call)
        warning = unrecorded_warning(team, agent, root, call)
        if warning:
            warnings.append(f"GuildForge: {warning}")
    return _context("PostToolUse", "\n".join(warnings)) if warnings else None


# --- subagents --------------------------------------------------------------------------

def _subagent_start(data: dict) -> dict | None:
    root = find_root(_cwd(data))
    if load_team(root).invoked_agent(data.get("agent_type")) is None:
        return None
    saved = gather(root)
    return _context("SubagentStart", saved) if saved else None


def _subagent_stop(data: dict) -> dict | None:
    root = find_root(_cwd(data))
    team = load_team(root)
    agent = team.invoked_agent(data.get("agent_type"))
    if agent is not None:
        record(team, agent, root, data)
    return None


# --- the owner's decisions --------------------------------------------------------------

_FENCE = re.compile(r"\A```[^\n`]*\n(.*?)\n?```\Z", re.DOTALL)
_PATH = r"`?(?P<path>[^\s`:]*[./][^\s`:]*)`?"
APPROVE = re.compile(rf"\Aapprove[ \t]+{_PATH}\Z", re.IGNORECASE)
REJECT = re.compile(rf"\Areject[ \t]+{_PATH}[ \t]*:[ \t]*(?P<reason>\S.*)\Z", re.IGNORECASE | re.DOTALL)
REMEMBER = re.compile(r"\Aremember[ \t]*:\s*(?P<note>\S.*)\Z", re.IGNORECASE | re.DOTALL)


def _owner_message(data: dict) -> dict | None:
    if data.get("agent_id") or data.get("agent_type"):
        return None
    text = (data.get("prompt") or "").strip()
    fenced = _FENCE.match(text)  # a line copied out of a code block arrives fenced
    if fenced:
        text = fenced.group(1).strip()

    approve, reject, note = APPROVE.match(text), REJECT.match(text), REMEMBER.match(text)
    if not (approve or reject or note):
        return None
    root = find_root(_cwd(data))
    try:
        if note:
            remember(root, [], note=note["note"].strip())
            done = f"saved the owner's decision to {DECISIONS}"
        else:
            match = approve or reject
            rel = relative_to_root(root, str(_cwd(data) / match["path"]))
            if rel is None:
                raise ApprovalError(f"{match['path']} is not inside the project")
            reason = reject["reason"].strip() if reject else ""
            r = Store(root).decide(rel, approve=approve is not None, reason=reason)
            done = f"recorded the owner's decision: {r.status} {r.path}"
    except NoRecord as e:
        try:
            done = "nothing was recorded: " + explain_no_record(load_team(root), e.path)
        except LoadError:
            done = f"nothing was recorded: {e}"
    except (ApprovalError, ContextError) as e:
        done = f"nothing was recorded: {e}"
    return _context("UserPromptSubmit",
                    f"GuildForge read the owner's message and {done}\n"
                    "Tell the owner this result. Do not run guildforge approve, reject or remember.")
