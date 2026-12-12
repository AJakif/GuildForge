import pytest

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
    assert set(team.agents) == {"game-director", "executive-producer", "game-producer"}
    assert team.departments["leadership_production"].lead == "game-director"
    assert validate(team) == []


def test_starter_team_values(team):
    gp = team.agents["game-producer"]
    assert gp.reports_to == "game-director"
    by_path = {d.path: gp.approval_for(d) for d in gp.deliverables}
    assert by_path["project-roadmap.md"] == "owner"
    assert by_path["development-backlog.md"] == "none"
    assert team.agents["game-director"].reports_to == "owner"
    assert "Approve major creative changes." in team.agents["game-director"].body


def test_valid_member(host):
    assert errors_with(host, "tester", BASE) == []


@pytest.mark.parametrize("change, message", [
    (("approval: lead", "approval: maybe"), "approval must be one of"),
    (("reports_to: game-director", "reports_to: nobody"), "is not an agent or 'owner'"),
    (("reports_to: game-director", "reports_to: owner"), "self-approval"),
    (("reports_to: game-director", "reports_to: game-producer"), "report to its lead"),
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
    (host / "agents" / "art").mkdir()
    with pytest.raises(LoadError, match="_department.md"):
        load_team(host)
