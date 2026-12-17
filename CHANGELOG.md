# Changelog

All notable changes to GuildForge are recorded here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow [Semantic Versioning](https://semver.org/). Before 1.0.0, a minor version may include breaking changes.

## [Unreleased]

### Added

- The Optimization department to the starter studio team: `optimization-lead` and five members for gameplay, rendering, memory, network and analysis.
- Codex sync (`targets = ["codex"]`): native agents, a `$forge` skill, per-agent write scope and command allowlists, approval records, and approving or rejecting by typing in the Codex chat.

## [0.1.0] - 2026-12-15

First release.

### Added

- The engine: a team of agents organized into departments with leads, deliverables, approvals and a review step.
- Three ways to run the team through the Claude Agent SDK: the `guildforge` CLI, an interactive chat and an MCP server.
- `guildforge init`, which sets up a host project's team folders and tool configs from the starter studio team.
- Sync of the team to Claude Code and OpenCode, with orchestration and approvals from Claude Code.
- Per-role approval values and records, permissions and write scope, and a session guard that fails closed.
- Saved context for agents, `guildforge remember`, and interviews that ask the owner questions with a recommended option.
- The starter studio team: Leadership & Production, Game Design, Engineering, Art and Visual Production, Audio, QA and Playtesting, and Security.

### Known limits

- OpenCode has no known hook to block a call or record work, so approvals there are open.
- Codex and Antigravity sync is not available yet.
- Not published to PyPI. Install from the repository.

[0.1.0]: https://github.com/AJakif/GuildForge/releases/tag/v0.1.0
