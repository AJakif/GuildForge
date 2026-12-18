import json
import tomllib

import pytest
import yaml
from click.testing import CliRunner

from guildforge.approvals import Store
from guildforge.cli import main
from guildforge.codex_hooks import handle
from guildforge.loader import LoadError, load_team, split_frontmatter
from guildforge.runner import run_agent, tools_for
from guildforge.sync import SyncError
from guildforge.sync import claude_code, codex, opencode

AGENT = "qa-tester"
SKILL = "qa-log-summary"


def test_model_selection_and_inheritance(host):
    team = load_team(host)
    agent = team.agents[AGENT]
    summary = agent.skills[SKILL]
    regression = agent.skills["qa-regression-analysis"]
    assert team.model_for(agent, "claude-code") == "sonnet"
    assert team.model_for(agent, "claude-code", summary) == "haiku"
    assert team.model_for(agent, "claude-code", regression) == "opus"
    assert team.model_for(agent, "codex", summary) == "gpt-6-luna"
    assert team.model_for(agent, "opencode", summary) == "anthropic/claude-haiku-5-5"

    config = host / "guildforge.toml"
    config.write_text('[models.claude-code]\nbalanced = "sonnet"\n', encoding="utf-8")
    definition = host / agent.source
    front, body = split_frontmatter(definition.read_text(encoding="utf-8"), agent.source)
    front["models"] = {"codex": "team-default"}
    front["skills"][SKILL]["models"] = {"codex": "summary-model"}
    definition.write_text(f"---\n{yaml.safe_dump(front)}---\n{body}", encoding="utf-8")
    team = load_team(host)
    agent = team.agents[AGENT]
    assert team.model_for(agent, "claude-code", agent.skills[SKILL]) == "sonnet"
    assert team.model_for(agent, "codex") == "team-default"
    assert team.model_for(agent, "codex", agent.skills[SKILL]) == "summary-model"
    assert team.model_for(agent, "opencode", agent.skills[SKILL]) is None


def test_sync_skill_routes_keep_permissions_and_remove_generated_files(host, team):
    agent = team.agents[AGENT]
    name = agent.skills[SKILL].invocation(agent)
    claude_code.sync(host, team)
    codex.sync(host, team)
    opencode.sync(host, team)

    def markdown(path):
        return split_frontmatter((host / path).read_text(encoding="utf-8"), path)

    claude, prompt = markdown(f".claude/agents/{name}.md")
    assert claude["model"] == "haiku"
    assert claude["hooks"] == markdown(f".claude/agents/{AGENT}.md")[0]["hooks"]
    assert "Group repeated failures by test" in prompt
    wrapper, _ = markdown(f".claude/skills/{name}/SKILL.md")
    assert wrapper["agent"] == name and wrapper["context"] == "fork"

    codex_path = host / f".codex/agents/{name}.toml"
    assert tomllib.loads(codex_path.read_text(encoding="utf-8"))["model"] == "gpt-6-luna"
    assert name in (host / f".agents/skills/{name}/SKILL.md").read_text(encoding="utf-8")

    oc, _ = markdown(f".opencode/agents/{name}.md")
    assert oc["model"] == "anthropic/claude-haiku-5-5"
    assert oc["permissions"] == markdown(f".opencode/agents/{AGENT}.md")[0]["permissions"]
    command, _ = markdown(f".opencode/commands/{name}.md")
    assert command["agent"] == name and command["subagent"] is True

    user_file = host / f".agents/skills/{name}/notes.md"
    user_file.write_text("Keep the owner's file.", encoding="utf-8")
    del agent.skills[SKILL]
    claude_code.sync(host, team)
    codex.sync(host, team)
    opencode.sync(host, team)
    assert not codex_path.exists()
    assert not (host / f".agents/skills/{name}/SKILL.md").exists()
    assert not (host / f".claude/skills/{name}/SKILL.md").exists()
    assert not (host / f".opencode/commands/{name}.md").exists()
    assert user_file.is_file()


def test_skill_route_does_not_overwrite_host_file(host, team):
    agent = team.agents[AGENT]
    name = agent.skills[SKILL].invocation(agent)
    path = host / f".claude/skills/{name}/SKILL.md"
    path.parent.mkdir(parents=True)
    path.write_text("Owner's skill", encoding="utf-8")
    with pytest.raises(SyncError, match="host-authored"):
        claude_code.sync(host, team)
    assert path.read_text(encoding="utf-8") == "Owner's skill"
    assert not (host / ".claude/agents").exists()


def test_skill_hooks_use_responsible_agent(host, team):
    agent = team.agents[AGENT]
    name = agent.skills[SKILL].invocation(agent)
    path = team.deliverable_paths(agent)[0][0] + "test.md"
    target = host / path
    target.parent.mkdir(parents=True)
    target.write_text("QA evidence.", encoding="utf-8")
    data = {"cwd": str(host), "agent_type": name, "tool_name": "apply_patch", "agent_id": "skill-run"}

    def patch(relative_path):
        return {"command": f"*** Begin Patch\n*** Add File: {relative_path}\n+x\n*** End Patch"}

    allowed = {**data, "hook_event_name": "PreToolUse", "tool_input": patch(path)}
    assert handle(allowed) is None
    denied = handle({**allowed, "tool_input": patch("src/outside.py")})
    assert denied["hookSpecificOutput"]["permissionDecision"] == "deny"
    handle({**allowed, "hook_event_name": "PostToolUse"})
    assert Store(host).current()[path].agent == AGENT
    unknown = handle({**allowed, "agent_type": name + "-missing"})
    assert unknown["hookSpecificOutput"]["permissionDecision"] == "deny"

    claude_write = {"cwd": str(host), "agent_type": name, "tool_name": "Write",
                    "tool_input": {"file_path": str(target)}}
    cli = CliRunner()
    assert cli.invoke(main, ["guard", AGENT], input=json.dumps(claude_write)).exit_code == 0
    claude_write["tool_input"]["file_path"] = "src/outside.py"
    assert cli.invoke(main, ["guard", AGENT], input=json.dumps(claude_write)).exit_code == 2


def test_run_skill_passes_model_to_sdk(monkeypatch, host, team):
    import anyio

    agent = team.agents[AGENT]
    seen = []

    async def query(*, prompt, options):
        seen.append((prompt, options))
        yield object()

    monkeypatch.setattr("claude_agent_sdk.query", query)
    anyio.run(lambda: run_agent(team, agent, host, "Summarize", skill=agent.skills[SKILL]))
    prompt, options = seen[0]
    assert prompt == "Summarize"
    assert options.model == "haiku"
    assert "Group repeated failures by test" in options.system_prompt
    assert options.tools == tools_for(agent)

    result = CliRunner().invoke(main, ["run", AGENT, "Summarize", "--skill", SKILL, "--root", str(host)])
    assert result.exit_code == 0, result.output
    assert seen[-1][1].model == "haiku"
    result = CliRunner().invoke(main, ["run", AGENT, "Summarize", "--skill", "missing", "--root", str(host)])
    assert result.exit_code == 1 and "has no skill 'missing'" in result.output
    assert len(seen) == 2


def test_invalid_model_and_missing_skill_report_location(host):
    config = host / "guildforge.toml"
    original = config.read_text(encoding="utf-8")
    config.write_text('[models.opencode]\nfast = "missing-provider"\n', encoding="utf-8")
    with pytest.raises(LoadError, match=r"guildforge.toml: 'models.opencode.fast' must use provider/model"):
        load_team(host)
    config.write_text(original, encoding="utf-8")
    (host / f"skills/{SKILL}/SKILL.md").unlink()
    with pytest.raises(LoadError, match=rf"qa-tester.md: could not read skills/{SKILL}/SKILL.md"):
        load_team(host)
