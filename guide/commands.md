[← Back to README](../README.md)

# ⌨️ Commands

## Set up

```sh
pip install git+https://github.com/AJakif/GuildForge
cd your-game
guildforge init          # copies the starter studio team; never overwrites files
guildforge check         # validates the team
guildforge sync          # writes agents, /forge or $forge, hooks and AGENTS.md for each target in guildforge.toml
```

## Work in Claude Code

After `guildforge sync`, type this in Claude Code:

```
/forge draft the roadmap and backlog from docs/mvp/game-concept.md
```

It delegates, reviews and asks you for decisions: see [how it works](how-it-works.md#in-claude-code).

## Run an agent

```sh
guildforge run game-producer "Draft the roadmap and backlog from docs/mvp/game-concept.md"
```

The agent runs on Claude with its permissions enforced, using your Claude Code login.

## Decide on the work

```sh
guildforge status        # what waits for a review or your decision
guildforge review docs/game_design/core-gameplay.md   # the author's reviewer checks it
guildforge approve docs/leadership_production/project-roadmap.md
guildforge reject  docs/leadership_production/project-plan.md --reason "Too long; cut to 12 weeks"
```

## Save and check context

```sh
guildforge remember "Ship on PC first."     # a note every agent will read
guildforge context                          # what agents are given
```

See [interviews and saved context](how-it-works.md#interviews).

## Options

| Option | Commands | What it does |
|---|---|---|
| `--root <folder>` | `check`, `sync`, `run`, `review`, `status`, `approve`, `reject`, `remember`, `context` | Picks the project folder. Default: the nearest folder with `agents/`. |
| `--max-turns <n>` | `run` (default 60), `review` (default 30) | Limits how long the agent works. |
| `--all` | `status` | Includes working documents and decided items. |
| `--reason "<text>"` | `approve` (optional), `reject` (required) | Records why. |

See [how approvals work](how-it-works.md).
