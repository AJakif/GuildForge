"""Load a team from agents/<department>/*.md in a host project."""

from __future__ import annotations

from pathlib import Path

import yaml

from .model import Agent, Deliverable, Department, Team

DEPARTMENT_FILE = "_department.md"


class LoadError(Exception):
    pass


def split_frontmatter(text: str, source: str) -> tuple[dict, str]:
    text = text.lstrip("﻿")
    if not text.startswith("---"):
        raise LoadError(f"{source}: missing YAML frontmatter (the file must start with '---')")
    parts = text.split("\n---", 1)
    if len(parts) != 2:
        raise LoadError(f"{source}: frontmatter is not closed with '---'")
    head = parts[0][3:]
    body = parts[1].split("\n", 1)[1] if "\n" in parts[1] else ""
    try:
        data = yaml.safe_load(head) or {}
    except yaml.YAMLError as e:
        raise LoadError(f"{source}: invalid YAML frontmatter: {e}") from e
    if not isinstance(data, dict):
        raise LoadError(f"{source}: frontmatter must be a mapping")
    return data, body.strip() + "\n"


def _require(data: dict, key: str, source: str):
    if key not in data or data[key] in (None, ""):
        raise LoadError(f"{source}: missing required field '{key}'")
    return data[key]


def _str_list(value, key: str, source: str) -> list[str]:
    if value is None:
        return []
    if not isinstance(value, list) or not all(isinstance(v, str) for v in value):
        raise LoadError(f"{source}: '{key}' must be a list of strings")
    return value


def load_department(path: Path, root: Path) -> Department:
    source = path.relative_to(root).as_posix()
    data, body = split_frontmatter(path.read_text(encoding="utf-8"), source)
    name = _require(data, "name", source)
    return Department(
        name=name,
        purpose=_require(data, "purpose", source),
        output_folder=data.get("output_folder") or f"docs/{name}/",
        lead=_require(data, "lead", source),
        body=body,
        source=source,
    )


def load_agent(path: Path, root: Path) -> Agent:
    source = path.relative_to(root).as_posix()
    data, body = split_frontmatter(path.read_text(encoding="utf-8"), source)
    deliverables = []
    for item in data.get("deliverables") or []:
        if isinstance(item, str):
            deliverables.append(Deliverable(path=item))
        elif isinstance(item, dict) and "path" in item:
            deliverables.append(Deliverable(path=str(item["path"]), approval=item.get("approval")))
        else:
            raise LoadError(f"{source}: each deliverable needs a 'path'")
    return Agent(
        name=_require(data, "name", source),
        department=_require(data, "department", source),
        position=_require(data, "position", source),
        role=_require(data, "role", source),
        reports_to=_require(data, "reports_to", source),
        approval=_require(data, "approval", source),
        permissions=_str_list(data.get("permissions"), "permissions", source),
        deliverables=deliverables,
        write_scope=_str_list(data.get("write_scope"), "write_scope", source),
        commands=_str_list(data.get("commands"), "commands", source),
        body=body,
        source=source,
    )


def load_team(root: Path) -> Team:
    root = Path(root)
    agents_dir = root / "agents"
    if not agents_dir.is_dir():
        raise LoadError(f"no agents/ folder in {root}. Run 'guildforge init' first.")
    departments: dict[str, Department] = {}
    agents: dict[str, Agent] = {}
    for dept_dir in sorted(p for p in agents_dir.iterdir() if p.is_dir()):
        dept_file = dept_dir / DEPARTMENT_FILE
        if not dept_file.exists():
            raise LoadError(f"agents/{dept_dir.name}/ has no {DEPARTMENT_FILE}")
        dept = load_department(dept_file, root)
        if dept.name in departments:
            raise LoadError(f"{dept.source}: duplicate department '{dept.name}'")
        departments[dept.name] = dept
        for agent_file in sorted(dept_dir.glob("*.md")):
            if agent_file.name == DEPARTMENT_FILE:
                continue
            agent = load_agent(agent_file, root)
            if agent.name in agents:
                raise LoadError(f"{agent.source}: duplicate agent name '{agent.name}'")
            agents[agent.name] = agent
    return Team(departments=departments, agents=agents)


def find_root(start: Path | None = None) -> Path:
    """The nearest folder at or above start that has agents/ or guildforge.toml."""
    here = Path(start or Path.cwd()).resolve()
    for p in (here, *here.parents):
        if (p / "guildforge.toml").exists() or (p / "agents").is_dir():
            return p
    return here
