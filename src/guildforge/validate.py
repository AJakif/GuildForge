"""Team rules. Every command validates the team before using it."""

from __future__ import annotations

from pathlib import PurePosixPath

from .model import (
    AGENT_APPROVALS,
    COMMAND_PERMISSIONS,
    DELIVERABLE_APPROVALS,
    OWNER,
    PERMISSIONS,
    SCOPE_PERMISSIONS,
    Team,
)


def validate(team: Team) -> list[str]:
    """Every rule violation in the team, as readable messages. Empty means valid."""
    errors: list[str] = []
    agents = team.agents

    for dept in team.departments.values():
        members = [a for a in agents.values() if a.department == dept.name]
        if dept.lead not in agents:
            errors.append(f"{dept.source}: lead '{dept.lead}' is not a defined agent")
        elif agents[dept.lead].department != dept.name:
            errors.append(f"{dept.source}: lead '{dept.lead}' belongs to another department")
        if not members:
            errors.append(f"{dept.source}: department '{dept.name}' has no agents")
        if _escapes(dept.output_folder):
            errors.append(f"{dept.source}: output_folder must be a relative path inside the project")

    for a in agents.values():
        src = a.source
        if a.department not in team.departments:
            errors.append(f"{src}: unknown department '{a.department}'")
        if a.reports_to == a.name:
            errors.append(f"{src}: an agent cannot report to itself")
        elif a.reports_to != OWNER and a.reports_to not in agents:
            errors.append(f"{src}: reports_to '{a.reports_to}' is not an agent or 'owner'")
        if a.approval not in AGENT_APPROVALS:
            errors.append(f"{src}: approval must be one of {', '.join(AGENT_APPROVALS)} (got '{a.approval}')")
        if a.reports_to == OWNER and a.approval in ("lead", "both"):
            errors.append(f"{src}: reports to the owner, so approval '{a.approval}' would be self-approval; use 'owner'")
        for p in a.permissions:
            if p not in PERMISSIONS:
                errors.append(f"{src}: unknown permission '{p}' (allowed: {', '.join(PERMISSIONS)})")
        if a.write_scope and not set(a.permissions) & set(SCOPE_PERMISSIONS):
            errors.append(f"{src}: write_scope needs one of {', '.join(SCOPE_PERMISSIONS)}")
        for p in a.write_scope:
            if _escapes(p):
                errors.append(f"{src}: write_scope path '{p}' must be relative and inside the project")
        if a.commands and not set(a.permissions) & set(COMMAND_PERMISSIONS):
            errors.append(f"{src}: commands need one of {', '.join(COMMAND_PERMISSIONS)}")
        if not a.deliverables:
            errors.append(f"{src}: no deliverables")
        if a.deliverables and "write_docs" not in a.permissions:
            errors.append(f"{src}: has deliverables but no 'write_docs' permission")
        seen = set()
        for d in a.deliverables:
            if d.path in seen:
                errors.append(f"{src}: deliverable '{d.path}' listed twice")
            seen.add(d.path)
            if _escapes(d.path):
                errors.append(f"{src}: deliverable '{d.path}' must stay inside the department's output folder")
            if d.approval is not None and d.approval not in DELIVERABLE_APPROVALS:
                errors.append(f"{src}: deliverable '{d.path}' approval must be one of {', '.join(DELIVERABLE_APPROVALS)}")
            if a.reports_to == OWNER and d.approval in ("lead", "both"):
                errors.append(f"{src}: deliverable '{d.path}' approval '{d.approval}' would be self-approval")

    # Lead and reporting-line checks.
    for dept in team.departments.values():
        lead = agents.get(dept.lead)
        if not lead:
            continue
        for a in agents.values():
            if a.department == dept.name and a.name != lead.name and not _reaches_lead(team, a.name, lead.name):
                errors.append(f"{a.source}: members of '{dept.name}' report to its lead '{lead.name}', "
                              "directly or through another member")
    for a in agents.values():
        if _has_cycle(team, a.name):
            errors.append(f"{a.source}: reports_to forms a cycle and never reaches the owner")

    # One responsible agent per deliverable.
    owners: dict[str, str] = {}
    for a in agents.values():
        if a.department not in team.departments:
            continue
        for full, _ in team.deliverable_paths(a):
            if full in owners and owners[full] != a.name:
                errors.append(f"{a.source}: deliverable '{full}' is already owned by '{owners[full]}'")
            owners[full] = a.name
    return errors


def _reaches_lead(team: Team, start: str, lead: str) -> bool:
    """Whether the reporting line from start gets to the lead without leaving the department."""
    department = team.agents[start].department
    seen = {start}
    cur = team.agents[start].reports_to
    while cur != lead:
        agent = team.agents.get(cur)
        if agent is None or agent.department != department or cur in seen:
            return False
        seen.add(cur)
        cur = agent.reports_to
    return True


def _has_cycle(team: Team, start: str) -> bool:
    seen = set()
    cur = start
    while cur != OWNER:
        if cur in seen:
            return True
        seen.add(cur)
        agent = team.agents.get(cur)
        if agent is None:
            return False  # reported separately
        cur = agent.reports_to
    return False


def _escapes(p: str) -> bool:
    pp = PurePosixPath(p.replace("\\", "/"))
    return pp.is_absolute() or ".." in pp.parts or (len(p) > 1 and p[1] == ":")
