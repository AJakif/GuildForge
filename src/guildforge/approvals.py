"""Approval records: an append-only JSONL log in .guildforge/approvals.jsonl."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path

from .model import OWNER, normalize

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


class ApprovalError(Exception):
    pass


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

    def decide(self, path: str, approve: bool, reason: str = "", by: str = OWNER) -> Record:
        """Record the owner's decision on a submitted deliverable."""
        path = normalize(path)
        cur = self.current().get(path)
        if cur is None:
            raise ApprovalError(f"no record for {path}. Run 'guildforge status' to see what is waiting.")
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
