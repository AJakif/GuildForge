from pathlib import Path

import pytest

from guildforge.init import init
from guildforge.loader import load_team


@pytest.fixture
def host(tmp_path: Path) -> Path:
    """A fresh host project with the starter studio team."""
    init(tmp_path)
    return tmp_path


@pytest.fixture
def team(host: Path):
    return load_team(host)


def write_agent(host: Path, dept: str, name: str, front: str, body: str = "## Tasks\n- x\n") -> Path:
    path = host / "agents" / dept / f"{name}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"---\n{front.strip()}\n---\n{body}", encoding="utf-8")
    return path
