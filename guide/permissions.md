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
| Never approve own work | Enforced (records are written only by GuildForge) | Stated in the prompt. `.guildforge/` writes are blocked by the guard. |

**Claude Code setup:** trust the project folder (run Claude Code in it once and accept the dialog), or Claude Code skips the hook and nothing is enforced. Keep `guildforge` on the PATH: if it is missing, the hook blocks every write and command.

In Claude Code, synced agents run on Claude Code's model. `guildforge run` always uses Claude.
