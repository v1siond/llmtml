#!/usr/bin/env python3
"""SubagentStart hook: hands a reviewer agent hooks/load_reviewer_skills.llmtml to run before it reviews.

The script holds no logic of the program. It prints the .llmtml files as context for the agent that starts.
Every other agent and event passes with no output.
"""
from __future__ import annotations

import json, os, sys
from pathlib import Path

PROGRAM = Path(os.environ.get("REPORT_REVIEW_PROGRAM") or Path(__file__).resolve().parents[1])
FILES = ("shared/definitions.llmtml", "processes/reviewer_skills_process.llmtml", "hooks/load_reviewer_skills.llmtml")
REVIEWERS = tuple(t for t in (os.environ.get("REPORT_REVIEW_REVIEWERS") or
                              "goldfish-codebase,goldfish-comprehension,goldfish-concept,goldfish-critic,goldfish-readiness").split(",") if t)


def main(data: dict) -> int:
    if data.get("hook_event_name") != "SubagentStart" or data.get("agent_type") not in REVIEWERS:
        return 0
    missing = [str(PROGRAM / name) for name in FILES if not (PROGRAM / name).is_file()]
    if missing:
        context = f"Program file missing: {', '.join(missing)}. Say so in your report."
    else:
        program = "\n\n".join(f"# {name}\n{(PROGRAM / name).read_text()}" for name in FILES)
        context = f"Run this program first, line by line, from the top of the hook, before you review anything.\n\n{program}"
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "SubagentStart", "additionalContext": context}}))
    return 0


if __name__ == "__main__":
    sys.exit(main(json.load(sys.stdin)))
