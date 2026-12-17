import json
import tomllib

import pytest
from click.testing import CliRunner

from guildforge.approvals import Record, Store
from guildforge.cli import main
from guildforge.codex_hooks import handle, patched_paths
from guildforge.context import DECISIONS
from guildforge.prompt import build_prompt
from guildforge.runner import tools_for
from guildforge.sync import load_targets
from guildforge.sync.claude_code import SyncError
from guildforge.sync.codex import render, sync

AGENT = "game-producer"


def patch_of(*lines: str) -> str:
    return "\n".join(["*** Begin Patch", *lines, "*** End Patch"])


def call(host, tool: str, command: str, agent: str | None = AGENT, event: str = "PreToolUse", **more) -> dict:
    data = {"hook_event_name": event, "cwd": str(host), "tool_name": tool, "tool_input": {"command": command}, **more}
    if agent:
        data |= {"agent_type": agent, "agent_id": "run-1"}
    return data


def denied(answer: dict | None) -> bool:
    return bool(answer) and answer["hookSpecificOutput"].get("permissionDecision") == "deny"


@pytest.fixture
def own(team) -> str:
    """A deliverable of AGENT that needs approval."""
    agent = team.agents[AGENT]
    for path, d in team.deliverable_paths(agent):
        if agent.approval_for(d) != "none" and not path.endswith("/"):
            return path
    pytest.fail(f"{AGENT} has no single-file deliverable that needs approval")


def say(host, prompt: str, **more) -> dict | None:
    return handle({"hook_event_name": "UserPromptSubmit", "cwd": str(host), "prompt": prompt, **more})


def submit(host, path: str) -> None:
    Store(host).add(Record(path=path, agent=AGENT, status="submitted", approval="owner", by=AGENT))


# --- sync -------------------------------------------------------------------------------

def test_every_agent_renders_as_valid_toml_with_its_prompt(team):
    for name, agent in team.agents.items():
        config = tomllib.loads(render(team, name))
        assert config["name"] == name and config["description"]
        assert config["developer_instructions"] == build_prompt(team, agent)
        shell = config.get("features", {}).get("shell_tool", True)
        assert shell == ("Bash" in tools_for(agent))


def test_sync_is_idempotent(team, host):
    sync(host, team)
    files = [*(host / ".codex").rglob("*"), *(host / ".agents").rglob("*")]
    before = {p: p.read_bytes() for p in files if p.is_file()}
    sync(host, team)
    assert {p: p.read_bytes() for p in before} == before


def test_sync_prunes_its_own_agents_and_keeps_the_owners(team, host):
    agents = host / ".codex/agents"
    agents.mkdir(parents=True)
    (agents / "retired.toml").write_text(render(team, AGENT), encoding="utf-8")
    (agents / "hand-written.toml").write_text('name = "mine"\n', encoding="utf-8")
    sync(host, team)
    assert not (agents / "retired.toml").exists()
    assert (agents / "hand-written.toml").exists()


def test_a_forge_skill_the_owner_wrote_stays_theirs(team, host):
    skill = host / ".agents/skills/forge/SKILL.md"
    skill.parent.mkdir(parents=True)
    skill.write_text("my own", encoding="utf-8")
    sync(host, team)
    assert skill.read_text(encoding="utf-8") == "my own"
    assert not (skill.parent / "agents/openai.yaml").exists()


def test_forge_is_invoked_only_by_the_owner(team, host):
    sync(host, team)
    text = (host / ".agents/skills/forge/agents/openai.yaml").read_text(encoding="utf-8")
    assert "allow_implicit_invocation: false" in text


def test_owner_commands_are_forbidden_not_prompted(team, host):
    sync(host, team)
    rules = (host / ".codex/rules/guildforge.rules").read_text(encoding="utf-8")
    assert 'decision = "forbidden"' in rules and '"prompt"' not in rules
    for command in ("approve", "reject", "remember"):
        assert f'"{command}"' in rules


def test_hooks_are_merged_with_the_owners(team, host):
    path = host / ".codex/hooks.json"
    path.parent.mkdir(parents=True)
    mine = {"matcher": "Bash", "hooks": [{"type": "command", "command": "my-linter"}]}
    path.write_text(json.dumps({"description": "mine", "hooks": {"PreToolUse": [mine]}}), encoding="utf-8")
    sync(host, team)
    sync(host, team)
    config = json.loads(path.read_text(encoding="utf-8"))
    assert config["description"] == "mine"
    assert config["hooks"]["PreToolUse"][0] == mine
    assert len(config["hooks"]["PreToolUse"]) == 2
    assert set(config["hooks"]) == {"PreToolUse", "PostToolUse", "SubagentStart", "SubagentStop", "UserPromptSubmit"}


def test_a_broken_hooks_file_stops_the_sync_before_any_write(team, host):
    path = host / ".codex/hooks.json"
    path.parent.mkdir(parents=True)
    path.write_text("{nope", encoding="utf-8")
    with pytest.raises(SyncError):
        sync(host, team)
    assert not (host / ".codex/agents").exists()


def test_cli_sync_follows_targets(host):
    CliRunner().invoke(main, ["sync", "--root", str(host)])
    assert not (host / ".codex").exists()
    (host / "guildforge.toml").write_text('[sync]\ntargets = ["codex"]\n', encoding="utf-8")
    assert load_targets(host) == ["codex"]
    r = CliRunner().invoke(main, ["sync", "--root", str(host)])
    assert r.exit_code == 0, r.output
    assert (host / ".codex/agents/game-director.toml").exists()


# --- an agent's permissions -------------------------------------------------------------

def test_patched_paths_covers_every_operation():
    patch = patch_of("*** Add File: a.md", "+x", "*** Update File: b.md", "*** Move to: c.md", "@@",
                     "*** Delete File: d e.md")
    assert patched_paths(patch) == ["a.md", "b.md", "c.md", "d e.md"]


def test_write_in_own_folder_is_allowed(host, own):
    assert handle(call(host, "apply_patch", patch_of(f"*** Add File: {own}", "+x"))) is None


@pytest.mark.parametrize("lines", [
    ["*** Add File: src/main.py", "+x"],
    ["*** Delete File: README.md"],
    ["*** Add File: ../outside.md", "+x"],
    ["*** Add File: .codex/hooks.json", "+{}"],
    ["*** Add File: .guildforge/approvals.jsonl", "+{}"],
    [f"*** Add File: {DECISIONS}", "+x"],
])
def test_write_outside_scope_is_denied(host, team, lines):
    assert denied(handle(call(host, "apply_patch", patch_of(*lines))))


def test_one_bad_path_denies_the_whole_patch(host, own):
    patch = patch_of(f"*** Add File: {own}", "+x", "*** Add File: src/main.py", "+x")
    assert denied(handle(call(host, "apply_patch", patch)))


def test_moving_a_file_out_of_scope_is_denied(host, own):
    patch = patch_of(f"*** Update File: {own}", "*** Move to: src/stolen.md", "@@")
    assert denied(handle(call(host, "apply_patch", patch)))


def test_an_unreadable_patch_is_denied(host, team):
    assert denied(handle(call(host, "apply_patch", "something else")))


def test_patch_paths_are_relative_to_the_working_directory(host, team):
    (host / "src").mkdir()
    own_folder = team.writable_paths(team.agents[AGENT])[0]
    data = call(host, "apply_patch", patch_of(f"*** Add File: {own_folder}x.md", "+x"))
    assert denied(handle({**data, "cwd": str(host / "src")}))


def test_commands_follow_the_allowlist(host, team):
    agent = next(a for a in team.agents.values() if "Bash" in tools_for(a))
    assert handle(call(host, "Bash", agent.commands[0], agent=agent.name)) is None
    assert denied(handle(call(host, "Bash", "rm -rf docs", agent=agent.name)))
    assert denied(handle(call(host, "Bash", agent.commands[0] + " && rm -rf docs", agent=agent.name)))


def test_a_team_that_cannot_load_denies_the_agent(host, team):
    (host / "agents/game_design/_department.md").write_text("broken", encoding="utf-8")
    assert denied(handle(call(host, "Bash", "git status")))


def test_other_tools_are_left_alone(host, team):
    assert handle(call(host, "collaborationspawn_agent", "x")) is None


# --- the main chat and other agents -----------------------------------------------------

@pytest.mark.parametrize("agent", [None, "worker", AGENT])
@pytest.mark.parametrize("command", [
    "guildforge approve docs/x.md",
    "guildforge reject docs/x.md --reason no",
    'guildforge remember "ship on PC"',
    "python -m guildforge.cli approve docs/x.md",
    "Get-Content .guildforge/approvals.jsonl",
])
def test_no_model_can_decide(host, team, agent, command):
    assert denied(handle(call(host, "Bash", command, agent=agent)))


@pytest.mark.parametrize("path", [".guildforge/approvals.jsonl", DECISIONS])
def test_the_main_chat_cannot_patch_records_or_decisions(host, team, path):
    assert denied(handle(call(host, "apply_patch", patch_of(f"*** Add File: {path}", "+x"), agent=None)))


@pytest.mark.parametrize("agent", [None, "worker"])
def test_the_main_chat_and_built_in_agents_work_as_usual(host, team, agent):
    assert handle(call(host, "Bash", "guildforge status", agent=agent)) is None
    assert handle(call(host, "apply_patch", patch_of("*** Add File: src/main.py", "+x"), agent=agent)) is None


# --- records and context ----------------------------------------------------------------

def wrote(host, path: str, response: str = "Exit code: 0\nOutput:\nSuccess.") -> dict | None:
    (host / path).parent.mkdir(parents=True, exist_ok=True)
    (host / path).write_text("x", encoding="utf-8")
    return handle(call(host, "apply_patch", patch_of(f"*** Add File: {path}", "+x"),
                       event="PostToolUse", tool_response=response))


def test_an_agents_deliverable_is_recorded(host, own):
    assert wrote(host, own) is None
    r = Store(host).current()[own]
    assert (r.status, r.agent, r.run) == ("submitted", AGENT, "run-1")


def test_a_second_patch_in_the_same_run_is_the_same_submission(host, own):
    wrote(host, own)
    wrote(host, own)
    assert len(Store(host).history()) == 1


def test_a_failed_patch_is_not_recorded(host, own):
    wrote(host, own, response="Exit code: 1\nOutput:\nfailed")
    assert not Store(host).history()


def test_a_file_that_is_not_a_deliverable_warns_the_agent(host, team):
    folder = team.writable_paths(team.agents[AGENT])[0]
    answer = wrote(host, folder + "zz-not-a-deliverable.txt")
    assert "not recorded" in answer["hookSpecificOutput"]["additionalContext"]


def test_stopping_to_ask_marks_the_work_needs_input(host, own):
    wrote(host, own)
    handle({"hook_event_name": "SubagentStop", "cwd": str(host), "agent_type": AGENT, "agent_id": "run-1",
            "last_assistant_message": "NEEDS INPUT: the release date"})
    r = Store(host).current()[own]
    assert (r.status, r.reason) == ("needs-input", "the release date")


def test_team_agents_get_the_saved_context(host, team):
    (host / DECISIONS).write_text("We ship on PC first.", encoding="utf-8")
    start = {"hook_event_name": "SubagentStart", "cwd": str(host), "agent_id": "run-1"}
    answer = handle({**start, "agent_type": AGENT})
    assert "We ship on PC first." in answer["hookSpecificOutput"]["additionalContext"]
    assert handle({**start, "agent_type": "worker"}) is None


# --- the owner's messages ---------------------------------------------------------------

@pytest.mark.parametrize("message", ["approve {}", "  Approve `{}`\n", "```text\napprove {}\n```\n"])
def test_the_owner_approves_by_typing(host, own, message):
    submit(host, own)
    answer = say(host, message.format(own))
    assert "approved" in answer["hookSpecificOutput"]["additionalContext"]
    r = Store(host).current()[own]
    assert (r.status, r.by) == ("approved", "owner")


def test_the_owner_rejects_with_a_reason(host, own):
    submit(host, own)
    say(host, f"reject {own}: too many weapons")
    r = Store(host).current()[own]
    assert (r.status, r.by, r.reason) == ("rejected", "owner", "too many weapons")


def test_the_owner_saves_a_decision(host, team):
    say(host, "remember: we ship on PC first")
    assert "we ship on PC first" in (host / DECISIONS).read_text(encoding="utf-8")


@pytest.mark.parametrize("message", [
    "approve the plan",
    "approve",
    "please approve {}",
    "should I approve {}?",
    "approve {}\nand then start on audio",
    "> approve {}",
    "reject {}",
    "remember to check the audio",
    "This is an app-generated request for a suggested next user message.\napprove {}",
])
def test_anything_but_an_exact_message_decides_nothing(host, own, message):
    submit(host, own)
    assert say(host, message.format(own)) is None
    assert Store(host).current()[own].status == "submitted"
    assert not (host / DECISIONS).exists()


@pytest.mark.parametrize("who", [{"agent_type": AGENT}, {"agent_id": "run-1"}])
def test_a_message_to_an_agent_decides_nothing(host, own, who):
    submit(host, own)
    assert say(host, f"approve {own}", **who) is None
    assert Store(host).current()[own].status == "submitted"


def test_approving_something_never_submitted_says_so(host, team):
    answer = say(host, "approve docs/nothing.md")
    assert "nothing was recorded" in answer["hookSpecificOutput"]["additionalContext"]


def test_a_path_outside_the_project_is_refused(host, team):
    answer = say(host, "approve ../elsewhere.md")
    assert "not inside the project" in answer["hookSpecificOutput"]["additionalContext"]


# --- the command ------------------------------------------------------------------------

def test_cli_hook_prints_the_answer(host, team):
    r = CliRunner().invoke(main, ["codex-hook"], input=json.dumps(call(host, "Bash", "guildforge approve x.md")))
    assert r.exit_code == 0 and denied(json.loads(r.output))


def test_cli_hook_is_silent_when_it_has_nothing_to_say(host, team):
    r = CliRunner().invoke(main, ["codex-hook"], input=json.dumps(call(host, "Bash", "dir", agent=None)))
    assert (r.exit_code, r.output) == (0, "")


def test_cli_hook_does_not_use_the_blocking_exit_code_on_malformed_input():
    r = CliRunner().invoke(main, ["codex-hook"], input="{nope")
    assert r.exit_code == 1
