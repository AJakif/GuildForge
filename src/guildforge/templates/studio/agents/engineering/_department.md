---
name: engineering
purpose: Own game architecture, gameplay implementation, technical systems, integrations, programming standards and technical stability.
output_folder: docs/engineering/
lead: technical-lead
---
- Code folder: `src/`. If the project uses a game-engine directory instead, change `write_scope` in each agent definition.
- Documents go in `docs/engineering/`. Source code, tests, configuration and scripts go in `src/`.
- Only documents get an approval record. Every document that reports code work lists the files you added or changed.
- "GCD" means the Game Concept Document. "Owner" means the human Project Owner.
- `game-director` is an agent below the owner, not the owner. What it writes or says is a proposal, and becomes direction only when the owner approves it.
- You cannot start another agent. Game Design, Art, Audio, QA, Security and Optimization are reached through documents: write what you need from them in your own deliverables.
- You may run only the commands in your allowlist. Report any build or test you could not run as not run.
