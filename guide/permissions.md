[← Back to README](../README.md)

# 🔒 Permissions

An agent gets only the permissions its work needs, from this set:

`read_docs` · `write_docs` · `write_code` · `run_commands` · `web_research` · `create_assets` · `write_tests` · `execute_tests`

- **Write scope:** extra paths an agent may write to beyond its department's output folder, such as `src/`.
- **Command allowlist:** the commands an agent with `run_commands` or `execute_tests` may run.
- **One plain command:** no chaining, redirection, variables or brackets, and no `--output` flag, which writes a file. Other flags are not checked, so allow only commands you trust with any arguments.

## How it is enforced

| Rule | `guildforge run` | Claude Code (synced agents) |
|---|---|---|
| Tools allowed by permissions | Enforced | Enforced (`tools`) |
| Write only to own folders | Enforced (hook) | Enforced by a `guildforge guard` hook if the folder is trusted. Also stated in the prompt. |
| Only allowlisted commands | Enforced (hook) | Same as above |
| Reviewer changes nothing during `guildforge review` | Enforced (read-only tools) | Not applicable |
| Never approve own work | Enforced (records are written only by GuildForge) | Agents are denied `approve` and `reject`; the main session asks you first. `.guildforge/` writes are blocked. |

**Claude Code setup:** trust the project folder (run Claude Code in it once and accept the dialog), or Claude Code skips the hook and nothing is enforced. Keep `guildforge` on the PATH: if it is missing, the hook blocks every write and command.

**Your decisions in Claude Code:** `sync` adds a `guildforge guard-session` hook to `.claude/settings.json`. It treats `guildforge remember` like `approve` and `reject`, and blocks direct edits to `docs/context/decisions.md`.

| Who runs `guildforge approve`, `reject` or `remember` | What happens |
|---|---|
| The main session | Claude Code asks you to confirm, also in auto mode |
| A subagent, or a session started with `--agent` | Denied |
| Any session in bypass permissions mode | Denied |

This stops accidents and ordinary agent behaviour. It is not a security boundary: a deliberately disguised command could get past it. Unlike the agents' hook, it does not block anything when `guildforge` is missing from the PATH, so keep it there.

## In Codex

| Rule | Codex (synced agents) |
|---|---|
| Write only to own folders | Enforced by the `guildforge codex-hook` hook on `apply_patch` |
| Only allowlisted commands | Enforced by the same hook. Agents with no commands get no shell tool |
| Web access | **Stated in the prompt only**: Codex's web search does not pass through hooks |
| MCP and other tools you have added to Codex | **Not limited** |
| Never approve own work | `approve`, `reject` and `remember` are blocked for every agent and for the main chat, by a rule and by the hook |

**Your decisions in Codex:** you type them in the chat, as `approve <path>`, `reject <path>: <reason>` or `remember: <text>`. GuildForge's hook reads your message and records it. The whole message has to be that one command; anything else goes to Codex as usual.

Codex does not ask you to confirm these commands instead, because its auto-reviewer can answer a confirmation prompt on your behalf.

**Codex setup:** trust the project and trust the hooks, or nothing is enforced. Keep `guildforge` on the PATH: if it is missing, calls go through unchecked. Codex describes its hooks as a guardrail and not a complete enforcement boundary, and the same is true here.

In Claude Code, synced agents run on Claude Code's model. `guildforge run` always uses Claude.
