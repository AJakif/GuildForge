[← Back to README](../../README.md) · [Studio team](../studio-team.md)

# 🧪 Quality Assurance and Playtesting

Owns functional testing, regression testing, defect reporting, game validation and player experience evaluation.

**Lead:** `qa-lead` · **Output folder:** `docs/qa/` · **Test folder:** `tests/`

| Agent | Position | Role | Reports to | Approval | Key deliverables |
|---|---|---|---|---|---|
| `qa-lead` ★ | QA Lead | Quality Assurance Department Leadership | `game-producer` | `owner` ¹ | QA strategy, release-readiness report, test plan ² |
| `qa-tester` | QA Tester / QA Engineer | Functional Quality Validation | `qa-lead` | `lead` | Functional test cases, test execution and bug reports, regression results, QA findings, critical findings ³ |
| `playtester` | Playtester / Game Experience Tester | Player Experience Evaluation | `qa-lead` | `lead` | Playtest feedback, player experience, difficulty and onboarding reports, significant findings ³ |
| `compatibility-tester` | Compatibility Tester | Platform and Configuration Validation | `qa-lead` | `lead` | Compatibility test matrix, compatibility reports and defects |
| `release-qa-engineer` | Release QA Engineer | Release Candidate Validation | `qa-lead` | `lead` | Candidate test reports, release blockers and QA recommendation |

★ Department lead

¹ The test coverage, bug tracking and regression reports and the QA review records are working documents (`none`).

² The test plan is the QA schedule: approval is `lead`, so `game-producer` approves it.

³ Critical and significant findings: approval is `both`, so `qa-lead` reviews them and then you decide.

## Testing and approval

- Test code goes in `tests/`. If your engine uses another folder, change `write_scope` in each agent definition.
- **Add your test command.** The QA agents with command allowlists start with only `git` commands. Add your project's test commands, such as `pytest` or `npm test`, to the relevant definitions.
- Test files get no approval record. Each agent documents the files it changed, and that document is reviewed and approved.
- QA reports defects and does not fix game code.
- Agents cannot play the game. What needs a person is written as a manual test case and stays not run until you supply a result.
- `playtester` works from test logs, screenshots, tester feedback and notes on recordings. It cannot watch video.
- Release decisions are yours. `game-director` can recommend, but only your approval counts.

The full tasks and deliverables are in the [agent definitions](../../src/guildforge/templates/studio/agents/qa/).
