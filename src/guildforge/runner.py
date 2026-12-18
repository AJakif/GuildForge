"""Run one agent on Claude through the Claude Agent SDK, with its permissions enforced."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from .approvals import Record, Store
from .context import gather
from .guard import WRITE_TOOLS, check, relative_to_root
from .interview import Question, parse_interview
from .model import COMMAND_PERMISSIONS, WRITE_PERMISSIONS, Agent, Skill, Team
from .prompt import NEEDS_INPUT_MARKER, build_prompt

READ_TOOLS = ["Read", "Glob", "Grep"]


def tools_for(agent: Agent) -> list[str]:
    """Built-in tools the agent may use, mapped from its permissions."""
    tools = list(READ_TOOLS)
    perms = set(agent.permissions)
    if perms & set(WRITE_PERMISSIONS):
        tools += ["Write", "Edit"]
    if "web_research" in perms:
        tools += ["WebSearch", "WebFetch"]
    if perms & set(COMMAND_PERMISSIONS) and agent.commands:
        tools += ["Bash"]
    return tools


@dataclass
class RunResult:
    written: list[str] = field(default_factory=list)
    denied: list[str] = field(default_factory=list)
    records: list[Record] = field(default_factory=list)
    final_text: str = ""
    needs_input: bool = False
    questions: list[Question] = field(default_factory=list)
    error: str | None = None


def record_outcome(team: Team, agent: Agent, root: Path, written: list[str], final_text: str,
                   run: str = "") -> list[Record]:
    """Record approval state for each deliverable the agent wrote."""
    store = Store(root)
    reason = waiting_for(final_text)
    needs_input = reason is not None
    records, seen = [], set()
    for path in written:
        found = team.find_deliverable(path)
        if not found or found[0].name != agent.name:
            continue
        _, d = found
        approval = agent.approval_for(d)
        if path in seen:
            continue
        seen.add(path)
        if approval == "none":
            status = "working"
        elif needs_input:
            status = "needs-input"
        else:
            status = "submitted"
        records.append(store.add(Record(path=path, agent=agent.name, status=status, approval=approval,
                                        by=agent.name, reason=reason if status == "needs-input" else "", run=run)))
    return records


def waiting_for(text: str) -> str | None:
    """What an agent's answer says it is waiting for the owner to provide, or None."""
    questions = parse_interview(text)
    if questions:
        return f"questions for the owner, starting: {questions[0].question}"[:500]
    if NEEDS_INPUT_MARKER in text:
        return text.split(NEEDS_INPUT_MARKER, 1)[1].strip()[:500]
    return None


async def run_agent(team: Team, agent: Agent, root: Path, task: str,
                    on_text: Callable[[str], None] = print,
                    on_event: Callable[[str], None] = print,
                    max_turns: int = 60,
                    tools: list[str] | None = None, *, skill: Skill | None = None) -> RunResult:
    from claude_agent_sdk import (
        AssistantMessage,
        ClaudeAgentOptions,
        HookMatcher,
        ResultMessage,
        TextBlock,
        ToolUseBlock,
        query,
    )

    root = Path(root).resolve()
    result = RunResult()
    saved = gather(root)

    async def pre_tool(input_data, tool_use_id, context):
        reason = check(team, agent, root, input_data["tool_name"], input_data.get("tool_input") or {})
        if reason is None:
            return {}
        result.denied.append(reason)
        on_event(f"  [guard] denied: {reason}")
        return {"hookSpecificOutput": {"hookEventName": "PreToolUse",
                                       "permissionDecision": "deny",
                                       "permissionDecisionReason": reason}}

    async def post_tool(input_data, tool_use_id, context):
        name = input_data["tool_name"]
        if name in WRITE_TOOLS:
            rel = relative_to_root(root, (input_data.get("tool_input") or {}).get(WRITE_TOOLS[name], ""))
            if rel and rel not in result.written:
                result.written.append(rel)
        return {}

    tools = tools_for(agent) if tools is None else tools
    prompt = build_prompt(team, agent) + (skill.instructions() if skill else "")
    options = ClaudeAgentOptions(
        system_prompt=prompt + (f"\n{saved}" if saved else ""),
        model=team.model_for(agent, "claude-code", skill),
        tools=tools,
        allowed_tools=tools,
        permission_mode="dontAsk",
        cwd=str(root),
        setting_sources=[],
        max_turns=max_turns,
        hooks={
            "PreToolUse": [HookMatcher(matcher=None, hooks=[pre_tool])],
            "PostToolUse": [HookMatcher(matcher="|".join(WRITE_TOOLS), hooks=[post_tool])],
        },
    )

    texts: list[str] = []
    async for message in query(prompt=task, options=options):
        if isinstance(message, AssistantMessage):
            for block in message.content:
                if isinstance(block, TextBlock) and block.text.strip():
                    texts.append(block.text)
                    on_text(block.text)
                elif isinstance(block, ToolUseBlock):
                    target = block.input.get("file_path") or block.input.get("pattern") or block.input.get("command") \
                        or block.input.get("query") or block.input.get("url") or ""
                    on_event(f"  [{block.name}] {target}")
        elif isinstance(message, ResultMessage):
            if message.is_error:
                result.error = str(message.result or message.subtype)

    result.final_text = texts[-1] if texts else ""
    result.questions = parse_interview(result.final_text)
    result.needs_input = NEEDS_INPUT_MARKER in "\n".join(texts)
    result.records = record_outcome(team, agent, root, result.written,
                                    "\n".join(texts) if result.needs_input else result.final_text)
    return result
