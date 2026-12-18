"""OpenCode target: .opencode/agents/<name>.md subagents and a /forge command.

Format checked against https://opencode.ai/docs/agents/, /permissions/, /plugins/ and /commands/ on
2026-12-15 (the V2 schema): YAML frontmatter with `description`, `mode` and `permissions`, an ordered
list of {action, resource, effect} rules where the last matching rule wins. The system prompt is the
Markdown body. Commands live in `.opencode/commands/<name>.md`.

What OpenCode enforces and what it only states: see guide/how-it-works.md. The docs read on that date
do not say how a plugin hook can block a tool call or which agent made it, so this target has no
guard or record hooks. Write scope, commands and web access are enforced by `permissions`; shell
chaining and approval records are not.
"""

from __future__ import annotations

from pathlib import Path

import yaml

from ..guard import RESERVED
from ..model import SKILL_PREFIX, Agent, Skill, Team
from ..prompt import build_prompt, description
from . import GENERATED, skill_routes, write_skill_files

AGENTS_DIR = Path(".opencode") / "agents"
COMMAND = Path(".opencode") / "commands" / "forge.md"


def _rule(action: str, resource: str, effect: str) -> dict:
    return {"action": action, "resource": resource, "effect": effect}


def permissions_for(team: Team, agent: Agent) -> list[dict]:
    """Rules, broad first: the last matching rule wins in OpenCode."""
    rules = [_rule("edit", "*", "deny")]
    for path in team.writable_paths(agent):
        rules.append(_rule("edit", path + "*" if path.endswith("/") else path, "allow"))
    # Records stay the engine's, whatever the write scope says.
    rules += [_rule("edit", r + "*" if r.endswith("/") else r, "deny") for r in RESERVED]
    rules.append(_rule("shell", "*", "deny"))
    from ..runner import tools_for  # imported late: runner pulls in the Agent SDK
    tools = tools_for(agent)
    if "Bash" in tools:
        rules += [_rule("shell", f"{cmd} *", "allow") for cmd in agent.commands]
    rules.append(_rule("webfetch", "*", "allow" if "WebFetch" in tools else "deny"))
    return rules


def render(team: Team, name: str, skill: Skill | None = None) -> str:
    agent = team.agents[name]
    front = {
        "description": skill.description if skill else description(agent),
        "mode": "subagent",
        "permissions": permissions_for(team, agent),
    }
    model = team.model_for(agent, "opencode", skill)
    if model:
        front["model"] = model
    head = yaml.safe_dump(front, sort_keys=False, allow_unicode=True, width=1000)
    prompt = build_prompt(team, agent) + (skill.instructions() if skill else "")
    return f"---\n{head}---\n<!-- {GENERATED} -->\n\n{prompt}"


def _skill_entry(agent: Agent, skill: Skill) -> str:
    front = yaml.safe_dump({
        "description": skill.description,
        "agent": skill.invocation(agent),
        "subagent": True,
    }, sort_keys=False, allow_unicode=True)
    return f"---\n{front}---\n<!-- {GENERATED} -->\n\nTask from the owner:\n\n$ARGUMENTS\n"


FORGE_COMMAND = f"""\
---
description: Put the GuildForge studio team to work on what you ask.
---
<!-- {GENERATED} -->

You are the **Orchestrator** of this project's GuildForge studio team. The human owner, who typed this, asks:

$ARGUMENTS

If that is empty, say what the team can do and ask what they want. The team is listed in `AGENTS.md`.

## Work
1. Read `docs/context/` and the documents the request depends on.
2. Give each piece of work to the agent responsible for that deliverable, as a subagent. Tell it what is wanted and which files to read. Run independent pieces in parallel.
3. Never write or edit a deliverable yourself, and never write under `.guildforge/` or to `docs/context/decisions.md`.
4. Finish with a short report: what was produced, with each path and its author.

## Limits in OpenCode
- Work done here creates **no approval records**. Tell the owner that approving or reviewing it needs `guildforge run`, or Claude Code with `/forge`.
- Never run `guildforge approve` or `guildforge reject`. Only the owner decides.
"""


def sync(root: Path, team: Team) -> list[Path]:
    root = Path(root)
    out_dir = root / AGENTS_DIR
    command_dir = root / COMMAND.parent
    files = {}
    for agent in team.agents.values():
        for skill in agent.skills.values():
            invocation = skill.invocation(agent)
            files[out_dir / f"{invocation}.md"] = render(team, agent.name, skill)
            files[command_dir / f"{invocation}.md"] = _skill_entry(agent, skill)
    written = write_skill_files(files, list(command_dir.glob(f"{SKILL_PREFIX}*.md")))
    out_dir.mkdir(parents=True, exist_ok=True)
    for name in team.agents:
        path = out_dir / f"{name}.md"
        path.write_text(render(team, name), encoding="utf-8")
        written.append(path)
    for old in out_dir.glob("*.md"):
        if old not in files and old.stem not in team.agents and GENERATED in old.read_text(encoding="utf-8"):
            old.unlink()
    command = root / COMMAND
    # A `forge` command the owner wrote stays theirs.
    if not command.exists() or GENERATED in command.read_text(encoding="utf-8"):
        command.parent.mkdir(parents=True, exist_ok=True)
        command.write_text(FORGE_COMMAND + skill_routes(team), encoding="utf-8")
        written.append(command)
    return written
