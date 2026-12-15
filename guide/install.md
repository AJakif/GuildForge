[← Back to README](../README.md)

# 📦 Install

## You need

- Python 3.11 or newer
- git
- [Claude Code](https://claude.com/claude-code), logged in. No API key is needed.

GuildForge is developed on Windows. macOS and Linux are untested.

## Add it to your game

```sh
pip install git+https://github.com/AJakif/GuildForge
cd your-game
guildforge init      # copies the starter studio team; never overwrites files
guildforge check     # validates the team
```

Then follow the section for your tool.

## Claude Code ✅

```sh
guildforge sync      # writes .claude/agents/*.md and a team section in AGENTS.md
```

Start a new Claude Code session in your project and ask for an agent by name:

> Use the game-producer agent to draft the roadmap from docs/mvp/game-concept.md

Good to know:

- Run `guildforge sync` again after you change an agent definition.
- Write and command limits are checked only if the folder is trusted and `guildforge` is on your PATH.
- Synced agents run on Claude Code's model.
- Their work is **not** recorded for approval, so `guildforge status` and `guildforge review` don't see it. Use `guildforge run` when you want the approval flow.

See [permissions](permissions.md) for what is enforced.

## OpenCode 🟡

Add `"opencode"` to `targets` in `guildforge.toml`, then run `guildforge sync`:

```toml
[sync]
targets = ["claude-code", "opencode"]
```

It writes `.opencode/agents/*.md` and a `/forge` command. OpenCode runs the agents on its own model.

| Rule | OpenCode |
|---|---|
| Write scope (`edit`) | Enforced, by the agent's `permissions` |
| Allowed commands (`shell`) | Enforced by prefix match. Chaining such as `a; b` is **not** blocked |
| Web access | Enforced |
| Records in `.guildforge/` | Enforced as an `edit` deny |
| Approval records | **Not created**: no hook equivalent was found in OpenCode's docs (checked 2026-12-15) |
| Reviews and approvals | Use `guildforge run`, or Claude Code with `/forge` |

## Codex and Antigravity 🚧

Native agents for these tools are **planned, not built yet**.

What you can use today is the command line, for example in the tool's terminal:

```sh
guildforge run game-producer "Draft the roadmap and backlog from docs/mvp/game-concept.md"
```

- The agent runs on Claude, so you still need Claude Code logged in.
- `guildforge sync` also adds a team overview to `AGENTS.md`. It lists the agents; it does not make them runnable in the tool.
- This route has not been tested inside these tools.

See the [roadmap](roadmap.md).
