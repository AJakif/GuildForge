"""`guildforge init`: copy the starter studio team into a host project. Never overwrites."""

from __future__ import annotations

import shutil
from importlib import resources
from pathlib import Path

from .loader import DEPARTMENT_FILE, LoadError, load_agent, load_department

CONFIG = """\
# GuildForge settings for this project.
[sync]
# Target tools to generate agent configs for. Supported now: "claude-code", "codex", "opencode".
targets = ["claude-code"]

[context]
# Files every agent is given besides docs/context/, such as your decision and session logs.
# files = ["docs/leadership_production/decision-log.md"]
files = []
# Also give agents Claude Code's memory of this project. It can hold personal notes, which an agent
# could copy into a document you commit: set false to keep it out.
claude_memory = true

# Cost and capability tiers used by the starter team's agent definitions.
[models.claude-code]
fast = "haiku"
balanced = "sonnet"
deep = "opus"

[models.codex]
fast = "gpt-6-luna"
balanced = "gpt-6.2-sol"
deep = "gpt-6.3-astra"

# Set these to models from an OpenCode provider configured on your machine.
[models.opencode]
fast = "anthropic/claude-haiku-5-5"
balanced = "anthropic/claude-sonnet-5-5"
deep = "anthropic/claude-opus-5-5"
"""


def _templates() -> Path:
    return Path(str(resources.files("guildforge") / "templates"))


def init(root: Path) -> tuple[list[Path], list[Path]]:
    """Returns (created, skipped) paths."""
    root = Path(root)
    created, skipped = [], []

    def place(dest: Path, write) -> None:
        if dest.exists():
            skipped.append(dest)
            return
        dest.parent.mkdir(parents=True, exist_ok=True)
        write(dest)
        created.append(dest)

    templates = _templates()
    team_src = templates / "studio" / "agents"
    agents_dir = root / "agents"
    existing_agents: dict[str, Path] = {}
    for path in sorted(agents_dir.glob("*/*.md")):
        if path.name != DEPARTMENT_FILE:
            try:
                existing_agents[load_agent(path, root, include_skills=False).name] = path
            except LoadError:
                # Leave an incomplete host definition for 'guildforge check' to report.
                continue

    for dept_dir in sorted(p for p in team_src.iterdir() if p.is_dir()):
        dept_path = agents_dir / dept_dir.name / DEPARTMENT_FILE
        place(dept_path, lambda d: shutil.copyfile(dept_dir / DEPARTMENT_FILE, d))
        dept = load_department(dept_path, root)
        output = root / dept.output_folder
        if Path(dept.output_folder).is_absolute() or not output.resolve().is_relative_to(root.resolve()):
            raise LoadError(f"{dept.source}: output_folder must be a relative path inside the project")
        for src in sorted(dept_dir.glob("*.md")):
            if src.name == DEPARTMENT_FILE:
                continue
            name = load_agent(src, team_src, include_skills=False).name
            if name in existing_agents:
                skipped.append(existing_agents[name])
            else:
                place(dept_path.parent / src.name, lambda d: shutil.copyfile(src, d))
        place(output / ".gitkeep", lambda d: d.write_text("", encoding="utf-8"))
    skills_src = templates / "studio" / "skills"
    for src in sorted(skills_src.rglob("*")):
        if src.is_file():
            place(root / "skills" / src.relative_to(skills_src), lambda d, s=src: shutil.copyfile(s, d))
    for name in ("agent-template.md", "department-template.md"):
        place(root / ".guildforge" / "templates" / name, lambda d, s=templates / name: shutil.copyfile(s, d))
    place(root / "guildforge.toml", lambda d: d.write_text(CONFIG, encoding="utf-8"))
    place(root / "docs" / "context" / ".gitkeep", lambda d: d.write_text("", encoding="utf-8"))
    return created, skipped
