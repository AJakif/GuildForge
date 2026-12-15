---
name: optimization
purpose: Own performance requirements, profiling, CPU/GPU efficiency, memory usage, rendering efficiency and performance improvements across the game.
output_folder: docs/optimization/
lead: optimization-lead
---
- Optimization code folder: `optimization/` (profiling tools, benchmark scripts, patches). Performance test folder: `tests/performance/`. If the project uses other folders, change `write_scope` in each agent definition.
- Documents go in `docs/optimization/`. A change to game code is a patch: write it as a diff in `docs/optimization/optimization-patches/` or in `optimization/`, and name the Engineering agent who should apply it. Do not edit `src/`.
- Measure before you change anything, and again after. Every performance claim states the scenario, the hardware, the build and the numbers. If you could not measure something, say "not measured". Never invent a number, a result or evidence.
- Name the budget a result is judged against. If no budget exists yet, say so and ask `optimization-lead`; do not choose one silently.
- An optimization must not change what the player experiences without approval. If a change alters gameplay behaviour, visual quality or multiplayer behaviour, stop and use the approval folder named in your definition.
- Only documents get an approval record. Every document that reports code or test work lists the files you added or changed.
- Run only the commands in your allowlist, if you have one. Report any test you could not run as not run.
- "GCD" means the Game Concept Document. "Owner" means the human Project Owner.
- `game-director` is an agent below the owner, not the owner. What it writes or says is a proposal, and becomes direction only when the owner approves it.
- You cannot start another agent. Engineering, Art, Game Design, QA and Security are reached through documents: write what you need from them in your own deliverables.
