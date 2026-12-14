import json
import subprocess
import sys

import pytest
from click.testing import CliRunner

from guildforge.approvals import Store
from guildforge.cli import main
from guildforge.context import DECISIONS, ContextError, gather, memory_dir, remember
from guildforge.guard import check
from guildforge.hooks import guard_session
from guildforge.interview import parse_interview
from guildforge.prompt import build_prompt
from guildforge.runner import RunResult
from guildforge.sync.claude_code import sync


@pytest.fixture(autouse=True)
def claude_home(tmp_path_factory, monkeypatch):
    """Keep the real Claude Code memory of this machine out of the tests."""
    home = tmp_path_factory.mktemp("claude")
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(home))
    return home


def _memory(host, text):
    index = memory_dir(host) / "MEMORY.md"
    index.parent.mkdir(parents=True)
    index.write_text(text, encoding="utf-8")


def _interview(*questions):
    data = [{"question": q, "options": [{"label": "A", "description": "best"}, {"label": "B"}, "C"]}
            for q in questions]
    return f"I need decisions.\n\nINTERVIEW:\n```json\n{json.dumps(data)}\n```"


# --- saved context ------------------------------------------------------------------

def test_nothing_saved_gives_nothing(host):
    assert gather(host) == ""


def test_context_holds_decisions_files_and_memory(host):
    remember(host, [("Which platform?", "PC")], asked_by="game-producer")
    remember(host, note="Scope is one district.")
    (host / "docs/context/style.md").write_text("Low poly.", encoding="utf-8")
    log = host / "docs/leadership_production/session-log.md"
    log.write_text("Met on Sunday.", encoding="utf-8")
    (host / "guildforge.toml").write_text(
        '[context]\nfiles = ["docs/leadership_production/session-log.md", "../outside.md", "missing.md"]\n',
        encoding="utf-8")
    _memory(host, "- [Budget](budget.md): no paid assets")

    text = gather(host)
    for part in ["**Q:** Which platform?", "**A:** PC", "asked by game-producer", "Scope is one district.",
                 "Low poly.", "Met on Sunday.", "no paid assets", "background only"]:
        assert part in text, part
    assert text.index("**A:** PC") < text.index("Low poly.") < text.index("no paid assets")
    assert "outside.md" not in text and "missing.md" not in text


def test_memory_can_be_turned_off(host):
    _memory(host, "private note")
    assert "private note" in gather(host)
    (host / "guildforge.toml").write_text("[context]\nclaude_memory = false\n", encoding="utf-8")
    assert gather(host) == ""


def test_long_context_stays_under_the_limit_and_keeps_the_newest_decision(host):
    for i in range(200):
        remember(host, [(f"Question {i}?", "x" * 80)])
    (host / "docs/context/long.md").write_text("y" * 20000, encoding="utf-8")
    text = gather(host)
    assert len(text) < 10000
    assert "Question 199?" in text and "Question 0?" not in text
    assert "Read `docs/context/long.md`" in text


def test_broken_config_is_reported(host):
    (host / "guildforge.toml").write_text('[context]\nfiles = "a.md"\n', encoding="utf-8")
    with pytest.raises(ContextError, match="list of paths"):
        gather(host)


def test_memory_folder_is_shared_by_a_repository(host, claude_home):
    (host / ".git").mkdir()
    (host / "src").mkdir()
    assert memory_dir(host / "src") == memory_dir(host)
    assert memory_dir(host).parent.parent == claude_home / "projects"


def test_remember_command(host):
    def run(*args):
        return CliRunner().invoke(main, ["remember", *args, "--root", str(host)])

    assert run("-q", "Platform?").exit_code == 1
    assert run().exit_code == 1
    assert not (host / DECISIONS).exists()
    assert run("-q", "Platform?", "-a", "PC", "-q", "Art?", "-a", "Low poly").exit_code == 0
    text = (host / DECISIONS).read_text(encoding="utf-8")
    assert text.count("# Owner decisions") == 1 and "**A:** Low poly" in text
    assert (host / "docs/context/.gitkeep").exists()


# --- only the owner's answers are saved -----------------------------------------------

def test_agents_cannot_write_decisions(team, host):
    gp = team.agents["game-producer"]
    gp.write_scope = ["docs/"]
    assert "records" in check(team, gp, host, "Write", {"file_path": DECISIONS})
    verdict = guard_session({"tool_name": "Edit", "tool_input": {"file_path": DECISIONS}, "cwd": str(host)})
    assert verdict[0] == "deny"
    assert guard_session({"tool_name": "Edit", "tool_input": {"file_path": "docs/context/style.md"},
                          "cwd": str(host)}) is None


def test_saving_a_decision_asks_the_owner():
    def verdict(**extra):
        return guard_session({"tool_name": "Bash", "cwd": ".",
                              "tool_input": {"command": 'guildforge remember -q "Cut it?" -a "reject it"'}, **extra})

    assert verdict()[0] == "ask" and "saves a decision" in verdict()[1]
    assert verdict(agent_id="a1")[0] == "deny"
    assert verdict(permission_mode="bypassPermissions")[0] == "deny"


# --- interviews ---------------------------------------------------------------------

def test_parse_interview():
    questions = parse_interview(_interview("One?", "Two?"))
    assert [q.question for q in questions] == ["One?", "Two?"]
    assert questions[0].options == [("A", "best"), ("B", ""), ("C", "")]


@pytest.mark.parametrize("text", [
    "Done.", "INTERVIEW: later", "INTERVIEW:\n[{\"question\": \"Q?\", \"options\": [\"only\"]}]",
    "INTERVIEW:\n{\"question\": \"Q?\"}", "INTERVIEW:\n[{\"options\": [\"a\", \"b\"]}]",
])
def test_parse_interview_ignores_what_does_not_read(text):
    assert parse_interview(text) == []


def test_prompt_and_overview_tell_agents_to_interview(team):
    prompt = build_prompt(team, team.agents["game-producer"])
    for text in ["docs/context/", "Bigger task", "INTERVIEW:", "3 to 4 options"]:
        assert text in prompt, text


def _run_command(host, monkeypatch, replies, typed="", interactive=True):
    tasks = []

    async def fake_run(team, agent, root, task, **kwargs):
        tasks.append(task)
        reply = replies.pop(0)
        return RunResult(final_text=reply, questions=parse_interview(reply))

    monkeypatch.setattr("guildforge.runner.run_agent", fake_run)
    monkeypatch.setattr("guildforge.cli._interactive", lambda: interactive)
    out = CliRunner().invoke(main, ["run", "game-producer", "Plan it", "--root", str(host)], input=typed)
    assert out.exit_code == 0, out.output
    return out.output, tasks


def test_run_interviews_saves_and_runs_again(host, monkeypatch):
    output, tasks = _run_command(host, monkeypatch, [_interview("One?", "Two?"), "Done."], typed="\nmy own way\n")
    assert "1. A (recommended): best" in output
    assert "- One? -> A" in tasks[1] and "- Two? -> my own way" in tasks[1] and "1 of 3" in tasks[1]
    assert "**A:** my own way" in (host / DECISIONS).read_text(encoding="utf-8")


def test_run_stops_after_three_rounds(host, monkeypatch):
    output, tasks = _run_command(host, monkeypatch, [_interview("Again?")] * 4, typed="2\n2\n2\n")
    assert len(tasks) == 4 and "unanswered" in output


def test_run_without_a_terminal_saves_nothing(host, monkeypatch):
    output, tasks = _run_command(host, monkeypatch, [_interview("One?")], interactive=False)
    assert len(tasks) == 1 and "unanswered" in output
    assert not (host / DECISIONS).exists()


def test_run_reports_unanswered_questions_when_input_ends(host, monkeypatch):
    output, tasks = _run_command(host, monkeypatch, [_interview("One?")], typed="")
    assert len(tasks) == 1 and "unanswered" in output
    assert not (host / DECISIONS).exists()


# --- Claude Code --------------------------------------------------------------------

def _hook(host, args, payload):
    return subprocess.run([sys.executable, "-m", "guildforge.cli", *args],
                          input=json.dumps({"cwd": str(host), **payload}), capture_output=True, text=True)


def test_context_hook_gives_team_agents_the_context(host):
    def start(agent):
        done = _hook(host, ["context-hook"], {"hook_event_name": "SubagentStart", "agent_type": agent})
        assert done.returncode == 0, done.stderr
        return done.stdout

    assert start("game-producer") == ""
    remember(host, note="Ship on PC.")
    data = json.loads(start("game-producer"))["hookSpecificOutput"]
    assert data["hookEventName"] == "SubagentStart" and "Ship on PC." in data["additionalContext"]
    assert start("Explore") == ""


def test_questions_from_a_synced_agent_mark_its_work(host):
    plan = "docs/leadership_production/project-plan.md"
    _hook(host, ["record", "game-producer"], {"hook_event_name": "PostToolUse", "agent_id": "r1",
                                              "tool_name": "Write", "tool_input": {"file_path": str(host / plan)}})
    _hook(host, ["record", "game-producer"], {"hook_event_name": "SubagentStop", "agent_id": "r1",
                                              "last_assistant_message": _interview("Team size?")})
    record = Store(host).current()[plan]
    assert record.status == "needs-input" and "Team size?" in record.reason


def test_sync_adds_the_context_hook_once(team, host):
    sync(host, team)
    sync(host, team)
    settings = json.loads((host / ".claude/settings.json").read_text(encoding="utf-8"))
    assert [h["command"] for e in settings["hooks"]["SubagentStart"] for h in e["hooks"]] == \
        ["guildforge context-hook"]
    skill = (host / ".claude/skills/forge/SKILL.md").read_text(encoding="utf-8")
    assert "AskUserQuestion" in skill and "guildforge remember" in skill
