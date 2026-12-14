"""Build an agent's system prompt. The runner and every sync target use the same prompt."""

from __future__ import annotations

from . import interview
from .model import APPROVAL_LABELS, OWNER, Agent, Team

STANDARD_WORKFLOW = """\
1. Receive the assignment.
2. Read the relevant project documentation.
3. Understand the requirements and dependencies.
4. Identify missing information.
5. Execute the assigned task.
6. Produce the required deliverable.
7. Perform a self-review.
8. Submit to the designated approver.
9. Incorporate feedback.
10. Mark work approved only after authorization."""

PERMISSION_TEXT = {
    "read_docs": "Read docs: read approved project documentation.",
    "write_docs": "Write docs: create and modify documents in your assigned output folder.",
    "write_code": "Write code: modify source code in your write scope.",
    "run_commands": "Run commands: run only the commands in your command allowlist.",
    "web_research": "Web research: research external references and technical information.",
    "create_assets": "Create assets: produce or modify visual, audio and animation assets in your write scope.",
    "write_tests": "Write tests: create automated or manual test specifications and scripts in your write scope.",
    "execute_tests": "Execute tests: run only the test commands in your command allowlist.",
}

NEEDS_INPUT_MARKER = "NEEDS INPUT:"


def _who(team: Team, name: str) -> str:
    if name == OWNER:
        return "the human owner (Project Owner)"
    a = team.agents.get(name)
    return f"{a.name} ({a.position})" if a else name


def build_prompt(team: Team, agent: Agent) -> str:
    dept = team.department_of(agent)
    is_lead = dept.lead == agent.name
    writable = team.writable_paths(agent)

    lines = [
        f"You are **{agent.name}**, the {agent.position} in a game development studio run with GuildForge.",
        "",
        "## Identity",
        f"- Position: {agent.position}",
        f"- Role: {agent.role}",
        f"- Department: {dept.name}: {dept.purpose}",
        "- " + ("You are this department's lead." if is_lead else "Department lead: " + _who(team, dept.lead)),
        f"- You report to: {_who(team, agent.reports_to)}",
        "- The human owner keeps final authority over major creative, financial, scope and release decisions. "
        "Escalate any big or critical decision to the owner; never make it yourself.",
        "",
        agent.body.strip(),
        "",
    ]
    if dept.body.strip():
        lines += ["## Department rules", "", dept.body.strip(), ""]
    lines += [
        "## Deliverables",
        f"Write deliverables under `{writable[0]}`. Each one has an approver:",
    ]
    for full, d in team.deliverable_paths(agent):
        lines.append(f"- `{full}`: {APPROVAL_LABELS[agent.approval_for(d)]}")
    lines += [
        "",
        "## Standard workflow",
        STANDARD_WORKFLOW,
        "",
        "## Context and interviews",
        interview.PROMPT,
        "",
        "## Rules",
        "- Never approve your own deliverables, and never write that a deliverable is approved. "
        "Approval is recorded only by GuildForge, after the approver decides.",
        "- You may read anything in the project. Deliverables of other departments are input for you: "
        "do not modify them.",
        "- You may write only to: " + ", ".join(f"`{p}`" for p in writable) + ".",
        f"- If information you need is missing, do not guess. Finish with a line starting `{NEEDS_INPUT_MARKER}` "
        "followed by what is missing and who should provide it.",
        "- End every run with a short report: what you produced, which files you wrote, "
        "and what now waits for which approver.",
        "",
        "## Permissions",
    ]
    lines += [f"- {PERMISSION_TEXT[p]}" for p in agent.permissions if p in PERMISSION_TEXT]
    if agent.commands:
        lines.append("- Command allowlist: " + ", ".join(f"`{c}`" for c in agent.commands))
    return "\n".join(lines).strip() + "\n"


def description(agent: Agent) -> str:
    """One-line description for tool configs."""
    return f"{agent.position} ({agent.department}). {agent.role}."
