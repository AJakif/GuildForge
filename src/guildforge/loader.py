"""Load a team from agents/<department>/*.md in a host project."""

from __future__ import annotations

import re
import tomllib
from pathlib import Path

import yaml

from .model import MODEL_TARGETS, MODEL_TIERS, SKILL_PREFIX, Agent, Deliverable, Department, ModelChoice, Skill, Team

DEPARTMENT_FILE = "_department.md"
SKILL_NAME = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")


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


def _mapping(value, key: str, source: str) -> dict:
    if not isinstance(value, dict):
        raise LoadError(f"{source}: '{key}' must be a mapping")
    return value


def _model_id(value, target: str, key: str, source: str) -> str:
    if not isinstance(value, str) or not value or any(c.isspace() or not c.isprintable() for c in value):
        raise LoadError(f"{source}: '{key}' must be a model ID")
    if target == "opencode":
        provider, _, model = value.partition("/")
        if not provider or not model:
            raise LoadError(f"{source}: '{key}' must use provider/model")
    return value


def _model_choice(data: dict, source: str) -> ModelChoice:
    tier = data.get("model_tier")
    if "model_tier" in data and tier not in MODEL_TIERS:
        raise LoadError(f"{source}: 'model_tier' must be one of {', '.join(MODEL_TIERS)}")
    models = {}
    for target, value in _mapping(data.get("models", {}), "models", source).items():
        if target not in MODEL_TARGETS:
            raise LoadError(f"{source}: unknown model target '{target}'")
        models[target] = _model_id(value, target, f"models.{target}", source)
    return ModelChoice(tier=tier, models=models)


def _model_catalog(root: Path) -> dict[str, dict[str, str]]:
    path = root / "guildforge.toml"
    if not path.exists():
        return {}
    try:
        config = tomllib.loads(path.read_text(encoding="utf-8-sig"))
    except (tomllib.TOMLDecodeError, UnicodeDecodeError) as e:
        raise LoadError(f"guildforge.toml is not valid: {e}") from e
    catalog = {}
    for target, tiers in _mapping(config.get("models", {}), "models", path.name).items():
        if target not in MODEL_TARGETS:
            raise LoadError(f"{path.name}: unknown model target '{target}'")
        catalog[target] = {}
        for tier, value in _mapping(tiers, f"models.{target}", path.name).items():
            if tier not in MODEL_TIERS:
                raise LoadError(f"{path.name}: unknown model tier '{tier}' in models.{target}")
            catalog[target][tier] = _model_id(value, target, f"models.{target}.{tier}", path.name)
    return catalog


def _skills(data: dict, source: str, root: Path, agent_name: str) -> dict[str, Skill]:
    declared = _mapping(data.get("skills", {}), "skills", source)
    if declared and (not isinstance(agent_name, str) or not SKILL_NAME.fullmatch(agent_name)):
        raise LoadError(f"{source}: an agent with skills needs a lowercase kebab-case name")
    skills = {}
    for name, settings in declared.items():
        if not isinstance(name, str) or not SKILL_NAME.fullmatch(name):
            raise LoadError(f"{source}: skill names must be lowercase kebab-case (got '{name}')")
        model = _model_choice(_mapping(settings, f"skills.{name}", source), f"{source} (skill '{name}')")
        path = root / "skills" / name / "SKILL.md"
        relative = path.relative_to(root).as_posix()
        try:
            if not path.resolve().is_relative_to(root.resolve()):
                raise LoadError(f"{source}: {relative} must stay inside the project")
            head, body = split_frontmatter(path.read_text(encoding="utf-8-sig"), relative)
        except (OSError, UnicodeError) as e:
            raise LoadError(f"{source}: could not read {relative}: {e}") from e
        description = head.get("description")
        if head.get("name") != name or not isinstance(description, str) or not description.strip():
            raise LoadError(f"{relative}: set name to '{name}' and provide a description")
        skills[name] = Skill(name, relative, description.strip(), body, model)
    return skills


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


def load_agent(path: Path, root: Path, *, include_skills: bool = True) -> Agent:
    source = path.relative_to(root).as_posix()
    data, body = split_frontmatter(path.read_text(encoding="utf-8"), source)
    name = _require(data, "name", source)
    if isinstance(name, str) and name.casefold().startswith(SKILL_PREFIX):
        raise LoadError(f"{source}: agent names cannot start with '{SKILL_PREFIX}'")
    deliverables = []
    for item in data.get("deliverables") or []:
        if isinstance(item, str):
            deliverables.append(Deliverable(path=item))
        elif isinstance(item, dict) and "path" in item:
            deliverables.append(Deliverable(path=str(item["path"]), approval=item.get("approval")))
        else:
            raise LoadError(f"{source}: each deliverable needs a 'path'")
    return Agent(
        name=name,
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
        model=_model_choice(data, source),
        skills=_skills(data, source, root, name) if include_skills else {},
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
    return Team(departments=departments, agents=agents, model_catalog=_model_catalog(root))


def find_root(start: Path | None = None) -> Path:
    """The nearest folder at or above start that has agents/ or guildforge.toml."""
    here = Path(start or Path.cwd()).resolve()
    for p in (here, *here.parents):
        if (p / "guildforge.toml").exists() or (p / "agents").is_dir():
            return p
    return here
