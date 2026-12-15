import tomllib
from pathlib import Path

import guildforge


def test_version_matches_pyproject():
    pyproject = Path(__file__).parent.parent / "pyproject.toml"
    data = tomllib.loads(pyproject.read_text(encoding="utf-8"))
    assert guildforge.__version__ == data["project"]["version"]
