[← Back to README](../../README.md) · [Studio team](../studio-team.md)

# 🎧 Audio

Owns sound effects, background music, environmental audio, voice production and audio integration.

**Lead:** `audio-lead` · **Output folder:** `docs/audio/` · **Asset folder:** `assets/audio/`

| Agent | Position | Role | Reports to | Approval | Key deliverables |
|---|---|---|---|---|---|
| `audio-lead` ★ | Audio Lead / Audio Director | Audio Department Leadership | `game-producer` | `owner` ¹ | Audio Bible, audio style guide |
| `sound-designer` | Sound Designer | Sound Effects Production | `audio-lead` | `lead` | Sound effect library, combat, ambience and UI audio, SFX implementation guide |
| `composer` | Composer / Music Producer | Original Music Production | `audio-lead` | `lead` | Soundtrack, tracks and loops, music implementation notes, main theme and musical identity proposals ² |
| `voice-director` | Voice Director | Voice Performance Direction | `audio-lead` | `lead` | Casting specifications, recording scripts, voice review reports, voice direction guide and character voice proposals ² |
| `voice-actor` | Voice Actor | Character Voice Performance | `voice-director` | `lead` | Recording and session reports, alternate performances, character voice identity ² |

★ Department lead

¹ The audio asset list, production plan, review reports and decision log are working documents (`none`).

² Major decisions: approval is `both`, so the agent it reports to reviews it and then you decide.

## Assets and approval

- Audio files go in `assets/audio/`. If your engine uses another folder, change `write_scope` in each agent definition.
- Audio files get no approval record. Each agent documents the files it changed, and that document is reviewed and approved.
- Agents write text files only. They cannot generate, record, edit or hear audio. They write briefs, specifications and scripts, and judge what you supply from file details and listening notes.
- `voice-actor` does not speak. It prepares line readings and performance notes for a human actor or an authorized voice tool.
- Voices need authorization. Agents do not clone or imitate a real person, and do not use an AI voice without an authorized voice and recorded consent. These are instructions to the agents, not something the engine checks.
- `game-director` can recommend on audio direction, but only your approval counts.

The full tasks and deliverables are in the [agent definitions](../../src/guildforge/templates/studio/agents/audio/).
