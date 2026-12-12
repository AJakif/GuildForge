# GuildForge

**Build worlds. Lead agents. Create games.**

GuildForge is an agentic game development studio. It organizes specialized AI agents into departments, gives each department a lead, tracks every agent's deliverables and approvals, and coordinates game production from planning to release.

> Don't just use AI to write game code. Build an AI-powered studio that can plan, design, develop, test, optimize and release games.

## Status

**Planning. Nothing is built yet.** Design decisions are being recorded before any code is written.

## Planned shape

- **Define each agent once.** Every agent is described by a Role, Position, Task, Deliverable and Approval, plus its permissions, in one neutral Markdown file.
- **Works in many coding tools.** A sync command turns those definitions into native agent config for Claude Code, OpenAI Codex, OpenCode and Google Antigravity.
- **Departments and leads.** Agents are grouped into departments. Each department has a lead who assigns and reviews work, and the leads report to you.
- **Three ways to run agents**, all built on the Claude Agent SDK in Python:
  - CLI: `guildforge run <agent> "<task>"`
  - interactive chat: `guildforge chat`
  - MCP server: `guildforge mcp`, which lets any MCP-capable tool call the agents
- **Installs into your game project.** Run `pip install guildforge`, then `guildforge init` in your game repo. Your team definitions stay in that repo; GuildForge provides the engine.

```
your-game/
  agents/<department>/<agent>.md   ← your team, defined once
  docs/<department>/…              ← agents' deliverables
  (generated config for each tool)
```

## License

[MIT](LICENSE)
