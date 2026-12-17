# AGENTS.md

This file is for any coding agent working in this repo: Claude Code, Codex, OpenCode, Antigravity or another tool.

## What this repo is

GuildForge is a Python package. It lets a game project define a team of AI agents once, organized into departments with leads, and use that team from Claude Code, Codex, OpenCode and Antigravity. It also runs the agents itself through the Claude Agent SDK, as a CLI, an interactive chat or an MCP server. See [README.md](README.md) for the overview and [GLOSSARY.md](GLOSSARY.md) for the terms.

**Status:** early development. The engine lives in `src/guildforge/`, the starter studio team in `src/guildforge/templates/studio/`, and tests in `tests/`. `examples/studio/` is a host project made with `guildforge init`. Run the tests with `pytest`.

## Where decisions live

- `docs/sessions/`: notes from planning sessions.
- `docs/adr/`: one decision record per architectural decision. Read every ADR before proposing a design.
- `docs/open-questions.md`: what is still undecided.

`docs/` is git-ignored and exists only in the owner's local copy. If it's missing, ask the owner for the context instead of guessing.

## Working rules

1. **Plan before building.** When asked to build or change something, first read GLOSSARY.md, docs/adr/ and the relevant code. Then present a full plan and wait for the owner's explicit approval. Silence or a vague reply is not approval.
2. **Don't reopen recorded decisions.** If an ADR settles something, follow it. If you think it's wrong, say so and propose a new ADR. Don't quietly do something different.
3. **Keep the engine generic in content.** Department and role definitions belong to the host project, such as a game repo, not to GuildForge.
4. **Use the glossary terms.** Use the terms exactly as GLOSSARY.md defines them, and add new terms there when you introduce them.
5. **Browser testing.** Agents may use the browser extension for testing when it is available. Ask the owner for permission before the first use; once approved, continue using it without asking again.
