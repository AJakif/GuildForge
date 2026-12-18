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

## Choose models for agents and skills

In `guildforge.toml`, each `[models.<target>]` table maps model tiers to model IDs. The Runner and Claude Code use `models.claude-code`. Codex uses `models.codex`. OpenCode uses `models.opencode` with `provider/model` IDs from providers configured in OpenCode.

```toml
[models.claude-code]
fast = "haiku"
balanced = "sonnet"
deep = "opus"
```

Set `model_tier` and optional per-tool overrides in the agent definition's YAML frontmatter. Declare each skill there and put its instructions in `skills/<name>/SKILL.md`, with matching `name` and a `description` in its frontmatter.

```yaml
model_tier: balanced
models:
  codex: gpt-6.2-sol
skills:
  qa-log-summary:
    model_tier: fast
  qa-regression-analysis:
    model_tier: deep
```

GuildForge uses the skill's model if it resolves for the target tool, then the agent's model, then the tool's own default. At either level, an explicit model ID in `models` takes precedence over the model tier. Use an empty mapping such as `qa-log-summary: {}` to declare a skill that inherits the agent's model.

```sh
guildforge run qa-tester "Summarize the test logs in docs/qa/" --skill qa-log-summary
```

After `guildforge sync`, you can ask the Orchestrator to use the skill by name. You can also invoke it directly with `/guildforge-skill--qa-tester--qa-log-summary` in Claude Code or OpenCode, or `$guildforge-skill--qa-tester--qa-log-summary` in Codex, followed by the task. Skills follow the same permissions and approval behavior as the responsible agent in that tool. Antigravity can use the Runner from its terminal.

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
| `--skill <name>` | `run` | Runs a skill declared by the agent, with its model override when configured. |
| `--all` | `status` | Includes working documents and decided items. |
| `--reason "<text>"` | `approve` (optional), `reject` (required) | Records why. |

See [how approvals work](how-it-works.md).
