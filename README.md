<div align="center">

# ⚒️ GuildForge

### Build worlds. Lead agents. Create games.

**Your own game studio of AI agents, with departments, leads and your final say.**

![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-3776AB?logo=python&logoColor=white)
![License: MIT](https://img.shields.io/badge/license-MIT-green)
![Status: early development](https://img.shields.io/badge/status-early%20development-orange)
![Built on the Claude Agent SDK](https://img.shields.io/badge/built%20on-Claude%20Agent%20SDK-D97757)

[**Meet the studio**](guide/studio-team.md) · [**Commands**](guide/commands.md) · [**How it works**](guide/how-it-works.md) · [**Roadmap**](guide/roadmap.md)

</div>

---

> Don't just use AI to write game code. Build an AI-powered studio that can plan, design, develop, test, optimize and release games.

## ✨ Why GuildForge

- 🏛️ **A studio, not a chatbot.** Agents belong to departments, report up a clear line and own their deliverables.
- 📝 **Define each agent once.** One Markdown file per agent, in your repo, yours to edit.
- ✅ **You stay in charge.** Major creative, financial, scope and release decisions wait for you.
- 🔒 **Only what the job needs.** Each agent gets its own limited permissions.
- 🔑 **No API key.** It runs on your existing Claude Code login.

## 🎮 Meet the studio

| Department | What it owns | Lead | Agents |
|---|---|---|---|
| 🧭 [Leadership & Production](guide/departments/leadership-production.md) | Direction, planning and delivery | `game-director` | 3 |
| 🎲 [Game Design](guide/departments/game-design.md) | Mechanics, systems, levels and story | `lead-game-designer` | 7 |

More departments are on the way. See the [whole team at a glance](guide/studio-team.md).

## 🚀 Quick start

```sh
pip install git+https://github.com/AJakif/GuildForge
cd your-game
guildforge init      # copy the starter studio team into agents/
guildforge check     # validate the team
guildforge sync      # generate agents for Claude Code
guildforge run game-producer "Draft the roadmap and backlog from docs/mvp/game-concept.md"
```

Then review and approve the work: see [all commands](guide/commands.md).

## 📚 Learn more

| Page | What you'll find |
|---|---|
| [Studio team](guide/studio-team.md) | Org chart, departments and roles |
| [Commands](guide/commands.md) | Every `guildforge` command with examples |
| [How it works](guide/how-it-works.md) | Approvals, access rule and project layout |
| [Permissions](guide/permissions.md) | What agents may do and how it is enforced |
| [Roadmap](guide/roadmap.md) | What works today and what comes next |
| [Development](guide/development.md) | Set up the repo and run the tests |
| [Glossary](GLOSSARY.md) | The terms GuildForge uses |

---

<div align="center">

**Early development (0.1)** · [MIT License](LICENSE)

</div>
