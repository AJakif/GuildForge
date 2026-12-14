"""Grilling interviews: how an agent asks the owner, and how the answers go back to it."""

from __future__ import annotations

import json
from dataclasses import dataclass

MARKER = "INTERVIEW:"
ROUNDS = 3
MAX_QUESTIONS = 4

PROMPT = f"""\
Before you work, read the saved context given to you and the files in `docs/context/`. The owner's decisions there
are binding: follow them and do not ask about them again. Claude Code memory is background only.

Then decide how big the task is:
- **Bigger task** (a new deliverable, a major rewrite, or work that needs more than one agent): interview the owner
  before you write anything, to settle scope, approach and the choices that shape the result.
- **Small task** (a fix or an update): interview only if a decision is open and the saved context does not answer it.

The owner can say "grill me" to force an interview, or "no questions" to skip it.

To interview, write no files and end your answer with `{MARKER}` followed by a JSON array of at most
{MAX_QUESTIONS} questions, each with 3 to 4 options. Put the option you recommend first, and say in its
description why you recommend it. The owner may pick another option or answer in their own words.

{MARKER}
```json
[{{"question": "Which platform first?",
  "options": [{{"label": "PC", "description": "Recommended: fastest to test"}},
              {{"label": "Mobile", "description": "Largest audience"}},
              {{"label": "Both", "description": "Twice the testing"}}]}}]
```

You get the answers in your next task. A task may hold {ROUNDS} rounds at most: ask only what is still open, and
when no round is left, report it as missing information. Use an interview for decisions the owner can choose
between, and the missing-information line for facts you cannot offer options for. Never assume an answer."""


@dataclass
class Question:
    question: str
    options: list[tuple[str, str]]  # (label, description); the first is the recommended one


def parse_interview(text: str) -> list[Question]:
    """The questions after the last INTERVIEW: marker, or [] if there is none that reads."""
    at = text.rfind(MARKER)
    if at < 0:
        return []
    rest = text[at + len(MARKER):].lstrip(" \t\r\n*`")
    if rest.startswith("json"):
        rest = rest[4:].lstrip()
    try:
        data, _ = json.JSONDecoder().raw_decode(rest)
    except ValueError:
        return []
    if not isinstance(data, list):
        return []
    questions = []
    for item in data[:MAX_QUESTIONS]:
        if not isinstance(item, dict) or not str(item.get("question") or "").strip():
            return []
        options = []
        for o in item.get("options") or []:
            if isinstance(o, str):
                options.append((o.strip(), ""))
            elif isinstance(o, dict) and str(o.get("label") or "").strip():
                options.append((str(o["label"]).strip(), str(o.get("description") or "").strip()))
        if len(options) < 2:
            return []
        questions.append(Question(str(item["question"]).strip(), options[:4]))
    return questions


def answered_task(task: str, pairs: list[tuple[str, str]], round_number: int) -> str:
    """The original task with the interview so far attached."""
    lines = [task, "", f"Interview rounds used: {round_number} of {ROUNDS}. The owner answered:"]
    lines += [f"- {q} -> {a}" for q, a in pairs]
    return "\n".join(lines)
