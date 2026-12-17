[← Back to README](../README.md)

# 🎮 The studio team

The starter studio team has **10 Departments and 52 agents**. `guildforge init` copies it into your project, and from then on it is yours to edit.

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
        ux["ui-ux-game-designer"]
    end

    subgraph story["Narrative & Story"]
        lnd["lead-narrative-designer ★"]
        nar["narrative-designer"]
        wr["game-writer"]
        world["worldbuilding-specialist"]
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

    subgraph audio["Audio"]
        aul["audio-lead ★"]
        sfx["sound-designer"]
        cmp["composer"]
        vd["voice-director"]
        va["voice-actor"]
    end

    subgraph qa["QA and Playtesting"]
        qal["qa-lead ★"]
        qat["qa-tester"]
        pt["playtester"]
        compat["compatibility-tester"]
        rqa["release-qa-engineer"]
    end

    subgraph analytics["Game Analytics & Player Research"]
        anl["analytics-lead ★"]
        da["game-data-analyst"]
        pr["player-researcher"]
        uxres["ux-researcher"]
    end

    subgraph sec["Security"]
        sel["security-lead ★"]
        aps["application-security-engineer"]
        nts["network-security-engineer"]
        acs["game-security-anti-cheat-engineer"]
        stt["security-tester"]
        prv["privacy-data-security-specialist"]
    end

    subgraph opt["Optimization"]
        opl["optimization-lead ★"]
        gpe["gameplay-performance-engineer"]
        rpe["rendering-performance-engineer"]
        moe["memory-optimization-engineer"]
        noe["network-optimization-engineer"]
        pan["performance-analyst"]
    end

    owner --> gd
    gd --> ep
    gd --> gp
    gp --> lgd
    lgd --> gpd
    lgd --> sys
    lgd --> lvl
    lgd --> ux
    gp --> lnd
    lnd --> nar
    lnd --> world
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
    gp --> aul
    aul --> sfx
    aul --> cmp
    aul --> vd
    vd --> va
    gp --> qal
    qal --> qat
    qal --> pt
    qal --> compat
    qal --> rqa
    gp --> anl
    anl --> da
    anl --> pr
    anl --> uxres
    gp --> sel
    sel --> aps
    sel --> nts
    sel --> acs
    sel --> stt
    sel --> prv
    gp --> opl
    opl --> gpe
    opl --> rpe
    opl --> moe
    opl --> noe
    opl --> pan
```

★ Department lead. Arrows show who reports to whom.

## Departments

| Department | Agents | Lead |
|---|---|---|
| 🧭 [Leadership & Production](departments/leadership-production.md) | `game-director`, `executive-producer`, `game-producer` | `game-director` |
| 🎲 [Game Design](departments/game-design.md) | `lead-game-designer`, `gameplay-designer`, `systems-designer`, `level-designer`, `ui-ux-game-designer` | `lead-game-designer` |
| [Narrative & Story](departments/narrative-story.md) | `lead-narrative-designer`, `narrative-designer`, `game-writer`, `worldbuilding-specialist` | `lead-narrative-designer` |
| 🛠️ [Engineering](departments/engineering.md) | `technical-lead`, `gameplay-programmer`, `ai-programmer`, `systems-programmer`, `multiplayer-backend-programmer`, `tools-engine-programmer` | `technical-lead` |
| 🎨 [Art and Visual Production](departments/art.md) | `art-director`, `concept-artist`, `2d-artist`, `3d-character-artist`, `environment-artist`, `animator`, `technical-artist`, `vfx-artist` | `art-director` |
| 🎧 [Audio](departments/audio.md) | `audio-lead`, `sound-designer`, `composer`, `voice-director`, `voice-actor` | `audio-lead` |
| 🧪 [QA and Playtesting](departments/qa.md) | `qa-lead`, `qa-tester`, `playtester`, `compatibility-tester`, `release-qa-engineer` | `qa-lead` |
| [Game Analytics & Player Research](departments/game-analytics-player-research.md) | `analytics-lead`, `game-data-analyst`, `player-researcher`, `ux-researcher` | `analytics-lead` |
| 🔐 [Security](departments/security.md) | `security-lead`, `application-security-engineer`, `network-security-engineer`, `game-security-anti-cheat-engineer`, `security-tester`, `privacy-data-security-specialist` | `security-lead` |
| ⚡ [Optimization](departments/optimization.md) | `optimization-lead`, `gameplay-performance-engineer`, `rendering-performance-engineer`, `memory-optimization-engineer`, `network-optimization-engineer`, `performance-analyst` | `optimization-lead` |

## How a team is organized

- Every agent belongs to one department, and every department has one lead.
- Members report to their lead, directly or through another member. The other leads report to `game-producer`.
- Each agent is one Markdown file, `agents/<department>/<agent>.md`, holding its role, position, tasks, deliverables, approval and permissions.
- Existing hosts that keep their Narrative Designer and Game Writer in Game Design keep those Agent definitions when rerunning `init`.
