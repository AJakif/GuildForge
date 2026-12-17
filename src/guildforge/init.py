"""`guildforge init`: copy the starter studio team into a host project. Never overwrites."""

from __future__ import annotations

import shutil
from importlib import resources
from pathlib import Path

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
    for src in sorted(team_src.rglob("*.md")):
        place(root / "agents" / src.relative_to(team_src), lambda d, s=src: shutil.copyfile(s, d))
    for name in ("agent-template.md", "department-template.md"):
        place(root / ".guildforge" / "templates" / name, lambda d, s=templates / name: shutil.copyfile(s, d))
    place(root / "guildforge.toml", lambda d: d.write_text(CONFIG, encoding="utf-8"))
    for dept_dir in sorted(p for p in team_src.iterdir() if p.is_dir()):
        keep = root / "docs" / dept_dir.name / ".gitkeep"
        place(keep, lambda d: d.write_text("", encoding="utf-8"))
    place(root / "docs" / "context" / ".gitkeep", lambda d: d.write_text("", encoding="utf-8"))
    return created, skipped
