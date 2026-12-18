"""The team model: departments, agents, deliverables and permissions."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import PurePosixPath

OWNER = "owner"
MODEL_TARGETS = ("claude-code", "codex", "opencode")
MODEL_TIERS = ("fast", "balanced", "deep")
SKILL_PREFIX = "guildforge-skill--"

PERMISSIONS = (
    "read_docs",
    "write_docs",
    "write_code",
    "run_commands",
    "web_research",
    "create_assets",
    "write_tests",
    "execute_tests",
)

# Approval values an agent may use as its default.
AGENT_APPROVALS = ("lead", "owner", "both")
# A deliverable may also be a working document.
DELIVERABLE_APPROVALS = AGENT_APPROVALS + ("none",)

APPROVAL_LABELS = {
    "lead": "Lead decides: the agent you report to approves it",
    "owner": "Pause for the owner: the human owner approves it",
    "both": "Both: the agent you report to reviews it, then the owner approves it",
    "none": "Working document: tracked, never approved",
}

WRITE_PERMISSIONS = ("write_docs", "write_code", "create_assets", "write_tests")
SCOPE_PERMISSIONS = ("write_code", "create_assets", "write_tests")
COMMAND_PERMISSIONS = ("run_commands", "execute_tests")


@dataclass
class Deliverable:
    path: str  # relative to the department's output folder; a trailing "/" means a folder
    approval: str | None = None  # None means the agent's default

    @property
    def is_folder(self) -> bool:
        return self.path.endswith("/")


@dataclass
class ModelChoice:
    tier: str | None = None
    models: dict[str, str] = field(default_factory=dict)

    def resolve(self, target: str, catalog: dict[str, dict[str, str]]) -> str | None:
        return self.models.get(target) or catalog.get(target, {}).get(self.tier or "")


@dataclass
class Skill:
    name: str
    source: str
    description: str
    body: str
    model: ModelChoice = field(default_factory=ModelChoice)

    def invocation(self, agent: Agent) -> str:
        return f"{SKILL_PREFIX}{agent.name}--{self.name}"

    def instructions(self) -> str:
        return (f"\n## Selected skill: {self.name}\n"
                f"Skill source: `{self.source}`. Resolve supporting paths relative to its directory. "
                "Apply these instructions within the agent's permissions and approval rules.\n\n"
                f"{self.body}")


@dataclass
class Agent:
    name: str
    department: str
    position: str
    role: str
    reports_to: str
    approval: str
    permissions: list[str]
    deliverables: list[Deliverable]
    write_scope: list[str] = field(default_factory=list)
    commands: list[str] = field(default_factory=list)
    body: str = ""  # Markdown: tasks and notes
    source: str = ""  # file the agent was loaded from
    model: ModelChoice = field(default_factory=ModelChoice)
    skills: dict[str, Skill] = field(default_factory=dict)

    def approval_for(self, deliverable: Deliverable) -> str:
        return deliverable.approval or self.approval


@dataclass
class Department:
    name: str
    purpose: str
    output_folder: str
    lead: str
    body: str = ""
    source: str = ""


@dataclass
class Team:
    departments: dict[str, Department]
    agents: dict[str, Agent]
    model_catalog: dict[str, dict[str, str]] = field(default_factory=dict)

    def model_for(self, agent: Agent, target: str, skill: Skill | None = None) -> str | None:
        override = skill.model.resolve(target, self.model_catalog) if skill else None
        return override or agent.model.resolve(target, self.model_catalog)

    def invoked_agent(self, name: str | None) -> Agent | None:
        if not isinstance(name, str):
            return None
        if name.startswith(SKILL_PREFIX):
            agent_name, _, skill_name = name.removeprefix(SKILL_PREFIX).partition("--")
            agent = self.agents.get(agent_name)
            return agent if agent and skill_name in agent.skills else None
        return self.agents.get(name)

    def department_of(self, agent: Agent) -> Department:
        return self.departments[agent.department]

    def writable_paths(self, agent: Agent) -> list[str]:
        """Folders the agent may write to, relative to the host root, each ending in '/'."""
        paths = [_folder(self.department_of(agent).output_folder)]
        paths += [_folder(p) if not PurePosixPath(p).suffix else p for p in agent.write_scope]
        return paths

    def deliverable_paths(self, agent: Agent) -> list[tuple[str, Deliverable]]:
        """(host-relative path, deliverable) pairs for the agent."""
        base = _folder(self.department_of(agent).output_folder)
        return [(base + d.path, d) for d in agent.deliverables]

    def find_deliverable(self, path: str) -> tuple[Agent, Deliverable] | None:
        """The responsible agent and deliverable for a host-relative file path."""
        path = normalize(path)
        for agent in self.agents.values():
            for full, d in self.deliverable_paths(agent):
                if (d.is_folder and path.startswith(full)) or path == full:
                    return agent, d
        return None


def _folder(p: str) -> str:
    p = normalize(p)
    return p if p.endswith("/") else p + "/"


def normalize(p: str) -> str:
    p = p.replace("\\", "/")
    while p.startswith("./"):
        p = p[2:]
    return p
