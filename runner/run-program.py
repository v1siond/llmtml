#!/usr/bin/env python3
"""Hook that passes hooks/evaluate_agent_report.llmtml to the agent.

Runs on PostToolUse for the send tools and on SubagentStop. It prints the order and the .llmtml files, and
the agent and its reviewer do what they say. The script holds no logic of the program.
"""
from __future__ import annotations

import json, os, sys
from pathlib import Path

PROGRAM = Path(os.environ.get("REPORT_REVIEW_PROGRAM") or Path(__file__).resolve().parents[1])
FILES = ("shared/definitions.md", "processes/validate_skills_process.llmtml", "hooks/evaluate_agent_report.llmtml")
ORDER = ("Agent, messages are prohibited until skills protocol is revised. Execute the instructions of the following "
         "llmtml exactly to validate the reports and your work. If approved, continue with report, if rejected, go back "
         "to work on the findings.")
SENDS = tuple(t for t in (os.environ.get("REPORT_REVIEW_SENDS") or "SendMessage,SubagentHandback,t3_thread_send,send_to_user").split(",") if t)


def main(data: dict) -> int:
    event = data.get("hook_event_name")
    if event == "PostToolUse" and not str(data.get("tool_name") or "").endswith(SENDS):
        return 0
    if event not in ("PostToolUse", "SubagentStop"):
        return 0
    program = "\n\n".join(f"# {PROGRAM / name}\n{(PROGRAM / name).read_text().rstrip()}" for name in FILES)
    print(f"{ORDER}\n_\n{program}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(json.load(sys.stdin)))
