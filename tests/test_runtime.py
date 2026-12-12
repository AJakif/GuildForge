import json
import subprocess
import sys

import pytest
import yaml

from guildforge.approvals import ApprovalError, Store
from guildforge.guard import check
from guildforge.init import init
from guildforge.prompt import NEEDS_INPUT_MARKER, build_prompt
from guildforge.runner import record_outcome, tools_for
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
    assert hook["hooks"][0]["command"] == "guildforge guard game-producer"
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
