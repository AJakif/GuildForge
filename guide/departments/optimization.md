[← Back to README](../../README.md) · [Studio team](../studio-team.md)

# ⚡ Optimization

Owns performance requirements, profiling, CPU/GPU efficiency, memory usage, rendering efficiency and performance improvements across the game.

**Lead:** `optimization-lead` · **Output folder:** `docs/optimization/` · **Code folder:** `optimization/` · **Test folder:** `tests/performance/`

| Agent | Position | Role | Reports to | Approval | Key deliverables |
|---|---|---|---|---|---|
| `optimization-lead` ★ | Performance Engineering Lead / Optimization Lead | Performance Engineering Leadership | `game-producer` | `owner` ¹ | Performance requirements and budget, optimization strategy and roadmap, benchmark standards, profiling reports, change log |
| `gameplay-performance-engineer` | Gameplay Performance Engineer | Gameplay Logic Optimization | `optimization-lead` | `lead` ² | Gameplay profiling and optimization reports, patches, benchmarks, recommendations |
| `rendering-performance-engineer` | Rendering Engineer | Graphics and Rendering Optimization | `optimization-lead` | `lead` ³ | Rendering performance and shader reports, rendering budget, benchmarks |
| `memory-optimization-engineer` | Memory Optimization Engineer | Memory and Resource Optimization | `optimization-lead` | `lead` | Memory profiling and optimization reports, asset memory budget, benchmarks |
| `network-optimization-engineer` | Network Optimization Engineer | Online Performance Optimization | `optimization-lead` | `lead` ⁴ | Network profiling and optimization reports, latency benchmark, bandwidth analysis |
| `performance-analyst` | Performance Analyst | Performance Profiling and Analysis | `optimization-lead` | `lead` ⁵ | Analysis and regression reports, benchmark datasets, frame-time analysis, verification report |

★ Department lead

¹ Requirements, budget, strategy and roadmap are approved by you. You asked for Technical Lead approval of engineering changes and Game Director approval of creative changes: they can only recommend. The benchmark standard, profiling reports and change log are working documents (`none`).

² Optimizations that change gameplay behaviour go in `gameplay-behaviour-changes/` (`both`).

³ Major visual compromises go in `visual-compromises/` (`both`).

⁴ Only for online or multiplayer games. Changes that affect multiplayer behaviour go in `multiplayer-behaviour-changes/` (`both`).

⁵ Critical findings that affect a release decision go in `critical-findings/` (`both`).

## Patches and game code

- Optimization agents write profiling tools and patches in `optimization/` and `docs/optimization/optimization-patches/`, and tests in `tests/performance/`. They do not edit game code: Engineering applies the patches.
- Add your profiler or benchmark command to `commands` in the agent definitions. Only `git` commands are allowed until you do.
- Every claim comes with before and after numbers, the scenario and the hardware. Anything that could not be measured is reported as not measured.

The full tasks and deliverables are in the [agent definitions](../../src/guildforge/templates/studio/agents/optimization/).
