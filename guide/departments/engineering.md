[← Back to README](../../README.md) · [Studio team](../studio-team.md)

# 🛠️ Engineering

Owns game architecture, gameplay implementation, technical systems, integrations, programming standards and technical stability.

**Lead:** `technical-lead` · **Output folder:** `docs/engineering/` · **Code folder:** `src/`

| Agent | Position | Role | Reports to | Approval | Key deliverables |
|---|---|---|---|---|---|
| `technical-lead` ★ | Lead Programmer / Technical Lead | Engineering Department Leadership | `game-producer` | `owner` ¹ | Technical design document, software architecture, coding standards |
| `gameplay-programmer` | Gameplay Programmer | Core Gameplay Implementation | `technical-lead` | `lead` | Feature implementation, test reports, build notes, design change proposals ² |
| `ai-programmer` | AI Programmer | NPC and Enemy Intelligence | `technical-lead` | `lead` | AI architecture, behaviour trees, state machines, behaviour change proposals ² |
| `systems-programmer` | Systems Programmer | Core Technical Infrastructure | `technical-lead` | `lead` | System interfaces, save/load, game-state infrastructure, shared libraries |
| `multiplayer-backend-programmer` ³ | Multiplayer / Backend Programmer | Online and Multiplayer Infrastructure | `technical-lead` | `lead` | Backend architecture ², API documentation, deployment instructions |
| `tools-engine-programmer` ³ | Tools / Engine Programmer | Development Tools and Engine Infrastructure | `technical-lead` | `lead` | Tools documentation, tooling proposals ² |

★ Department lead

¹ Coding standards, engineering workflow, technical risk register, architecture diagrams and code review records are working documents (`none`).

² Major decisions: approval is `both`, so the lead reviews it and then you decide.

³ Conditional: use `multiplayer-backend-programmer` only if the game needs online or multiplayer features, and `tools-engine-programmer` only if the project is complex enough for custom tooling. GuildForge has no inactive agents, so each one is told this in its notes.

## Code and approval

- Source code, tests, configuration and scripts go in `src/`. If your engine uses another folder, change `write_scope` in each agent definition.
- Code files get no approval record. Each programmer documents the files it changed, and that document is reviewed and approved.
- One agent reviews each deliverable. `lead-game-designer` can check gameplay and AI behaviour in its design review reports, but that is not a recorded approval.
- No engine is chosen yet, so the agents have no build or test commands, only read-only git commands (and `gh pr view` and `gh pr diff` for the lead). Add your own to `commands`. A test command runs code the agents wrote, which the guard cannot restrict.

The full tasks and deliverables are in the [agent definitions](../../src/guildforge/templates/studio/agents/engineering/).
