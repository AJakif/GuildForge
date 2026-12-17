import pytest
import yaml
from click.testing import CliRunner

from guildforge.cli import main
from guildforge.runner import tools_for
from guildforge.sync import load_targets
from guildforge.sync.opencode import render, sync


def front_of(text: str) -> dict:
    return yaml.safe_load(text.split("---\n")[1])


def effect(rules: list[dict], action: str, resource: str) -> str | None:
    """Last matching rule wins, as in OpenCode (exact or trailing-* match is enough here)."""
    result = None
    for r in rules:
        if r["action"] != action:
            continue
        pat = r["resource"]
        if pat == "*" or resource == pat or (pat.endswith("*") and resource.startswith(pat[:-1])):
            result = r["effect"]
    return result


def test_render_is_a_subagent_with_the_prompt(team):
    text = render(team, "game-producer")
    front = front_of(text)
    assert front["mode"] == "subagent" and front["description"]
    assert "Do not edit" in text
    assert "name" not in front and "tools" not in front


def test_write_scope_is_enforced_by_permissions(team):
    agent = team.agents["game-producer"]
    rules = front_of(render(team, agent.name))["permissions"]
    own = team.writable_paths(agent)[0]
    assert effect(rules, "edit", own + "x.md") == "allow"
    assert effect(rules, "edit", "src/main.py") == "deny"
    assert effect(rules, "edit", ".guildforge/approvals.jsonl") == "deny"
    assert effect(rules, "edit", "docs/context/decisions.md") == "deny"


def test_commands_and_web_follow_permissions(team):
    for name, agent in team.agents.items():
        rules = front_of(render(team, name))["permissions"]
        assert effect(rules, "shell", "rm -rf x") == "deny"
        for cmd in agent.commands:
            expected = "allow" if "Bash" in tools_for(agent) else "deny"
            assert effect(rules, "shell", f"{cmd} --x") == expected
        allowed_web = "web_research" in agent.permissions
        assert effect(rules, "webfetch", "https://a.example") == ("allow" if allowed_web else "deny")


def test_sync_writes_prunes_and_keeps_owner_files(team, host):
    stale = host / ".opencode/agents/retired.md"
    stale.parent.mkdir(parents=True)
    stale.write_text(render(team, "game-producer"), encoding="utf-8")
    mine = host / ".opencode/agents/hand-written.md"
    mine.write_text("---\ndescription: x\n---\n", encoding="utf-8")
    command = host / ".opencode/commands/forge.md"
    command.parent.mkdir(parents=True)
    command.write_text("my own", encoding="utf-8")
    sync(host, team)
    assert (host / ".opencode/agents/game-director.md").exists()
    assert not stale.exists() and mine.exists()
    assert command.read_text(encoding="utf-8") == "my own"


def test_forge_command_is_written_and_refreshed(team, host):
    sync(host, team)
    text = (host / ".opencode/commands/forge.md").read_text(encoding="utf-8")
    assert "$ARGUMENTS" in text and "no approval records" in text
    assert sync(host, team)  # regenerated files are ours to overwrite


def test_targets(host):
    assert load_targets(host) == ["claude-code"]
    (host / "guildforge.toml").write_text('[sync]\ntargets = ["claude-code", "opencode"]\n', encoding="utf-8")
    assert load_targets(host) == ["claude-code", "opencode"]
    (host / "guildforge.toml").write_text('[sync]\ntargets = ["antigravity"]\n', encoding="utf-8")
    with pytest.raises(ValueError, match="antigravity"):
        load_targets(host)


def test_cli_sync_follows_targets(host):
    CliRunner().invoke(main, ["sync", "--root", str(host)])
    assert not (host / ".opencode").exists()
    (host / "guildforge.toml").write_text('[sync]\ntargets = ["opencode"]\n', encoding="utf-8")
    r = CliRunner().invoke(main, ["sync", "--root", str(host)])
    assert r.exit_code == 0, r.output
    assert (host / ".opencode/agents/game-director.md").exists()
    r = CliRunner().invoke(main, ["sync", "--root", str(host)])
    (host / "guildforge.toml").write_text('[sync]\ntargets = ["x"]\n', encoding="utf-8")
    assert CliRunner().invoke(main, ["sync", "--root", str(host)]).exit_code != 0
