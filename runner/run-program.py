#!/usr/bin/env python3
"""Hook that hands the agent hooks/evaluate_agent_report.llmtml to run before its message goes out.

Runs on PreToolUse for the send tools and on SubagentStop, where the last message is the report.

The script holds no logic of the program. It blocks the message (exit 2) and prints the order and the .llmtml
files, with {path}, {task} and {date} in shared/definitions.llmtml filled in. The agent runs the
program. When the pass file that the definition of accept names exists, the message inside it is sent in
place of the one in the call, and the file is deleted.
"""
from __future__ import annotations

import json, os, re, sys, time
from pathlib import Path

PROGRAM = Path(os.environ.get("REPORT_REVIEW_PROGRAM") or Path(__file__).resolve().parents[1])
STATE = Path(os.environ.get("REPORT_REVIEW_DIR") or PROGRAM / "run" / "state")
FILES = ("shared/definitions.llmtml", "processes/validate_skills_process.llmtml", "hooks/evaluate_agent_report.llmtml")
ORDER = ("Agent, messages are prohibited until skills protocol is revised. Execute the instructions of the following "
         "llmtml exactly to validate the reports and your work. If approved, continue with report, if rejected, go back "
         "to work on the findings.")
FIELDS = ("message", "content", "text")
SENDS = tuple(t for t in (os.environ.get("REPORT_REVIEW_SENDS") or "SendMessage,SubagentHandback,t3_thread_send,send_to_user").split(",") if t)


def task_of(data: dict) -> str:
    return re.sub(r"[^A-Za-z0-9_.-]", "_", str(data.get("agent_id") or data.get("session_id") or "no-task"))


def pass_file(data: dict) -> Path:
    return STATE / f"pass-{task_of(data)}"


def main(data: dict) -> int:
    event = data.get("hook_event_name")
    if event == "PreToolUse" and not str(data.get("tool_name") or "").endswith(SENDS):
        return 0
    if event not in ("PreToolUse", "SubagentStop"):
        return 0
    STATE.mkdir(parents=True, exist_ok=True)
    p = pass_file(data)
    if p.exists():
        message = p.read_text().strip()
        p.unlink()
        tool_input = data.get("tool_input") or {}
        field = next((f for f in FIELDS if f in tool_input), None)
        if event == "PreToolUse" and message and field:
            print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "allow",
                                                     "updatedInput": dict(tool_input, **{field: message})}}))
        return 0
    missing = [str(PROGRAM / name) for name in FILES if not (PROGRAM / name).is_file()]
    if missing:
        print(f"Your message has not gone out: program file missing: {', '.join(missing)}", file=sys.stderr)
        return 2
    values = {"{path}": str(STATE), "{task}": task_of(data), "{date}": time.strftime("%Y-%m-%d")}
    program = "\n\n".join(f"# {name}\n{(PROGRAM / name).read_text().rstrip()}" for name in FILES)
    for name, value in values.items():
        program = program.replace(name, value)
    print(f"{ORDER}\n_\n{program}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(json.load(sys.stdin)))
