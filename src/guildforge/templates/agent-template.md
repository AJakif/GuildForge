---
# Copy this file to agents/<department>/<agent-name>.md and fill it in.
name: agent-name                 # unique, lowercase-with-dashes
# model_tier: balanced           # optional: fast | balanced | deep from guildforge.toml
# models: {claude-code: sonnet}  # optional: exact model IDs override the tier for a target
# skills: {example-skill: {model_tier: fast}}  # skills/example-skill/SKILL.md
department: department_name      # must match agents/<department>/_department.md
position: Job Title
role: The set of responsibilities this agent owns
reports_to: lead-agent-name      # the department lead or another member of it; a lead names game-producer or "owner"
approval: lead                   # lead (lead decides) | owner (pause for you) | both
# read_docs, write_docs, write_code, run_commands, web_research, create_assets, write_tests, execute_tests
permissions: [read_docs, write_docs]
write_scope: []                  # extra folders beyond docs/<department>/, e.g. [src/]. Needs write_code, create_assets or write_tests
commands: []                     # allowlisted commands, e.g. ["npm test"]. Needs run_commands or execute_tests
deliverables:                    # paths inside the department's output folder; end folders with "/"
  - example-deliverable.md
  - {path: example-working-doc.md, approval: none}   # working document: tracked, never approved
---
## Tasks

- One standing task per line.

## Notes

- Agent-specific rules and limits.
