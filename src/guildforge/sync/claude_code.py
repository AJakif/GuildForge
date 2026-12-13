"""Claude Code target: .claude/agents/<name>.md subagent files.

Format checked against https://code.claude.com/docs/en/sub-agents on 2026-12-12:
YAML frontmatter with `name`, `description`, `tools` (comma-separated) and optional `hooks`,
then the system prompt as the Markdown body.
"""

from __future__ import annotations

from pathlib import Path

import yaml

from ..guard import SHELL_TOOLS, WRITE_TOOLS
from ..model import Team
from ..prompt import build_prompt, description
from ..runner import tools_for
from . import GENERATED

AGENTS_DIR = Path(".claude") / "agents"


# The hook command ends in `|| exit 2` because Claude Code blocks a tool call only on exit
# code 2: without it, a missing or crashing `guildforge` would let the call through.


def render(team: Team, name: str) -> str:
    agent = team.agents[name]
    front = {
        "name": agent.name,
        "description": description(agent),
        "tools": ", ".join(tools_for(agent)),
        "hooks": {
            "PreToolUse": [{
                "matcher": "|".join([*WRITE_TOOLS, *sorted(SHELL_TOOLS)]),
                "hooks": [{"type": "command", "command": f"guildforge guard {agent.name} || exit 2"}],
            }]
        },
    }
    head = yaml.safe_dump(front, sort_keys=False, allow_unicode=True, width=1000)
    return f"---\n{head}---\n<!-- {GENERATED} -->\n\n{build_prompt(team, agent)}"


def sync(root: Path, team: Team) -> list[Path]:
    out_dir = Path(root) / AGENTS_DIR
    out_dir.mkdir(parents=True, exist_ok=True)
    written = []
    for name in team.agents:
        path = out_dir / f"{name}.md"
        path.write_text(render(team, name), encoding="utf-8")
        written.append(path)
    # Remove files we generated earlier for agents that no longer exist.
    for old in out_dir.glob("*.md"):
        if old.stem not in team.agents and GENERATED in old.read_text(encoding="utf-8"):
            old.unlink()
    return written
