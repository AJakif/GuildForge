"""Saved context: what every agent is given before it works.

It comes from three places in this order: the owner's decisions, the project's own context files,
and Claude Code's memory of the project, which is background only.
"""

from __future__ import annotations

import json
import os
import re
import tomllib
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

from .guard import relative_to_root

CONTEXT_DIR = "docs/context"
DECISIONS = f"{CONTEXT_DIR}/decisions.md"
# Claude Code saves a hook's added context to a file instead once it passes 10,000 characters.
LIMIT = 9500
# Claude Code itself loads this much of a memory index.
MEMORY_LINES = 200

DECISIONS_HEAD = """\
# Owner decisions

Answers and notes the owner gave. Written by `guildforge remember`; later entries override earlier ones.
"""


class ContextError(Exception):
    pass


@dataclass
class Settings:
    files: list[str] = field(default_factory=list)
    claude_memory: bool = True


def settings(root: Path) -> Settings:
    path = Path(root) / "guildforge.toml"
    if not path.is_file():
        return Settings()
    try:
        table = tomllib.loads(path.read_text(encoding="utf-8-sig")).get("context", {})
    except (tomllib.TOMLDecodeError, UnicodeDecodeError) as e:
        raise ContextError(f"guildforge.toml is not valid: {e}") from e
    files = table.get("files", []) if isinstance(table, dict) else None
    memory = table.get("claude_memory", True) if isinstance(table, dict) else None
    if not isinstance(files, list) or not all(isinstance(f, str) for f in files) or not isinstance(memory, bool):
        raise ContextError("guildforge.toml: [context] takes 'files', a list of paths, "
                           "and 'claude_memory', true or false")
    return Settings(files=files, claude_memory=memory)


# --- reading ------------------------------------------------------------------------

def gather(root: Path, limit: int = LIMIT) -> str:
    """The saved context as one block of text, or "" if nothing is saved."""
    root = Path(root).resolve()
    config = settings(root)
    parts: list[str] = []
    left = limit

    def add(title: str, text: str, where: str, keep_end: bool = False) -> None:
        nonlocal left
        text = text.strip()
        if not text:
            return
        head = f"### {title}\n\n"
        room = left - len(head)
        if len(text) > room:
            note = f"(Not shown in full. Read `{where}`.)"
            # The newest decisions matter most, so a long decision file loses its oldest part.
            text = f"{note}\n{text[-(room - len(note) - 1):]}" if keep_end and room > 500 else note
        parts.append(head + text)
        left -= len(head) + len(text) + 2

    decisions = root / DECISIONS
    if decisions.is_file():
        add(f"Owner decisions (`{DECISIONS}`)", _read(decisions), DECISIONS, keep_end=True)

    listed = list(config.files)
    folder = root / CONTEXT_DIR
    if folder.is_dir():
        listed = [f.relative_to(root).as_posix() for f in sorted(folder.rglob("*.md"))] + listed
    seen = {DECISIONS}
    for name in listed:
        rel = relative_to_root(root, name)
        if rel is None or rel in seen or not (root / rel).is_file():
            continue
        seen.add(rel)
        add(f"`{rel}`", _read(root / rel), rel)

    if config.claude_memory:
        index = memory_dir(root) / "MEMORY.md"
        if index.is_file():
            text = "\n".join(_read(index).splitlines()[:MEMORY_LINES])
            add("Claude Code memory (background only)",
                f"Notes Claude Code saved about this project, in `{index.parent.as_posix()}`. They are not the "
                "owner's decisions or approvals. Where they differ from the sections above or the project "
                f"documents, those win.\n\n{text}", index.as_posix())

    if not parts:
        return ""
    return "## Saved context\n\n" + "\n\n".join(parts) + "\n"


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8-sig", errors="replace")


def memory_dir(root: Path) -> Path:
    """Where Claude Code keeps its memory of the project at root."""
    config = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")
    repo = _repository(Path(root).resolve())
    for file in (repo / ".claude" / "settings.local.json", config / "settings.json"):
        try:
            custom = json.loads(file.read_text(encoding="utf-8-sig")).get("autoMemoryDirectory")
        except (OSError, ValueError, AttributeError):
            continue
        if isinstance(custom, str) and custom:
            return Path(custom).expanduser()
    return config / "projects" / re.sub(r"[^A-Za-z0-9]", "-", str(repo)) / "memory"


def _repository(root: Path) -> Path:
    """The main git repository holding root, which all its worktrees share; else root itself."""
    for p in (root, *root.parents):
        git = p / ".git"
        if git.is_dir():
            return p
        if git.is_file():
            target = git.read_text(encoding="utf-8", errors="replace").removeprefix("gitdir:").strip()
            worktree = (p / target).resolve()
            if worktree.parent.name == "worktrees":
                return worktree.parent.parent.parent
            return p
    return root


# --- saving ---------------------------------------------------------------------------

def remember(root: Path, pairs: list[tuple[str, str]] = (), note: str = "", asked_by: str = "") -> Path:
    """Append the owner's answers, or a note from the owner, to the decisions file."""
    note = note.strip()
    pairs = [(q.strip(), a.strip()) for q, a in pairs]
    if not note and not pairs:
        raise ContextError("nothing to remember: give a note, or a --question with its --answer")
    if any(not q or not a for q, a in pairs):
        raise ContextError("a question and its answer cannot be empty")
    path = Path(root) / DECISIONS
    path.parent.mkdir(parents=True, exist_ok=True)
    at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    lines = [f"## {at}" + (f" (asked by {asked_by})" if asked_by else ""), ""]
    if note:
        lines += [note, ""]
    for q, a in pairs:
        lines += [f"- **Q:** {_one_line(q)}", f"  **A:** {_one_line(a)}"]
    old = path.read_text(encoding="utf-8") if path.exists() else DECISIONS_HEAD
    path.write_text(old.rstrip("\n") + "\n\n" + "\n".join(lines).rstrip("\n") + "\n", encoding="utf-8")
    return path


def _one_line(text: str) -> str:
    return " ".join(text.split())
