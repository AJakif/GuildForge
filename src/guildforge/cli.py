"""The `guildforge` command."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import click

from . import __version__
from .approvals import ApprovalError, NoRecord, Store, explain_no_record
from .context import DECISIONS, ContextError, gather, remember
from .interview import ROUNDS, Question, answered_task
from .loader import LoadError, find_root, load_team
from .model import SKILL_PREFIX, Team
from .validate import validate


def _root(path: str | None) -> Path:
    return Path(path).resolve() if path else find_root()


def _team(root: Path) -> Team:
    try:
        team = load_team(root)
    except LoadError as e:
        raise click.ClickException(str(e))
    errors = validate(team)
    if errors:
        raise click.ClickException("the team is not valid:\n  " + "\n  ".join(errors) +
                                   "\nFix the agent definitions, then run 'guildforge check'.")
    return team


root_option = click.option("--root", "root_path", type=click.Path(file_okay=False),
                           help="Host project folder (default: nearest folder with agents/).")


@click.group()
@click.version_option(__version__)
def main() -> None:
    """GuildForge: run your game studio's AI agents."""
    # Piped output and hook input on Windows default to a legacy code page, which cannot
    # hold much of what agents write.
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure:
            reconfigure(encoding="utf-8", errors="replace")


@main.command("init")
@click.argument("path", default=".", type=click.Path(file_okay=False))
def init_cmd(path: str) -> None:
    """Copy the starter studio team into a game project. Never overwrites files."""
    from .init import init

    root = Path(path).resolve()
    try:
        created, skipped = init(root)
    except LoadError as e:
        raise click.ClickException(str(e))
    for p in created:
        click.echo(f"created  {p.relative_to(root).as_posix()}")
    for p in skipped:
        click.echo(f"kept     {p.relative_to(root).as_posix()} (already exists)")
    click.echo("\nNext: 'guildforge check', then 'guildforge sync'.")


@main.command()
@root_option
def check(root_path: str | None) -> None:
    """Validate the team's agent definitions."""
    team = _team(_root(root_path))
    click.echo(f"OK: {len(team.departments)} department(s), {len(team.agents)} agent(s).")
    for dept in team.departments.values():
        members = sorted(a.name for a in team.agents.values() if a.department == dept.name)
        click.echo(f"  {dept.name} (lead: {dept.lead}): {', '.join(members)}")


@main.command()
@root_option
def sync(root_path: str | None) -> None:
    """Generate each target tool's agent config from agents/."""
    from .sync import SyncError, load_targets, write_agents_md
    from .sync.claude_code import sync as sync_claude_code
    from .sync.codex import sync as sync_codex
    from .sync.opencode import sync as sync_opencode

    root = _root(root_path)
    team = _team(root)
    try:
        targets = load_targets(root)
        written = []
        if "claude-code" in targets:
            written += sync_claude_code(root, team)
        if "opencode" in targets:
            written += sync_opencode(root, team)
        if "codex" in targets:
            written += sync_codex(root, team)
    except (SyncError, ValueError) as e:
        raise click.ClickException(str(e))
    for p in written:
        click.echo(f"wrote {p.relative_to(root).as_posix()}")
    click.echo(f"wrote {write_agents_md(root, team).relative_to(root).as_posix()}")


@main.command()
@click.argument("agent")
@click.argument("task")
@root_option
@click.option("--max-turns", default=60, show_default=True)
@click.option("--skill", "skill_name", help="Run with a skill declared by the agent.")
def run(agent: str, task: str, root_path: str | None, max_turns: int, skill_name: str | None) -> None:
    """Run AGENT once on TASK, on Claude, with its permissions enforced."""
    import anyio

    from .runner import run_agent

    root = _root(root_path)
    team = _team(root)
    if agent not in team.agents:
        raise click.ClickException(f"no agent '{agent}'. Agents: {', '.join(sorted(team.agents))}")
    responsible = team.agents[agent]
    skill = responsible.skills.get(skill_name) if skill_name is not None else None
    if skill_name is not None and skill is None:
        available = ", ".join(sorted(responsible.skills)) or "none"
        raise click.ClickException(f"agent '{agent}' has no skill '{skill_name}'. Skills: {available}")
    skill_option = {"skill": skill} if skill else {}
    click.echo(f"Running {agent} in {root}\n")
    answers: list[tuple[str, str]] = []
    rounds, prompt = 0, task
    while True:
        try:
            result = anyio.run(lambda: run_agent(team, responsible, root, prompt,
                                                 on_text=click.echo, on_event=lambda s: click.secho(s, dim=True),
                                                 max_turns=max_turns, **skill_option))
        except ContextError as e:
            raise click.ClickException(str(e))
        if result.error or not result.questions or rounds == ROUNDS or not _interactive():
            break
        # Windows reports its null device as a terminal, so no input can still end up here.
        try:
            pairs = [(q.question, _ask(q)) for q in result.questions]
        except click.Abort:
            click.echo()
            break
        rounds += 1
        remember(root, pairs, asked_by=agent)
        click.echo(f"\nSaved to {DECISIONS}. Running {agent} again.\n")
        answers += pairs
        prompt = answered_task(task, answers, rounds)
    click.echo("\n--- GuildForge ---")
    if result.error:
        click.secho(f"Run ended with an error: {result.error}", fg="red")
    for r in result.records:
        click.echo(f"{r.status:<12} {r.path}  (approval: {r.approval})")
    other = [p for p in result.written if p not in {r.path for r in result.records}]
    for p in other:
        click.echo(f"{'written':<12} {p}  (not a listed deliverable)")
    if not result.written:
        click.echo("No files written.")
    if result.questions:
        click.secho("The agent's questions are unanswered. Run it in a terminal to answer them, or save your "
                    "answers with 'guildforge remember' and run it again.", fg="yellow")
    if result.denied:
        click.secho(f"{len(result.denied)} tool call(s) denied by the guard.", fg="yellow")
    if result.needs_input:
        click.secho("The agent needs input before it can finish. See its NEEDS INPUT line above.", fg="yellow")
    if result.error:
        sys.exit(1)


def _interactive() -> bool:
    return sys.stdin.isatty()


def _ask(q: Question) -> str:
    """One interview question in the terminal. Enter takes the recommended option."""
    click.echo(f"\n{q.question}")
    for i, (label, about) in enumerate(q.options, 1):
        click.echo(f"  {i}. {label}" + (" (recommended)" if i == 1 else "") + (f": {about}" if about else ""))
    answer = ""
    while not answer:
        answer = click.prompt("A number, or your own answer", default="1").strip()
    if answer.isdecimal() and 1 <= int(answer) <= len(q.options):
        return q.options[int(answer) - 1][0]
    return answer


@main.command("remember")
@click.argument("note", default="")
@click.option("--question", "-q", "questions", multiple=True, help="A question you answered.")
@click.option("--answer", "-a", "answers", multiple=True, help="Your answer, one for each --question.")
@click.option("--by", "asked_by", default="", help="The agent that asked.")
@root_option
def remember_cmd(note: str, questions: tuple[str, ...], answers: tuple[str, ...], asked_by: str,
                 root_path: str | None) -> None:
    """Save NOTE or your interview answers, for every agent to read (as the owner)."""
    if len(questions) != len(answers):
        raise click.ClickException("give one --answer for each --question")
    try:
        remember(_root(root_path), list(zip(questions, answers)), note=note, asked_by=asked_by)
    except ContextError as e:
        raise click.ClickException(str(e))
    click.echo(f"saved to {DECISIONS}")


@main.command("context")
@root_option
def context_cmd(root_path: str | None) -> None:
    """Show the saved context that agents are given."""
    try:
        click.echo(gather(_root(root_path)) or "Nothing saved yet.")
    except ContextError as e:
        raise click.ClickException(str(e))


@main.command("context-hook", hidden=True)
def context_hook() -> None:
    """Claude Code SubagentStart hook: gives a team agent the saved context."""
    data = json.load(sys.stdin)
    root = find_root(Path(data.get("cwd") or "."))
    try:
        if load_team(root).invoked_agent(data.get("agent_type")) is None:
            return  # not one of the team's agents
        saved = gather(root)
    except (LoadError, ContextError) as e:
        raise click.ClickException(f"context not loaded: {e}")
    if saved:
        click.echo(json.dumps({"hookSpecificOutput": {"hookEventName": "SubagentStart",
                                                      "additionalContext": saved}}))


@main.command()
@click.argument("path")
@root_option
@click.option("--max-turns", default=30, show_default=True)
def review(path: str, root_path: str | None, max_turns: int) -> None:
    """Have the agent that PATH's author reports to review it (`lead` and `both` approvals)."""
    import anyio

    from .review import parse_decision, review_task
    from .runner import READ_TOOLS, run_agent

    root = _root(root_path)
    team = _team(root)
    rel = _relative(root, path)
    store = Store(root)
    try:
        record = store.awaiting_review(rel)
    except NoRecord as e:
        raise click.ClickException(explain_no_record(team, e.path))
    except ApprovalError as e:
        raise click.ClickException(str(e))
    author = team.agents.get(record.agent)
    if author is None or author.reports_to not in team.agents:
        raise click.ClickException(f"no agent reviews {record.agent}'s work. Decide it yourself with 'approve' or 'reject'.")
    reviewer = team.agents[author.reports_to]
    if not (root / rel).is_file():
        raise click.ClickException(f"{rel} does not exist")
    click.echo(f"{reviewer.name} is reviewing {rel}\n")
    try:
        result = anyio.run(lambda: run_agent(team, reviewer, root, review_task(record),
                                             on_text=click.echo, on_event=lambda s: click.secho(s, dim=True),
                                             max_turns=max_turns, tools=READ_TOOLS))
    except ContextError as e:
        raise click.ClickException(str(e))
    click.echo("\n--- GuildForge ---")
    if result.error:
        raise click.ClickException(f"the review ended with an error, nothing recorded: {result.error}")
    decision = parse_decision(result.final_text)
    if decision is None:
        raise click.ClickException("the review did not end with a clear DECISION line, nothing recorded. Run it again.")
    approve, reason = decision
    try:
        r = store.review(rel, reviewer.name, approve, reason)
    except ApprovalError as e:
        raise click.ClickException(str(e))
    if r.status == "submitted":
        click.echo(f"reviewed: {r.path}. {reviewer.name} approves; it now waits for you.")
    else:
        click.echo(f"{r.status}: {r.path} (by {reviewer.name})")


@main.command()
@root_option
@click.option("--all", "show_all", is_flag=True, help="Include working documents and decided items.")
def status(root_path: str | None, show_all: bool) -> None:
    """Show deliverables and their approval state."""
    records = Store(_root(root_path)).current()
    shown = [r for r in records.values()
             if show_all or r.status in ("submitted", "needs-input", "rejected")]
    if not shown:
        click.echo("Nothing waiting for a decision." + ("" if show_all else " (--all shows everything)"))
        return
    for r in sorted(shown, key=lambda r: (r.status, r.path)):
        decided = f", decided by {r.by}" if r.status in ("approved", "rejected") else ""
        line = f"{r.status:<12} {r.path}  agent: {r.agent}, approval: {r.approval}{decided}, {r.at}"
        if r.status == "submitted":
            if r.approval == "owner":
                line += ", waiting for you"
            elif r.by == r.agent:
                line += ", waiting for review"
            else:
                line += f", reviewed by {r.by}, waiting for you"
        if r.reason:
            line += f"\n{'':<13}reason: {r.reason}"
        click.echo(line)


def _relative(root: Path, path: str) -> str:
    try:
        return (Path.cwd() / path).resolve().relative_to(root).as_posix()
    except ValueError:
        raise click.ClickException(f"{path} is not inside {root}")


def _decide(path: str, approve: bool, reason: str, root_path: str | None) -> None:
    root = _root(root_path)
    try:
        r = Store(root).decide(_relative(root, path), approve=approve, reason=reason)
    except NoRecord as e:
        # The team is loaded only to explain: a broken definition must not block a decision.
        try:
            message = explain_no_record(load_team(root), e.path)
        except LoadError:
            message = str(e)
        raise click.ClickException(message)
    except ApprovalError as e:
        raise click.ClickException(str(e))
    click.echo(f"{r.status}: {r.path}")


@main.command()
@click.argument("path")
@click.option("--reason", default="", help="Optional note.")
@root_option
def approve(path: str, reason: str, root_path: str | None) -> None:
    """Approve a submitted deliverable (as the owner)."""
    _decide(path, True, reason, root_path)


@main.command()
@click.argument("path")
@click.option("--reason", required=True, help="Why it is rejected (the agent reads this).")
@root_option
def reject(path: str, reason: str, root_path: str | None) -> None:
    """Reject a submitted deliverable (as the owner)."""
    _decide(path, False, reason, root_path)


@main.command(hidden=True)
@click.argument("agent")
def guard(agent: str) -> None:
    """Claude Code PreToolUse hook: reads the hook JSON on stdin, exits 2 to deny."""
    from .guard import check as guard_check

    data, team, root = _hook_input("guard", agent)
    reason = guard_check(team, team.agents[agent], root, data.get("tool_name", ""), data.get("tool_input") or {})
    if reason:
        click.echo(f"GuildForge guard: {reason}", err=True)
        sys.exit(2)


@main.command(hidden=True)
@click.argument("agent")
def record(agent: str) -> None:
    """Claude Code PostToolUse and Stop hook: records a synced agent's deliverables."""
    from .hooks import record as record_hook
    from .hooks import unrecorded_warning

    data, team, root = _hook_input("record", agent)
    record_hook(team, team.agents[agent], root, data)
    warning = unrecorded_warning(team, team.agents[agent], root, data)
    if warning:
        click.echo(json.dumps({"hookSpecificOutput": {
            "hookEventName": "PostToolUse",
            "additionalContext": f"GuildForge: {warning}",
        }}))


@main.command("guard-session", hidden=True)
def guard_session_cmd() -> None:
    """Claude Code PreToolUse hook for the whole project: the owner confirms every decision."""
    from .hooks import guard_session

    verdict = guard_session(json.load(sys.stdin))
    if verdict:
        decision, reason = verdict
        click.echo(json.dumps({"hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": decision,
            "permissionDecisionReason": f"GuildForge: {reason}",
        }}))


@main.command("codex-hook", hidden=True)
def codex_hook() -> None:
    """Codex hook for every event: agent permissions, approval records and the owner's decisions."""
    from .codex_hooks import handle

    try:
        answer = handle(json.load(sys.stdin))
    except Exception as e:  # PreToolUse denies on its own errors; elsewhere there is nothing to block
        raise click.ClickException(f"Codex hook failed: {e}")
    if answer:
        click.echo(json.dumps(answer))


def _hook_input(hook: str, agent: str) -> tuple[dict, Team, Path]:
    """The hook JSON on stdin and the team it applies to; exits 2 if either is unusable."""
    data = json.load(sys.stdin)
    root = find_root(Path(data.get("cwd") or "."))
    try:
        team = load_team(root)
    except LoadError as e:
        click.echo(f"GuildForge {hook}: {e}", err=True)
        sys.exit(2)
    if agent not in team.agents:
        click.echo(f"GuildForge {hook}: unknown agent '{agent}'", err=True)
        sys.exit(2)
    invocation = data.get("agent_type")
    if (isinstance(invocation, str) and invocation.startswith(SKILL_PREFIX)
            and team.invoked_agent(invocation) is not team.agents[agent]):
        click.echo(f"GuildForge {hook}: unknown skill route '{invocation}'. Run 'guildforge sync'.", err=True)
        sys.exit(2)
    return data, team, root


if __name__ == "__main__":
    main()
