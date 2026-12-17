import shutil

import pytest

from guildforge.approvals import Record, Store
from guildforge.guard import check_write
from guildforge.init import init
from guildforge.loader import LoadError, load_team
from guildforge.validate import validate

from .conftest import write_agent

BASE = """
department: leadership_production
position: Tester
role: Tests things
reports_to: game-director
approval: lead
permissions: [read_docs, write_docs]
deliverables: [test.md]
"""


def errors_with(host, name, front):
    write_agent(host, "leadership_production", name, f"name: {name}\n{front}")
    return validate(load_team(host))


def test_starter_team_loads_and_is_valid(team):
    assert set(team.agents) == {
        "game-director", "executive-producer", "game-producer",
        "lead-game-designer", "gameplay-designer", "systems-designer", "level-designer",
        "ui-ux-game-designer", "lead-narrative-designer", "narrative-designer", "game-writer",
        "worldbuilding-specialist",
        "technical-lead", "gameplay-programmer", "ai-programmer", "systems-programmer",
        "multiplayer-backend-programmer", "tools-engine-programmer",
        "art-director", "concept-artist", "2d-artist", "3d-character-artist",
        "environment-artist", "animator", "technical-artist", "vfx-artist",
        "audio-lead", "sound-designer", "composer", "voice-director", "voice-actor",
        "qa-lead", "qa-tester", "playtester", "compatibility-tester", "release-qa-engineer",
        "analytics-lead", "game-data-analyst", "player-researcher", "ux-researcher",
        "security-lead", "application-security-engineer", "network-security-engineer",
        "game-security-anti-cheat-engineer", "security-tester", "privacy-data-security-specialist",
        "optimization-lead", "gameplay-performance-engineer", "rendering-performance-engineer",
        "memory-optimization-engineer", "network-optimization-engineer", "performance-analyst",
    }
    assert team.departments["leadership_production"].lead == "game-director"
    assert team.departments["game_design"].lead == "lead-game-designer"
    assert team.departments["engineering"].lead == "technical-lead"
    assert team.departments["art"].lead == "art-director"
    assert team.departments["audio"].lead == "audio-lead"
    assert team.departments["qa"].lead == "qa-lead"
    assert team.departments["narrative-story"].lead == "lead-narrative-designer"
    assert team.departments["game-analytics-player-research"].lead == "analytics-lead"
    assert team.departments["security"].lead == "security-lead"
    assert team.departments["optimization"].lead == "optimization-lead"
    assert validate(team) == []


def test_starter_team_values(team):
    gp = team.agents["game-producer"]
    assert gp.reports_to == "game-director"
    by_path = {d.path: gp.approval_for(d) for d in gp.deliverables}
    assert by_path["project-roadmap.md"] == "owner"
    assert by_path["development-backlog.md"] == "none"
    assert team.agents["game-director"].reports_to == "owner"
    assert "Approve major creative changes." in team.agents["game-director"].body


def test_game_design_values(team):
    assert team.agents["lead-game-designer"].reports_to == "game-producer"
    assert team.agents["lead-game-designer"].approval == "owner"
    gd = team.agents["gameplay-designer"]
    by_path = {d.path: gd.approval_for(d) for d in gd.deliverables}
    assert by_path["core-gameplay.md"] == "both"
    assert by_path["gameplay-mechanics/"] == "lead"
    assert team.agents["systems-designer"].commands == []


def test_new_studio_roles(team, host):
    for name, reviewer in {
        "compatibility-tester": "qa-lead",
        "release-qa-engineer": "qa-lead",
        "analytics-lead": "game-producer",
        "game-data-analyst": "analytics-lead",
        "player-researcher": "analytics-lead",
        "ux-researcher": "analytics-lead",
        "lead-narrative-designer": "game-producer",
        "narrative-designer": "lead-narrative-designer",
        "game-writer": "narrative-designer",
        "worldbuilding-specialist": "lead-narrative-designer",
    }.items():
        assert team.agents[name].reports_to == reviewer

    for path, name, approval in [
        ("docs/03-narrative/narrative-bible.md", "lead-narrative-designer", "owner"),
        ("docs/13-analytics-player-research/data-collection-plan.md", "analytics-lead", "owner"),
        ("docs/13-analytics-player-research/player-research-plans/study.md", "player-researcher", "both"),
        ("docs/13-analytics-player-research/usability-study-plans/study.md", "ux-researcher", "both"),
        ("docs/qa/release-readiness-report.md", "qa-lead", "owner"),
    ]:
        agent, deliverable = team.find_deliverable(path)
        assert agent.name == name
        assert agent.approval_for(deliverable) == approval
    assert (host / "docs/03-narrative/.gitkeep").is_file()
    assert (host / "docs/13-analytics-player-research/.gitkeep").is_file()


def test_init_keeps_narrative_agents_from_older_host(host, tmp_path):
    legacy_host = tmp_path / "legacy"
    source = host / "agents"
    legacy_agents = legacy_host / "agents"
    shutil.copytree(source, legacy_agents, ignore=shutil.ignore_patterns(
        "game-analytics-player-research", "narrative-story", "compatibility-tester.md", "release-qa-engineer.md",
    ))
    originals = {}
    for name, reviewer in [("narrative-designer", "lead-game-designer"), ("game-writer", "narrative-designer")]:
        moved = source / "narrative-story" / f"{name}.md"
        old = legacy_agents / "game_design" / moved.name
        original = moved.read_text(encoding="utf-8").replace("department: narrative-story", "department: game_design")
        original = original.replace("reports_to: lead-narrative-designer", f"reports_to: {reviewer}")
        old.write_text(original, encoding="utf-8")
        originals[old] = original
    store = Store(legacy_host)
    store.file.parent.mkdir()
    path = "docs/game_design/dialogues/intro.md"
    record = store.add(Record(path, "game-writer", "approved", "lead", "narrative-designer"))

    _, skipped = init(legacy_host)

    assert originals.keys() <= set(skipped)
    for old, original in originals.items():
        assert old.read_text(encoding="utf-8") == original
    assert store.history() == [record]
    team = load_team(legacy_host)
    assert validate(team) == []
    assert len(team.agents) == 52
    assert team.agents["narrative-designer"].reports_to == "lead-game-designer"
    assert team.agents["game-writer"].department == "game_design"
    assert team.find_deliverable(path)[0].name == "game-writer"
    assert init(legacy_host)[0] == []


def test_engineering_values(host, team):
    lead = team.agents["technical-lead"]
    assert lead.reports_to == "game-producer"
    by_path = {d.path: lead.approval_for(d) for d in lead.deliverables}
    assert by_path["software-architecture.md"] == "owner"
    assert by_path["coding-standards.md"] == "none"
    gp = team.agents["gameplay-programmer"]
    assert gp.reports_to == "technical-lead"
    by_path = {d.path: gp.approval_for(d) for d in gp.deliverables}
    assert by_path["feature-implementation/"] == "lead"
    assert by_path["design-change-proposals/"] == "both"
    assert check_write(team, gp, host, "src/player.py") is None
    assert check_write(team, gp, host, "docs/game_design/core-gameplay.md") is not None


def test_art_values(host, team):
    lead = team.agents["art-director"]
    assert lead.reports_to == "game-producer"
    by_path = {d.path: lead.approval_for(d) for d in lead.deliverables}
    assert by_path["art-bible.md"] == "owner"
    assert by_path["approved-visual-references/"] == "owner"
    assert by_path["art-production-plan.md"] == "none"
    concept = team.agents["concept-artist"]
    assert concept.reports_to == "art-director"
    by_path = {d.path: concept.approval_for(d) for d in concept.deliverables}
    assert by_path["mood-boards/"] == "lead"
    assert by_path["visual-identity-proposals/"] == "both"
    assert check_write(team, concept, host, "assets/art/concepts/hero.svg") is None
    assert check_write(team, concept, host, "src/player.py") is not None
    assert check_write(team, team.agents["technical-artist"], host, "src/import_tool.py") is None


def test_audio_values(host, team):
    lead = team.agents["audio-lead"]
    assert lead.reports_to == "game-producer"
    by_path = {d.path: lead.approval_for(d) for d in lead.deliverables}
    assert by_path["audio-bible.md"] == "owner"
    assert by_path["audio-production-plan.md"] == "none"
    composer = team.agents["composer"]
    assert composer.reports_to == "audio-lead"
    by_path = {d.path: composer.approval_for(d) for d in composer.deliverables}
    assert by_path["combat-tracks/"] == "lead"
    assert by_path["main-theme/"] == "both"
    actor = team.agents["voice-actor"]
    assert actor.reports_to == "voice-director"
    by_path = {d.path: actor.approval_for(d) for d in actor.deliverables}
    assert by_path["character-voice-recordings/"] == "lead"
    assert by_path["character-voice-identity/"] == "both"
    assert check_write(team, actor, host, "assets/audio/voice/hero.txt") is None
    assert check_write(team, actor, host, "src/player.py") is not None


def test_qa_values(host, team):
    lead = team.agents["qa-lead"]
    assert lead.reports_to == "game-producer"
    by_path = {d.path: lead.approval_for(d) for d in lead.deliverables}
    assert by_path["qa-strategy.md"] == "owner"
    assert by_path["release-readiness-report.md"] == "owner"
    assert by_path["test-plan.md"] == "lead"
    assert by_path["bug-tracking-report.md"] == "none"
    tester = team.agents["qa-tester"]
    assert tester.reports_to == "qa-lead"
    by_path = {d.path: tester.approval_for(d) for d in tester.deliverables}
    assert by_path["bug-reports/"] == "lead"
    assert by_path["critical-findings/"] == "both"
    assert check_write(team, tester, host, "tests/test_save.py") is None
    assert check_write(team, tester, host, "src/player.py") is not None
    playtester = team.agents["playtester"]
    assert playtester.reports_to == "qa-lead"
    by_path = {d.path: playtester.approval_for(d) for d in playtester.deliverables}
    assert by_path["difficulty-feedback.md"] == "lead"
    assert by_path["significant-findings/"] == "both"
    assert check_write(team, playtester, host, "tests/test_save.py") is not None


def test_security_values(host, team):
    lead = team.agents["security-lead"]
    assert lead.reports_to == "game-producer"
    by_path = {d.path: lead.approval_for(d) for d in lead.deliverables}
    assert by_path["security-policy.md"] == "owner"
    assert by_path["risk-exceptions/"] == "owner"
    assert by_path["threat-model.md"] == "none"
    tester = team.agents["security-tester"]
    assert tester.reports_to == "security-lead"
    by_path = {d.path: tester.approval_for(d) for d in tester.deliverables}
    assert by_path["vulnerability-reports/"] == "lead"
    assert by_path["high-impact-test-requests/"] == "both"
    assert check_write(team, tester, host, "tests/security/test_auth.py") is None
    assert check_write(team, tester, host, "tests/test_save.py") is not None
    app = team.agents["application-security-engineer"]
    assert check_write(team, app, host, "security/scan.py") is None
    assert check_write(team, app, host, "src/auth.py") is not None
    privacy = team.agents["privacy-data-security-specialist"]
    by_path = {d.path: privacy.approval_for(d) for d in privacy.deliverables}
    assert by_path["data-inventory.md"] == "owner"
    assert by_path["privacy-review-report.md"] == "both"
    assert privacy.commands == []
    assert check_write(team, privacy, host, "security/scan.py") is not None


def test_optimization_values(host, team):
    lead = team.agents["optimization-lead"]
    assert lead.reports_to == "game-producer"
    by_path = {d.path: lead.approval_for(d) for d in lead.deliverables}
    for name in ("performance-requirements.md", "performance-budget.md",
                 "optimization-strategy.md", "optimization-roadmap.md"):
        assert by_path[name] == "owner"
    assert by_path["performance-benchmark.md"] == "none"
    assert by_path["profiling-reports/"] == "none"
    for name, folder in (("gameplay-performance-engineer", "gameplay-behaviour-changes/"),
                         ("rendering-performance-engineer", "visual-compromises/"),
                         ("network-optimization-engineer", "multiplayer-behaviour-changes/"),
                         ("performance-analyst", "critical-findings/")):
        agent = team.agents[name]
        assert agent.reports_to == "optimization-lead"
        by_path = {d.path: agent.approval_for(d) for d in agent.deliverables}
        assert by_path[folder] == "both"
        assert agent.approval == "lead"
    memory = team.agents["memory-optimization-engineer"]
    assert all(memory.approval_for(d) == "lead" for d in memory.deliverables)
    gameplay = team.agents["gameplay-performance-engineer"]
    assert check_write(team, gameplay, host, "tests/performance/test_loop.py") is None
    assert check_write(team, gameplay, host, "optimization/profile.py") is None
    assert check_write(team, gameplay, host, "src/player.py") is not None
    assert check_write(team, team.agents["performance-analyst"], host, "optimization/x.py") is not None
    assert "write_tests" not in team.agents["rendering-performance-engineer"].permissions


def test_member_may_report_through_a_member(host):
    assert errors_with(host, "tester", BASE.replace("reports_to: game-director", "reports_to: game-producer")) == []


def test_member_may_not_report_outside_the_department(host):
    errors = errors_with(host, "tester", BASE.replace("reports_to: game-director", "reports_to: lead-game-designer"))
    assert any("report to its lead" in e for e in errors), errors


def test_valid_member(host):
    assert errors_with(host, "tester", BASE) == []


@pytest.mark.parametrize("change, message", [
    (("approval: lead", "approval: maybe"), "approval must be one of"),
    (("reports_to: game-director", "reports_to: nobody"), "is not an agent or 'owner'"),
    (("reports_to: game-director", "reports_to: owner"), "self-approval"),
    (("[read_docs, write_docs]", "[read_docs, write_docs, fly]"), "unknown permission 'fly'"),
    (("deliverables: [test.md]", "deliverables: [../escape.md]"), "must stay inside"),
    (("deliverables: [test.md]", "deliverables: [{path: a.md, approval: sometimes}]"), "approval must be one of"),
    (("[read_docs, write_docs]", "[read_docs]"), "no 'write_docs' permission"),
    (("deliverables: [test.md]", "deliverables: []"), "no deliverables"),
    (("department: leadership_production", "department: nowhere"), "unknown department"),
])
def test_rule_violations(host, change, message):
    errors = errors_with(host, "tester", BASE.replace(*change))
    assert any(message in e for e in errors), errors


def test_write_scope_needs_permission(host):
    errors = errors_with(host, "tester", BASE + "write_scope: [src/]\n")
    assert any("write_scope needs" in e for e in errors)
    assert errors_with(host, "tester", BASE.replace("write_docs]", "write_docs, write_code]")
                       + "write_scope: [src/]\n") == []


def test_commands_need_permission(host):
    errors = errors_with(host, "tester", BASE + "commands: [npm test]\n")
    assert any("commands need" in e for e in errors)


def test_none_is_not_an_agent_default(host):
    assert any("approval must be one of" in e for e in errors_with(host, "tester", BASE.replace("approval: lead", "approval: none")))


def test_duplicate_deliverable_owner(host):
    errors = errors_with(host, "tester", BASE.replace("[test.md]", "[game-vision.md]"))
    assert any("already owned by 'game-director'" in e for e in errors)


def test_reporting_cycle(host):
    lead = host / "agents" / "leadership_production" / "game-director.md"
    lead.write_text(lead.read_text(encoding="utf-8").replace("reports_to: owner", "reports_to: game-producer")
                    .replace("approval: owner", "approval: lead"), encoding="utf-8")
    errors = validate(load_team(host))
    assert any("cycle" in e for e in errors)


def test_lead_must_exist(host):
    dept = host / "agents" / "leadership_production" / "_department.md"
    dept.write_text(dept.read_text(encoding="utf-8").replace("lead: game-director", "lead: ghost"), encoding="utf-8")
    assert any("lead 'ghost'" in e for e in validate(load_team(host)))


def test_missing_field_and_frontmatter(host):
    write_agent(host, "leadership_production", "broken", "name: broken")
    with pytest.raises(LoadError, match="missing required field"):
        load_team(host)
    (host / "agents" / "leadership_production" / "broken.md").write_text("no frontmatter", encoding="utf-8")
    with pytest.raises(LoadError, match="frontmatter"):
        load_team(host)


def test_department_needs_file(host):
    (host / "agents" / "empty").mkdir()
    with pytest.raises(LoadError, match="_department.md"):
        load_team(host)
