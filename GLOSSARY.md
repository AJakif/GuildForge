# Glossary

## The five fields of an agent

Every agent in a team is described by these five fields.

| Term | Meaning |
|---|---|
| **Role** | The set of responsibilities an agent owns. |
| **Position** | The job title assigned to the agent. |
| **Task** | A specific piece of work assigned to the agent. The definition file lists the agent's standing tasks. One-off work is given when the agent is run. |
| **Deliverable** | The measurable output of that work. |
| **Approval** | Who accepts or rejects a deliverable: `lead` (the agent it reports to decides), `owner` (pause for the human) or `both` (that agent reviews, then the owner approves). Each agent has a default, and each deliverable can override it. |

## Team structure

| Term | Meaning |
|---|---|
| **Team** | All the agents defined for one host project. |
| **Department** | A named group of agents that owns one area of work, such as design. Each department has an output folder. |
| **Lead** | The single agent at the head of a department. It assigns work within the department. Members report to it, directly or through another member, and it reviews the deliverables of those who report to it. |
| **Reviewer** | The agent named in Reports to, when it decides a `lead` deliverable or reviews a `both` one. It reviews with read-only tools. |
| **Owner** | The human at the top of the hierarchy, such as the project owner. `game-director` is an agent below the owner. The owner gives final approval on major creative, financial, scope and release decisions. |
| **Reports to** | The agent above this one in the hierarchy, or `owner`. It coordinates the agent's work. It approves the agent's work only when Approval says so. |
| **Escalation** | Sending a big or critical decision up to the owner, whatever the reporting line. |
| **Responsible agent** | The one agent that owns a deliverable. Every deliverable has exactly one. |
| **Working document** | A deliverable marked `none` for approval, such as a backlog or status page. It is tracked but never approved. |
| **Access rule** | Every agent can read everything in the host project. It can write only to its department's output folder and its own write scope. |

## Permissions

| Term | Meaning |
|---|---|
| **Permission** | One of the eight things an agent may do: `read_docs`, `write_docs`, `write_code`, `run_commands`, `web_research`, `create_assets`, `write_tests` or `execute_tests`. Agents get only what their work needs. |
| **Write scope** | Extra paths an agent may write to beyond its department's output folder, such as `src/`. Requires `write_code`, `create_assets` or `write_tests`. |
| **Command allowlist** | The commands an agent with `run_commands` or `execute_tests` may run. |

## Workflow

| Term | Meaning |
|---|---|
| **Standard workflow** | The ten steps every agent follows: receive the assignment, read the docs, understand requirements, identify missing information, execute, produce the deliverable, self-review, submit, incorporate feedback, and mark approved only after authorization. |
| **Approval record** | One event in `.guildforge/approvals.jsonl`: a deliverable's status (`working`, `submitted`, `needs-input`, `approved` or `rejected`), the responsible agent, the approver, a reason and a time. Only the engine writes these. A `both` deliverable the Reviewer has passed stays `submitted`, with the Reviewer as the approver, until the owner decides. |

## Context and interviews

| Term | Meaning |
|---|---|
| **Context** | What every agent is given before it works: the owner's decisions, the files in `docs/context/`, the files listed in `guildforge.toml`, and Claude Code's memory of the project as background. |
| **Decision** | An interview answer or a note from the owner, saved in `docs/context/decisions.md` by `guildforge remember`. Agents follow it. It is not an approval of a deliverable. |
| **Interview** | Questions an agent asks the owner before working, each with 3 to 4 options and the recommended one first. The owner may pick another or answer in their own words. |

## System parts

| Term | Meaning |
|---|---|
| **Host project** | A repository that installs GuildForge and holds its own team, such as a game repo. |
| **Starter studio team** | The game studio team that ships with GuildForge. `guildforge init` copies it into a host project, and the host then owns that copy. |
| **Example host** | `examples/studio/`, a host project in this repo produced by `init` and used for testing. |
| **Agent definition** | The neutral Markdown file that defines one agent: `agents/<department>/<agent>.md` in the host project. It is the single source of truth for that agent. |
| **Model tier** | A host-defined model choice for a target tool, named `fast`, `balanced` or `deep`. An agent or skill can instead specify a model ID for that target tool. |
| **Skill** | A reusable set of instructions in `skills/<name>/SKILL.md` in the host project. An agent definition lists the skills that can run with that agent's permissions and approval rules. A selected skill can override the agent's model for that run. |
| **Sync** | Generating each supported tool's native agent config from the agent definitions. |
| **Target tool** | A coding tool GuildForge integrates with. Sync supports Claude Code, OpenAI Codex and OpenCode. Native agents use models available to their target tool. Native Google Antigravity support is planned. |
| **Runner** | GuildForge's own way of running agents, built on the Claude Agent SDK in Python and logged in with the existing Claude Code login. It has three modes: CLI, chat and MCP server. |
| **Orchestrator** | The main session of a target tool after the owner types `/forge` in Claude Code or `$forge` in Codex. It delegates to the synced agents and starts reviews. In Claude Code it passes on the owner's decisions; in Codex the owner's typed message is recorded directly. It is not an agent of the team and writes no deliverables. |
| **MCP server mode** | The runner exposed over the Model Context Protocol, so any target tool can call agents that run on Claude. |
| **Init** | `guildforge init`: copies the starter studio team and sets up the folders and tool configs in a host project. |
| **Guard** | `guildforge guard <agent>`: the check that blocks an agent's writes and commands outside its permissions, used as a hook. `guildforge guard-session` is the project-wide hook that makes the owner confirm each decision in Claude Code. `guildforge codex-hook` is the project-wide hook that does the guard's work in Codex. |
