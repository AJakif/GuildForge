"""Approval records: an append-only JSONL log in .guildforge/approvals.jsonl."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path

from .model import OWNER, Team, normalize

STATUSES = ("working", "submitted", "needs-input", "approved", "rejected")
RECORDS = Path(".guildforge") / "approvals.jsonl"


@dataclass
class Record:
    path: str
    agent: str
    status: str
    approval: str  # lead | owner | both | none
    by: str  # who caused this event: an agent name or "owner"
    reason: str = ""
    at: str = ""
    run: str = ""  # the Claude Code subagent run that submitted it


class ApprovalError(Exception):
    pass


class NoRecord(ApprovalError):
    """Nothing was ever recorded for this path."""

    def __init__(self, path: str):
        super().__init__(f"no record for {path}. Run 'guildforge status' to see what is waiting.")
        self.path = path


def explain_no_record(team: Team, path: str) -> str:
    """Why PATH has no record, and what to do about it."""
    found = team.find_deliverable(path)
    if not found:
        return (f"no record for {path}: it is not a listed deliverable, so it cannot be reviewed or approved. "
                "Have its author write it as one of their deliverables, or add it to their definition "
                "in agents/ and run 'guildforge sync'.")
    name = found[0].name
    return (f"no record for {path}: it is {name}'s deliverable, but no recorded run has written it. "
            f"Have {name} write it through /forge or 'guildforge run'; edits by the main session or a shell "
            f"command are not recorded. If {name} did write it, run 'guildforge sync' and start a new "
            "Claude Code session.")


class Store:
    def __init__(self, root: Path):
        self.file = Path(root) / RECORDS

    def add(self, record: Record) -> Record:
        if record.status not in STATUSES:
            raise ApprovalError(f"unknown status '{record.status}'")
        record.path = normalize(record.path)
        record.at = record.at or datetime.now(timezone.utc).isoformat(timespec="seconds")
        self.file.parent.mkdir(parents=True, exist_ok=True)
        with self.file.open("a", encoding="utf-8") as f:
            f.write(json.dumps(asdict(record), ensure_ascii=False) + "\n")
        return record

    def history(self) -> list[Record]:
        if not self.file.exists():
            return []
        out = []
        for line in self.file.read_text(encoding="utf-8").splitlines():
            if line.strip():
                out.append(Record(**json.loads(line)))
        return out

    def current(self) -> dict[str, Record]:
        """Latest record per path."""
        latest: dict[str, Record] = {}
        for r in self.history():
            latest[r.path] = r
        return latest

    def awaiting_review(self, path: str) -> Record:
        """The submission waiting for its reviewer, or an error saying why there is none."""
        path = normalize(path)
        cur = self.current().get(path)
        if cur is None:
            raise NoRecord(path)
        if cur.approval not in ("lead", "both"):
            raise ApprovalError(f"{path} has approval '{cur.approval}'; only 'lead' and 'both' are reviewed")
        if cur.status != "submitted":
            raise ApprovalError(f"{path} is '{cur.status}', not waiting for a review")
        if cur.by != cur.agent:
            raise ApprovalError(f"{path} was already reviewed by {cur.by}; it now waits for the owner")
        return cur

    def review(self, path: str, reviewer: str, approve: bool, reason: str = "") -> Record:
        """Record the reviewer's decision. The caller makes sure the reviewer is who the author reports to."""
        cur = self.awaiting_review(path)
        if reviewer == cur.agent:
            raise ApprovalError("agents may not approve their own deliverables")
        if not approve:
            status = "rejected"
        else:
            # `both`: still 'submitted', now waiting for the owner.
            status = "submitted" if cur.approval == "both" else "approved"
        return self.add(Record(path=cur.path, agent=cur.agent, status=status, approval=cur.approval,
                               by=reviewer, reason=reason))

    def decide(self, path: str, approve: bool, reason: str = "", by: str = OWNER) -> Record:
        """Record the owner's decision on a submitted deliverable."""
        path = normalize(path)
        cur = self.current().get(path)
        if cur is None:
            raise NoRecord(path)
        if cur.approval == "none":
            raise ApprovalError(f"{path} is a working document; it is never approved")
        if cur.status not in ("submitted", "needs-input", "rejected", "approved"):
            raise ApprovalError(f"{path} is '{cur.status}', not waiting for a decision")
        if by == cur.agent:
            raise ApprovalError("agents may not approve their own deliverables")
        # The owner may decide any deliverable, including `lead` ones: final authority stays with the owner.
        if not approve and not reason:
            raise ApprovalError("a rejection needs a reason (--reason)")
        return self.add(
            Record(path=path, agent=cur.agent, status="approved" if approve else "rejected",
                   approval=cur.approval, by=by, reason=reason)
        )
