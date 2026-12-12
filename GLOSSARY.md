# Glossary

## The five fields of an agent

Every agent in a team is described by these five fields.

| Term | Meaning |
|---|---|
| **Role** | The set of responsibilities an agent owns. |
| **Position** | The job title assigned to the agent. |
| **Task** | A specific piece of work assigned to the agent. |
| **Deliverable** | The measurable output of that work. |
| **Approval** | Who is authorized to accept or reject the deliverable: the owner, the department lead, or both. Set per agent. |

## Team structure

| Term | Meaning |
|---|---|
| **Team** | All the agents defined for one host project. |
| **Department** | A named group of agents that owns one area of work, such as design. Each department has an output folder. |
| **Lead** | The single agent at the head of a department. It assigns work within the department, reviews its members' deliverables, and reports to the owner. |
| **Owner** | The human above every department lead. Owners give final approval. There is no agent between the owner and the leads. |
| **Review mode** | When the lead is an agent's approver, this field decides whether the lead's decision is final or the work also pauses for the owner. Set per agent. |
| **Access rule** | Every agent can read all deliverables in the host project, but it can write only to its own department's output folder. |

## System parts

| Term | Meaning |
|---|---|
| **Host project** | A repository that installs GuildForge and defines its own team, such as a game repo. |
| **Agent definition** | The neutral Markdown file that defines one agent: `agents/<department>/<agent>.md` in the host project. It is the single source of truth for that agent. |
| **Sync** | Generating each supported tool's native agent config from the agent definitions. |
| **Target tool** | A coding tool that sync supports: Claude Code, OpenAI Codex, OpenCode or Google Antigravity. In a target tool, agents run on that tool's own model. |
| **Runner** | GuildForge's own way of running agents, built on the Claude Agent SDK in Python and logged in with the existing Claude Code login. It has three modes: CLI, chat and MCP server. |
| **MCP server mode** | The runner exposed over the Model Context Protocol, so any target tool can call agents that run on Claude. |
| **Init** | `guildforge init`: sets up the team folders and the configs for each tool in a host project. |
