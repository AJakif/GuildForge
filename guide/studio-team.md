[← Back to README](../README.md)

# 🎮 The studio team

The starter studio team has **4 departments and 24 agents** so far. `guildforge init` copies it into your project, and from then on it is yours to edit.

```mermaid
flowchart TD
    owner(["👤 You, the Owner"])

    subgraph lp["Leadership & Production"]
        gd["game-director ★"]
        ep["executive-producer"]
        gp["game-producer"]
    end

    subgraph design["Game Design"]
        lgd["lead-game-designer ★"]
        gpd["gameplay-designer"]
        sys["systems-designer"]
        lvl["level-designer"]
        nar["narrative-designer"]
        ux["ui-ux-game-designer"]
        wr["game-writer"]
    end

    subgraph eng["Engineering"]
        tl["technical-lead ★"]
        gpl["gameplay-programmer"]
        aip["ai-programmer"]
        syp["systems-programmer"]
        mp["multiplayer-backend-programmer"]
        tools["tools-engine-programmer"]
    end

    subgraph art["Art and Visual Production"]
        ad["art-director ★"]
        con["concept-artist"]
        two["2d-artist"]
        chr["3d-character-artist"]
        env["environment-artist"]
        ani["animator"]
        tec["technical-artist"]
        vfx["vfx-artist"]
    end

    owner --> gd
    gd --> ep
    gd --> gp
    gp --> lgd
    lgd --> gpd
    lgd --> sys
    lgd --> lvl
    lgd --> nar
    lgd --> ux
    nar --> wr
    gp --> tl
    tl --> gpl
    tl --> aip
    tl --> syp
    tl --> mp
    tl --> tools
    gp --> ad
    ad --> con
    ad --> two
    ad --> chr
    ad --> env
    ad --> ani
    ad --> tec
    ad --> vfx
```

★ Department lead. Arrows show who reports to whom.

## Departments

| Department | Agents | Lead |
|---|---|---|
| 🧭 [Leadership & Production](departments/leadership-production.md) | `game-director`, `executive-producer`, `game-producer` | `game-director` |
| 🎲 [Game Design](departments/game-design.md) | `lead-game-designer`, `gameplay-designer`, `systems-designer`, `level-designer`, `narrative-designer`, `game-writer`, `ui-ux-game-designer` | `lead-game-designer` |
| 🛠️ [Engineering](departments/engineering.md) | `technical-lead`, `gameplay-programmer`, `ai-programmer`, `systems-programmer`, `multiplayer-backend-programmer`, `tools-engine-programmer` | `technical-lead` |
| 🎨 [Art and Visual Production](departments/art.md) | `art-director`, `concept-artist`, `2d-artist`, `3d-character-artist`, `environment-artist`, `animator`, `technical-artist`, `vfx-artist` | `art-director` |

## How a team is organized

- Every agent belongs to one department, and every department has one lead.
- Members report to their lead, directly or through another member. The other leads report to `game-producer`.
- Each agent is one Markdown file, `agents/<department>/<agent>.md`, holding its role, position, tasks, deliverables, approval and permissions.
