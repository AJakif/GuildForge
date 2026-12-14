[← Back to README](../../README.md) · [Studio team](../studio-team.md)

# 🔐 Security

Owns game security, application security, network security, anti-cheat requirements, vulnerability assessment and player data protection.

**Lead:** `security-lead` · **Output folder:** `docs/security/` · **Code folder:** `security/` · **Test folder:** `tests/security/`

| Agent | Position | Role | Reports to | Approval | Key deliverables |
|---|---|---|---|---|---|
| `security-lead` ★ | Security Lead / Security Engineer | Security Department Leadership | `game-producer` | `owner` ¹ | Security policy and architecture, risk exceptions, threat model, remediation plan |
| `application-security-engineer` | Application Security Engineer | Application and Code Security | `security-lead` | `lead` ² | Application security review, secure coding guidelines, code and dependency findings |
| `network-security-engineer` | Network Security Engineer | Network and Server Security | `security-lead` | `lead` ² | Network review, server security requirements, network threat assessment and test report |
| `game-security-anti-cheat-engineer` | Game Security / Anti-Cheat Engineer | Gameplay Integrity and Anti-Cheat | `security-lead` | `lead` ³ | Integrity threat model, anti-cheat requirements, cheat risk assessment |
| `security-tester` | Security Tester | Security Testing and Vulnerability Validation | `security-lead` | `lead` ⁴ | Test plan and cases, vulnerability reports, regression results |
| `privacy-data-security-specialist` | Privacy / Data Security Specialist | Player Data Protection | `security-lead` | `owner` ⁵ | Data inventory and flow map, privacy risks, retention guidelines, privacy review |

★ Department lead

¹ The threat model, security assessment, remediation plan and review log are working documents (`none`).

² Critical risks go in `critical-risks/`: approval is `both`, so `security-lead` reviews them and then you decide.

³ Countermeasures that materially affect players go in `player-impact-countermeasures/` (`both`).

⁴ High-impact testing is requested in `high-impact-test-requests/` (`both`) before it is run.

⁵ The privacy review report is `both`: `security-lead` does the technical review first.

## Authorized testing

- Record what may be tested, such as `guildforge remember "Security tests may target http://localhost:8080 only"`.
- **This limit is a rule in the agents' prompts, and GuildForge does not enforce it.** The guard checks which command runs, not what it targets.
- The agents may run only `git` commands until you add others to `commands` in their definitions. Include the target in the entry, and remember that extra arguments are still allowed.

## Testing and approval

- Security agents write defensive code in `security/` and tests in `tests/security/`. They do not edit game code: fixes go to Engineering.
- Code and test files get no approval record. Each agent documents the files it changed, and that document is reviewed and approved.
- Only you accept a risk or grant an exception.
- Privacy documents are not legal advice.

The full tasks and deliverables are in the [agent definitions](../../src/guildforge/templates/studio/agents/security/).
