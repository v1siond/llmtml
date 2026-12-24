#!/usr/bin/env python3
"""PreToolUse hook for Write and Edit: runs hooks/reviewer_writes.llmtml.

A reviewer agent may write inside the state folder and nowhere else. Every other agent passes.
This script evaluates the program itself: an agent can't run a gate on writing when running it needs a write.
"""
from __future__ import annotations

import json, os, sys
from pathlib import Path

PROGRAM = Path(os.environ.get("REPORT_REVIEW_PROGRAM") or Path(__file__).resolve().parents[1])
STATE = Path(os.environ.get("REPORT_REVIEW_DIR") or PROGRAM / "run" / "state")
REVIEWERS = tuple(t for t in (os.environ.get("REPORT_REVIEW_REVIEWERS") or
                              "goldfish-codebase,goldfish-comprehension,goldfish-concept,goldfish-critic,goldfish-readiness").split(",") if t)
WRITES = ("Write", "Edit", "NotebookEdit")


def inside_state(path: str) -> bool:
    state = STATE.resolve()
    target = Path(path).resolve()
    return target == state or state in target.parents


def main(data: dict) -> int:
    if data.get("tool_name") not in WRITES or data.get("agent_type") not in REVIEWERS:
        return 0
    tool_input = data.get("tool_input") or {}
    path = str(tool_input.get("file_path") or tool_input.get("notebook_path") or "")
    if path and inside_state(path):
        return 0
    print(f"A reviewer writes only inside {STATE}. Report what you wanted to change as a finding in your report.", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(json.load(sys.stdin)))
