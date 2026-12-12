[← Back to README](../../README.md) · [Studio team](../studio-team.md)

# 🎲 Game Design

Owns gameplay mechanics, systems, player progression, level design, narrative structure, game rules and player interaction requirements.

**Lead:** `lead-game-designer` · **Output folder:** `docs/game_design/`

| Agent | Position | Role | Reports to | Approval | Key deliverables |
|---|---|---|---|---|---|
| `lead-game-designer` ★ | Lead Game Designer | Game Design Department Leadership | `game-producer` | `owner` | Game Design Document, design standards and priorities |
| `gameplay-designer` | Game Designer | Core Gameplay Design | `lead-game-designer` | `lead` | Core gameplay ², mechanics, feature design documents |
| `systems-designer` | Systems Designer | Gameplay Systems and Balancing | `lead-game-designer` | `lead` | Systems design, progression model ², economy design ², balancing data |
| `level-designer` | Level Designer | Level and Environment Gameplay Design | `lead-game-designer` | `lead` | Level design overview ², layouts, encounter designs, greybox specs |
| `narrative-designer` | Narrative Designer | Interactive Narrative Design | `lead-game-designer` | `lead` | Narrative bible ², story structure ², quest design |
| `game-writer` | Game Writer / Narrative Writer | Game Content Writing | `narrative-designer` | `lead` | Dialogues, quest text, character profiles ², tutorial content |
| `ui-ux-game-designer` | UX / Game Interface Designer | Gameplay Interface and Player Interaction Design | `lead-game-designer` | `lead` | User flows, wireframes, HUD specs, player experience changes ² |

★ Department lead

² Major decisions: approval is `both`, so the reviewer checks it and then you decide.

The full tasks and deliverables are in the [agent definitions](../../src/guildforge/templates/studio/agents/game_design/).
