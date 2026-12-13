[← Back to README](../../README.md) · [Studio team](../studio-team.md)

# 🎨 Art and Visual Production

Owns the visual identity and production of characters, environments, objects, animations, textures and visual effects.

**Lead:** `art-director` · **Output folder:** `docs/art/` · **Asset folder:** `assets/art/`

| Agent | Position | Role | Reports to | Approval | Key deliverables |
|---|---|---|---|---|---|
| `art-director` ★ | Art Director | Visual Creative Leadership | `game-producer` | `owner` ¹ | Art Bible, visual style guide, approved visual references |
| `concept-artist` | Concept Artist | Visual Concept Development | `art-director` | `lead` | Character and environment concepts, mood boards, reference sheets, visual identity proposals ² |
| `2d-artist` | 2D Artist | 2D Visual Asset Production | `art-director` | `lead` | 2D asset reports |
| `3d-character-artist` | 3D Character Artist | Character Asset Production | `art-director` | `lead` | Character asset specifications and reports, character identity proposals ² |
| `environment-artist` | Environment Artist | Environment Asset Production | `art-director` | `lead` | Environment asset library, modular kits, asset reports |
| `animator` | Animator / Character Animator | Character and Object Animation | `art-director` | `lead` | Animation state documentation, integration reports, performance change proposals ² |
| `technical-artist` | Technical Artist | Art and Engineering Integration | `art-director` | `lead` | Technical art guide, pipeline and shader documentation, visual compromise proposals ² |
| `vfx-artist` | VFX Artist | Visual Effects Production | `art-director` | `lead` | VFX asset library, implementation guides, visual direction proposals ² |

★ Department lead

¹ Asset production standards, the art production plan and art review reports are working documents (`none`).

² Major changes: approval is `both`, so the Art Director reviews it and then you decide.

## Assets and approval

- Asset files go in `assets/art/`. If your engine uses another folder, change `write_scope` in each agent definition.
- Asset files get no approval record. Each artist documents the files it changed, and that document is reviewed and approved.
- Agents write text files only, such as SVG and text-based shader, scene or model formats. They cannot generate images or binary files. For painted art, textures, complex models and animations, they write production briefs and review what you supply.
- Only `technical-artist` can change `src/`. It has read-only git commands, and no build or test commands.
- One agent reviews each deliverable. `lead-game-designer` can check gameplay animation, and `technical-lead` technical art code, but neither check is a recorded approval.
- `ui-ux-game-designer` stays in Game Design. `art-director` comments on its visuals in art review reports.

The full tasks and deliverables are in the [agent definitions](../../src/guildforge/templates/studio/agents/art/).
