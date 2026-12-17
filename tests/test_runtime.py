import json
import os
import subprocess
import sys

import pytest
import yaml
from click.testing import CliRunner

from guildforge.approvals import ApprovalError, Record, Store
from guildforge.cli import main
from guildforge.guard import check
from guildforge.hooks import guard_session
from guildforge.init import init
from guildforge.prompt import NEEDS_INPUT_MARKER, build_prompt
from guildforge.review import parse_decision
from guildforge.runner import RunResult, record_outcome, tools_for
from guildforge.sync import BEGIN, END, write_agents_md
from guildforge.sync.claude_code import render, sync


# --- guard -----------------------------------------------------------------

def test_guard_allows_own_folder(team, host):
    gp = team.agents["game-producer"]
    assert check(team, gp, host, "Write", {"file_path": str(host / "docs/leadership_production/project-plan.md")}) is None
    assert check(team, gp, host, "Edit", {"file_path": "docs/leadership_production/sprint-plans/s1.md"}) is None


@pytest.mark.parametrize("path", [
    "src/x.py",
    "docs/design/gdd.md",
    "agents/leadership_production/game-producer.md",
    ".guildforge/approvals.jsonl",
    "../outside.md",
    "docs/leadership_production/../../src/x.py",
])
def test_guard_denies_outside_scope(team, host, path):
    gp = team.agents["game-producer"]
    assert check(team, gp, host, "Write", {"file_path": path}) is not None


def test_guard_reads_are_free(team, host):
    gp = team.agents["game-producer"]
    assert check(team, gp, host, "Read", {"file_path": str(host / "src/anything.py")}) is None


def test_guard_commands(team, host):
    gp = team.agents["game-producer"]
    assert "no permission" in check(team, gp, host, "Bash", {"command": "ls"})
    gp.commands = ["npm test"]
    assert check(team, gp, host, "Bash", {"command": "npm test -- --watch=false"}) is None
    assert check(team, gp, host, "Bash", {"command": "npm test; rm -rf /"}) is not None
    assert check(team, gp, host, "Bash", {"command": "npm install"}) is not None


def test_guard_write_scope(team, host):
    gp = team.agents["game-producer"]
    gp.write_scope = ["src/"]
    assert check(team, gp, host, "Write", {"file_path": "src/x.py"}) is None


# --- tools and prompt -----------------------------------------------------------

def test_tools_follow_permissions(team):
    assert tools_for(team.agents["game-producer"]) == ["Read", "Glob", "Grep", "Write", "Edit", "WebSearch", "WebFetch"]


def test_prompt_contents(team):
    p = build_prompt(team, team.agents["game-producer"])
    for text in ["Game Producer / Project Manager", "You report to: game-director (Game Director)",
                 "Receive the assignment.", "Mark work approved only after authorization.",
                 "`docs/leadership_production/project-roadmap.md`: Pause for the owner",
                 "`docs/leadership_production/development-backlog.md`: Working document",
                 "Never approve your own deliverables", NEEDS_INPUT_MARKER,
                 "Convert the approved MVP into an executable development roadmap."]:
        assert text in p, text
    assert "You are this department's lead." in build_prompt(team, team.agents["game-director"])


# --- sync ------------------------------------------------------------------------

def test_claude_code_render(team):
    text = render(team, "game-producer")
    front = yaml.safe_load(text.split("---\n")[1])
    assert front["name"] == "game-producer"
    assert front["tools"] == "Read, Glob, Grep, Write, Edit, WebSearch, WebFetch"
    hook = front["hooks"]["PreToolUse"][0]
    assert "Write" in hook["matcher"] and "Bash" in hook["matcher"]
    assert hook["hooks"][0]["command"] == "guildforge guard game-producer || exit 2"
    assert "Do not edit" in text


def test_sync_writes_and_prunes(team, host):
    stale = host / ".claude/agents/retired.md"
    stale.parent.mkdir(parents=True)
    stale.write_text(render(team, "game-producer").replace("game-producer", "retired"), encoding="utf-8")
    mine = host / ".claude/agents/hand-written.md"
    mine.write_text("---\nname: hand-written\n---\n", encoding="utf-8")
    sync(host, team)
    assert (host / ".claude/agents/game-director.md").exists()
    assert not stale.exists()
    assert mine.exists()


def test_agents_md_block_is_replaced(team, host):
    (host / "AGENTS.md").write_text("# My game\n\nKeep me.\n", encoding="utf-8")
    write_agents_md(host, team)
    write_agents_md(host, team)
    text = (host / "AGENTS.md").read_text(encoding="utf-8")
    assert text.count(BEGIN) == 1 and text.count(END) == 1
    assert "Keep me." in text and "`game-director` (lead)" in text


# --- approvals ----------------------------------------------------------------

def test_record_outcome_and_decisions(team, host):
    gp = team.agents["game-producer"]
    written = ["docs/leadership_production/project-roadmap.md",
               "docs/leadership_production/development-backlog.md",
               "docs/leadership_production/notes.md"]
    records = {r.path: r for r in record_outcome(team, gp, host, written, "Done.")}
    assert records[written[0]].status == "submitted"
    assert records[written[1]].status == "working"
    assert written[2] not in records

    store = Store(host)
    with pytest.raises(ApprovalError, match="working document"):
        store.decide(written[1], approve=True)
    with pytest.raises(ApprovalError, match="reason"):
        store.decide(written[0], approve=False)
    with pytest.raises(ApprovalError, match="own deliverables"):
        store.decide(written[0], approve=True, by="game-producer")
    assert store.decide(written[0], approve=True).status == "approved"
    assert store.current()[written[0]].by == "owner"
    assert len(store.history()) == 3


def test_needs_input(team, host):
    gp = team.agents["game-producer"]
    recs = record_outcome(team, gp, host, ["docs/leadership_production/project-plan.md",
                                           "docs/leadership_production/project-status.md"],
                          f"Draft written.\n{NEEDS_INPUT_MARKER} team size, from the owner")
    assert recs[0].status == "needs-input"
    assert "team size" in recs[0].reason
    assert recs[1].status == "working" and recs[1].reason == ""


# --- review --------------------------------------------------------------------

def _submit(team, host, name, path):
    record_outcome(team, team.agents[name], host, [path], "Done.")
    return Store(host)


def test_lead_approval_is_final(team, host):
    path = "docs/03-narrative/dialogues/intro.md"
    store = _submit(team, host, "game-writer", path)
    assert store.review(path, "narrative-designer", True, "fine").status == "approved"
    with pytest.raises(ApprovalError, match="not waiting for a review"):
        store.review(path, "narrative-designer", True)


def test_both_needs_the_owner_after_review(team, host):
    path = "docs/game_design/core-gameplay.md"
    store = _submit(team, host, "gameplay-designer", path)
    r = store.review(path, "lead-game-designer", True, "fine")
    assert (r.status, r.by) == ("submitted", "lead-game-designer")
    with pytest.raises(ApprovalError, match="already reviewed"):
        store.review(path, "lead-game-designer", True)
    assert store.decide(path, approve=True).status == "approved"


def test_review_rejects_and_refuses(team, host):
    path = "docs/game_design/core-gameplay.md"
    store = _submit(team, host, "gameplay-designer", path)
    with pytest.raises(ApprovalError, match="own deliverables"):
        store.review(path, "gameplay-designer", True)
    assert store.review(path, "lead-game-designer", False, "no win state").status == "rejected"
    owner_only = "docs/game_design/gameplay-overview.md"
    _submit(team, host, "lead-game-designer", owner_only)
    with pytest.raises(ApprovalError, match="only 'lead' and 'both'"):
        store.review(owner_only, "game-producer", True)


@pytest.mark.parametrize("text, expected", [
    ("Looks good.\nDECISION: approve - complete", (True, "complete")),
    ("**DECISION: reject - no win state**\n", (False, "no win state")),
    ("DECISION: approve", (True, "")),
    ("DECISION: reject", None),
    ("DECISION: approve - ok\nOn reflection, I am not sure.", None),
    ("I would approve this.", None),
    ("", None),
])
def test_parse_decision(text, expected):
    assert parse_decision(text) == expected


def test_review_command_is_read_only(team, host, monkeypatch):
    path = "docs/03-narrative/dialogues/intro.md"
    _submit(team, host, "game-writer", path)
    (host / path).parent.mkdir(parents=True, exist_ok=True)
    (host / path).write_text("Hello.", encoding="utf-8")
    seen = {}

    async def fake_run(team, agent, root, task, **kwargs):
        seen.update(agent=agent.name, tools=kwargs["tools"])
        return RunResult(final_text="DECISION: approve - fine")

    monkeypatch.setattr("guildforge.runner.run_agent", fake_run)
    out = CliRunner().invoke(main, ["review", str(host / path), "--root", str(host)])
    assert out.exit_code == 0, out.output
    assert seen == {"agent": "narrative-designer", "tools": ["Read", "Glob", "Grep"]}
    assert Store(host).current()[path].status == "approved"


# --- init and the guard command ------------------------------------------------------

def test_init_never_overwrites(tmp_path):
    created, _ = init(tmp_path)
    assert (tmp_path / "guildforge.toml").exists()
    target = tmp_path / "agents/leadership_production/game-producer.md"
    target.write_text("mine", encoding="utf-8")
    created2, skipped = init(tmp_path)
    assert created2 == [] and target in skipped
    assert target.read_text(encoding="utf-8") == "mine"


def _guard(host, agent, payload):
    payload = {"cwd": str(host), **payload}
    return subprocess.run([sys.executable, "-m", "guildforge.cli", "guard", agent],
                          input=json.dumps(payload), capture_output=True, text=True)


def test_guard_command_exit_codes(host):
    ok = _guard(host, "game-producer", {"tool_name": "Write",
                                        "tool_input": {"file_path": str(host / "docs/leadership_production/x.md")}})
    assert ok.returncode == 0
    denied = _guard(host, "game-producer", {"tool_name": "Write", "tool_input": {"file_path": str(host / "src/x.py")}})
    assert denied.returncode == 2 and "may write only" in denied.stderr


@pytest.mark.parametrize("command", [
    "git diff --output=.guildforge/approvals.jsonl",
    "git log --output approvals.jsonl",
    "git diff --outp=x",
    'git diff "--out"put=x',
    "git diff $'--output=x'",
    'git diff ("--output=x")',
    "git diff --{output=x,stat}",
    "git diff 'unclosed",
])
def test_guard_denies_commands_that_could_write(team, host, command):
    assert check(team, team.agents["technical-lead"], host, "Bash", {"command": command}) is not None


@pytest.mark.parametrize("command", ["git diff --stat", "git log --oneline -5", 'git log --grep="fix output"'])
def test_guard_allows_ordinary_arguments(team, host, command):
    assert check(team, team.agents["technical-lead"], host, "Bash", {"command": command}) is None


def test_prompt_includes_department_rules(team):
    assert "You can write text files only" in build_prompt(team, team.agents["concept-artist"])
    assert "not the owner" in build_prompt(team, team.agents["gameplay-programmer"])


def test_piped_output_survives_non_latin_text(host):
    Store(host).add(Record(path="docs/x.md", agent="game-producer", status="submitted", approval="owner",
                           by="game-producer", reason="roadmap \u2192 backlog"))
    env = {**os.environ, "PYTHONIOENCODING": "cp1252"}
    done = subprocess.run([sys.executable, "-m", "guildforge.cli", "status", "--root", str(host)],
                          capture_output=True, env=env)
    assert done.returncode == 0, done.stderr
    assert "\u2192" in done.stdout.decode("utf-8")


# --- Claude Code orchestration ----------------------------------------------------------

def _hook(host, args, payload):
    payload = {"cwd": str(host), **payload}
    return subprocess.run([sys.executable, "-m", "guildforge.cli", *args],
                          input=json.dumps(payload), capture_output=True, text=True)


def _wrote(host, agent, path, run="run-1"):
    done = _hook(host, ["record", agent], {"hook_event_name": "PostToolUse", "agent_id": run,
                                           "tool_name": "Write", "tool_input": {"file_path": str(host / path)}})
    assert done.returncode == 0, done.stderr


def _stopped(host, agent, message, run="run-1"):
    done = _hook(host, ["record", agent], {"hook_event_name": "SubagentStop", "agent_id": run,
                                           "last_assistant_message": message})
    assert done.returncode == 0, done.stderr


def test_synced_agent_writes_are_recorded_once_per_run(host):
    roadmap = "docs/leadership_production/project-roadmap.md"
    _wrote(host, "game-producer", roadmap)
    _wrote(host, "game-producer", roadmap)
    _wrote(host, "game-producer", "docs/leadership_production/development-backlog.md")
    _wrote(host, "game-producer", "docs/leadership_production/notes.md")
    store = Store(host)
    assert [(r.status, r.run) for r in store.history()] == [("submitted", "run-1"), ("working", "run-1")]
    # An edit after a decision is a new submission.
    store.decide(roadmap, approve=True)
    _wrote(host, "game-producer", roadmap)
    assert store.current()[roadmap].status == "submitted"


def test_needs_input_marks_only_this_run(host):
    plan, roadmap = "docs/leadership_production/project-plan.md", "docs/leadership_production/project-roadmap.md"
    _wrote(host, "game-producer", plan, run="earlier")
    _wrote(host, "game-producer", roadmap)
    _stopped(host, "game-producer", f"Draft.\n{NEEDS_INPUT_MARKER} team size, from the owner")
    current = Store(host).current()
    assert current[roadmap].status == "needs-input" and "team size" in current[roadmap].reason
    assert current[plan].status == "submitted"


def test_record_hook_warns_about_an_unlisted_file(host):
    def wrote(agent, path):
        done = _hook(host, ["record", agent], {"hook_event_name": "PostToolUse", "agent_id": "run-1",
                                               "tool_name": "Write", "tool_input": {"file_path": str(host / path)}})
        assert done.returncode == 0, done.stderr
        return done.stdout and json.loads(done.stdout)["hookSpecificOutput"]["additionalContext"]

    unlisted = wrote("lead-game-designer", "docs/game_design/concept-review.md")
    assert "not recorded" in unlisted and "docs/game_design/design-review-reports/" in unlisted
    assert "not recorded" in wrote("gameplay-designer", "docs/game_design/gameplay-overview.md")
    assert wrote("lead-game-designer", "docs/game_design/design-review-reports/concept-review.md") == ""
    assert wrote("game-producer", "docs/leadership_production/development-backlog.md") == ""
    assert wrote("gameplay-programmer", "src/player.py") == ""
    assert list(Store(host).current()) == ["docs/game_design/design-review-reports/concept-review.md",
                                           "docs/leadership_production/development-backlog.md"]


@pytest.mark.parametrize("args", [["review"], ["approve"], ["reject", "--reason", "no"]])
def test_missing_record_says_why(host, args):
    def error(path):
        out = CliRunner().invoke(main, [*args, str(host / path), "--root", str(host)])
        assert out.exit_code == 1
        return out.output

    assert "not a listed deliverable" in error("docs/game_design/concept-review.md")
    assert "gameplay-designer's deliverable" in error("docs/game_design/core-gameplay.md")


def test_record_hook_fails_loudly_for_an_unknown_agent(host):
    assert _hook(host, ["record", "nobody"], {"hook_event_name": "Stop"}).returncode == 2


def test_old_records_still_load(host):
    store = Store(host)
    store.file.parent.mkdir(parents=True, exist_ok=True)
    store.file.write_text(json.dumps({"path": "a.md", "agent": "x", "status": "submitted", "approval": "owner",
                                      "by": "x", "reason": "", "at": "2026-12-12"}) + "\n", encoding="utf-8")
    assert store.history()[0].run == ""


def _verdict(command, **extra):
    verdict = guard_session({"tool_name": "Bash", "tool_input": {"command": command}, "cwd": ".", **extra})
    return verdict and verdict[0]


@pytest.mark.parametrize("command", [
    "guildforge approve docs/x.md",
    'guildforge reject docs/x.md --reason "too long"',
    "cd game && .venv/Scripts/guildforge.exe approve docs/x.md",
    "python -m guildforge.cli approve docs/x.md",
    '& "C:\\tools\\guildforge.exe" reject docs/x.md',
    "guildforge \\\n approve docs/x.md",
    "echo {} >> .guildforge/approvals.jsonl",
])
def test_session_decisions_ask_the_owner_and_agents_are_denied(command):
    assert _verdict(command) == "ask"
    assert _verdict(command, permission_mode="auto") == "ask"
    assert _verdict(command, permission_mode="bypassPermissions") == "deny"
    assert _verdict(command, agent_id="a1", agent_type="game-producer") == "deny"
    assert _verdict(command, agent_type="game-producer") == "deny"


@pytest.mark.parametrize("command", [
    "guildforge status", "guildforge review docs/x.md", "guildforge review docs/approve.md",
    "git log --oneline", "echo approve",
])
def test_session_leaves_other_commands_alone(command):
    assert _verdict(command) is None
    assert _verdict(command, agent_id="a1") is None


def test_session_guard_protects_records(host):
    def write(path):
        return _hook(host, ["guard-session"], {"tool_name": "Write", "tool_input": {"file_path": path}})

    assert json.loads(write(".guildforge/approvals.jsonl").stdout)["hookSpecificOutput"]["permissionDecision"] == "deny"
    ok = write("src/x.py")
    assert ok.returncode == 0 and ok.stdout == ""


def test_sync_adds_skill_and_settings_hook(team, host):
    settings = host / ".claude/settings.json"
    settings.parent.mkdir(parents=True)
    mine = {"matcher": "Bash", "hooks": [{"type": "command", "command": "my-check"}]}
    settings.write_text(json.dumps({"model": "x", "hooks": {"PreToolUse": [mine]}}), encoding="utf-8")
    sync(host, team)
    first = settings.read_text(encoding="utf-8")
    assert settings not in sync(host, team)
    assert settings.read_text(encoding="utf-8") == first
    data = json.loads(first)
    assert data["model"] == "x" and data["hooks"]["PreToolUse"][0] == mine
    assert [h["command"] for e in data["hooks"]["PreToolUse"] for h in e["hooks"]] == \
        ["my-check", "guildforge guard-session"]
    skill = (host / ".claude/skills/forge/SKILL.md").read_text(encoding="utf-8")
    front = yaml.safe_load(skill.split("---\n")[1])
    assert front["name"] == "forge" and front["disable-model-invocation"] is True
    assert "$ARGUMENTS" in skill


@pytest.mark.parametrize("broken", ["{not json", "[]", '{"hooks": []}'])
def test_sync_writes_nothing_over_broken_settings(host, broken):
    settings = host / ".claude/settings.json"
    settings.parent.mkdir(parents=True)
    settings.write_text(broken, encoding="utf-8")
    out = CliRunner().invoke(main, ["sync", "--root", str(host)])
    assert out.exit_code == 1 and "Nothing was written" in out.output
    assert settings.read_text(encoding="utf-8") == broken
    assert not (host / ".claude/agents").exists()


def test_sync_keeps_a_hand_written_forge_skill(team, host):
    skill = host / ".claude/skills/forge/SKILL.md"
    skill.parent.mkdir(parents=True)
    skill.write_text("mine", encoding="utf-8")
    sync(host, team)
    assert skill.read_text(encoding="utf-8") == "mine"
