"""Codex target: .codex/agents/<name>.toml, project hooks and rules, and a $forge skill.

Format checked against the Codex docs (subagents, hooks, rules, skills) on 2026-12-17, and the hook
payloads against Codex Desktop 0.178 on Windows: a subagent's PreToolUse and PostToolUse carry its
`agent_type`, so one project-wide hook can apply each agent's permissions.

A rule with `decision = "prompt"` is not an owner confirmation in Codex: its auto-reviewer, a model,
can answer the prompt. That is why the rules here forbid the owner's commands outright, and the owner
decides by typing in the chat instead (see codex_hooks.py).
"""

from __future__ import annotations

import json
from pathlib import Path

import yaml

from ..model import SKILL_PREFIX, Agent, Skill, Team
from ..prompt import build_prompt, description
from . import GENERATED, SyncError, skill_routes, write_skill_files

AGENTS_DIR = Path(".codex") / "agents"
HOOKS = Path(".codex") / "hooks.json"
RULES = Path(".codex") / "rules" / "guildforge.rules"
SKILL_DIR = Path(".agents") / "skills" / "forge"

# No fallback to a failing exit code: the same hook serves the main chat, so failing closed would block
# every edit and command for anyone without `guildforge` on the PATH. The handler itself denies an
# agent's call when it runs and cannot decide.
HOOK_COMMAND = "guildforge codex-hook"
EVENTS = ("PreToolUse", "PostToolUse", "SubagentStart", "SubagentStop", "UserPromptSubmit")


def _toml_string(value: str) -> str:
    # A JSON string is a valid TOML basic string, except that TOML also wants DEL escaped.
    return json.dumps(value, ensure_ascii=False).replace("\x7f", "\\u007f")


def render(team: Team, name: str, skill: Skill | None = None) -> str:
    from ..runner import tools_for  # imported late: runner pulls in the Agent SDK

    agent = team.agents[name]
    prompt = build_prompt(team, agent) + (skill.instructions() if skill else "")
    lines = [
        f"# {GENERATED}",
        f"name = {_toml_string(skill.invocation(agent) if skill else agent.name)}",
        f"description = {_toml_string(skill.description if skill else description(agent))}",
        f"developer_instructions = {_toml_string(prompt)}",
    ]
    model = team.model_for(agent, "codex", skill)
    if model:
        lines.append(f"model = {_toml_string(model)}")
    if "Bash" not in tools_for(agent):
        lines += ["", "[features]", "shell_tool = false"]
    return "\n".join(lines) + "\n"


def _skill_entry(agent: Agent, skill: Skill) -> str:
    name = skill.invocation(agent)
    front = yaml.safe_dump({"name": name, "description": skill.description}, sort_keys=False, allow_unicode=True)
    return (f"---\n{front}---\n<!-- {GENERATED} -->\n\n"
            f"Delegate the owner's task to the custom agent `{name}` using that exact agent type. "
            "Pass along the task and any file references. Wait for its result and report it to the owner.\n")


def render_hooks(path: Path) -> str:
    """The host's hooks.json with our hooks in place, keeping everything else."""
    config, kept = {}, {event: [] for event in EVENTS}
    if path.exists():
        try:
            config = json.loads(path.read_text(encoding="utf-8-sig"))
            for event in EVENTS:
                for entry in config.get("hooks", {}).get(event, []):
                    others = [h for h in entry.get("hooks", []) if h.get("command") != HOOK_COMMAND]
                    if others or not entry.get("hooks"):
                        kept[event].append({**entry, "hooks": others} if "hooks" in entry else entry)
        except (ValueError, AttributeError, TypeError) as e:
            raise SyncError(f"{path} is not a hooks file GuildForge can add to ({e}). "
                            "Fix it and run 'guildforge sync' again. Nothing was written.") from e
    for event in EVENTS:
        ours = {"hooks": [{"type": "command", "command": HOOK_COMMAND, "timeout": 60}]}
        config.setdefault("hooks", {})[event] = [*kept[event], ours]
    return json.dumps(config, indent=2, ensure_ascii=False) + "\n"


RULES_FILE = f"""\
# {GENERATED}
# Only the human owner approves, rejects or saves decisions. In Codex they type it in the chat,
# or run the command in their own terminal.
prefix_rule(
    pattern = [["guildforge", "guildforge.exe"], ["approve", "reject", "remember"]],
    decision = "forbidden",
    justification = "Only the owner decides. Ask them to type the decision in the chat, such as: approve <path>",
)
"""

OPENAI_YAML = f"""\
# {GENERATED}
policy:
  allow_implicit_invocation: false
"""

FORGE_SKILL = f"""\
---
name: forge
description: Put the GuildForge studio team to work on what you ask, and bring its decisions back to you.
---
<!-- {GENERATED} -->

You are the **Orchestrator** of this project's GuildForge studio team. The human owner invoked this skill; what they want is in their message. If they asked for nothing yet, run `guildforge status`, say what is waiting and ask what they want.

## Interviews
The owner wants to be grilled, not guessed at. Ask in the chat, then end your turn and wait for the answer.
- **Bigger request** (a new deliverable, a major rewrite, or work for more than one agent): before delegating, interview the owner about scope and approach. **Small request:** ask only if a decision is open and the saved context does not answer it. "grill me" forces an interview; "no questions" skips it.
- Each question has 3 to 4 numbered options. Put the one you recommend first and mark it "(Recommended)". The owner may pick another or type their own answer. At most 4 questions at a time.
- An agent that ends with `INTERVIEW:` and a JSON array is asking the owner. Ask those questions as written, its first option marked "(Recommended)".
- Then run the agent again with the same task, the answers and how many rounds it has used. Three rounds at most; after that, tell the owner what is still open.
- You cannot save answers. After the owner answers, give them a line they can send to save it for every agent, in their own words: `remember: <the decision>`. Carry on without waiting for that.
- Never answer for the owner.

## Work
1. Run `guildforge status`, read `docs/context/` and read the documents the request depends on, including the backlog if there is one. The team is listed in `AGENTS.md`.
2. Give each piece of work to the agent responsible for that deliverable, by spawning the custom agent with that exact name, and wait for it. Tell it what is wanted, which files to read and any rejection reason. Run independent pieces in parallel and dependent ones in order.
3. Never write or edit a deliverable yourself, and never give one to a built-in agent: only its responsible agent writes it. Never write under `.guildforge/` or to `docs/context/decisions.md`.
4. After the agents finish, run `guildforge status`. For each deliverable waiting for review, run `guildforge review <path>` from the project root. It runs on Claude, needs network access and can take several minutes. Do not review it yourself.
5. Send rejected work back to its author with the reason. After two rejections of the same deliverable, stop and tell the owner.
6. For `needs-input`, ask the owner for what is missing.
7. Finish with a short report: what was produced, and what now waits for the owner, with each path, its author and the reviewer's verdict.

## Decisions
- Only the owner approves or rejects. Never run `guildforge approve`, `guildforge reject` or `guildforge remember`, or reach the records another way: it is blocked.
- For each deliverable waiting for the owner, give them the lines to send, each as a message of its own: `approve <path>` or `reject <path>: <reason>`.
- When they send one, GuildForge records it before you see it and tells you the result. Report that result; there is nothing for you to run.
- If `guildforge` is not found, stop and tell the owner to put it on the PATH.
"""


def _write_if_ours(path: Path, text: str, written: list[Path]) -> None:
    # A file the owner wrote at this path stays theirs.
    if path.exists() and GENERATED not in path.read_text(encoding="utf-8"):
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    written.append(path)


def sync(root: Path, team: Team) -> list[Path]:
    root = Path(root)
    hooks_path = root / HOOKS
    hooks = render_hooks(hooks_path)  # first, so a broken file stops the sync before any write
    out_dir = root / AGENTS_DIR
    skill_dir = root / SKILL_DIR.parent
    files = {}
    for agent in team.agents.values():
        for skill in agent.skills.values():
            invocation = skill.invocation(agent)
            files[out_dir / f"{invocation}.toml"] = render(team, agent.name, skill)
            files[skill_dir / invocation / "SKILL.md"] = _skill_entry(agent, skill)
            files[skill_dir / invocation / "agents" / "openai.yaml"] = OPENAI_YAML
    stale_skills = [*skill_dir.glob(f"{SKILL_PREFIX}*/SKILL.md"),
                    *skill_dir.glob(f"{SKILL_PREFIX}*/agents/openai.yaml")]
    written = write_skill_files(files, stale_skills)
    out_dir.mkdir(parents=True, exist_ok=True)
    for name in team.agents:
        _write_if_ours(out_dir / f"{name}.toml", render(team, name), written)
    for old in out_dir.glob("*.toml"):
        if old not in files and old.stem not in team.agents and GENERATED in old.read_text(encoding="utf-8"):
            old.unlink()
    _write_if_ours(root / RULES, RULES_FILE, written)
    skill = root / SKILL_DIR / "SKILL.md"
    if not skill.exists() or GENERATED in skill.read_text(encoding="utf-8"):
        _write_if_ours(skill, FORGE_SKILL + skill_routes(team), written)
        _write_if_ours(root / SKILL_DIR / "agents" / "openai.yaml", OPENAI_YAML, written)
    if not hooks_path.exists() or hooks_path.read_text(encoding="utf-8") != hooks:
        hooks_path.write_text(hooks, encoding="utf-8")
        written.append(hooks_path)
    return written
