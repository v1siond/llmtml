#!/usr/bin/env python3
"""Hook that hands the agent hooks/evaluate_agent_report.llmtml to run before its message goes out.

Runs on PreToolUse for the send tools and on SubagentStop, where the last message is the report.

The script holds no logic of the program. It blocks the message (exit 2) and prints the .llmtml files with the
values they leave open. The agent runs the program. On accept the agent creates the pass file and sends again;
the script deletes the pass file and lets that send through.
"""
from __future__ import annotations

import json, os, re, sys, time
from pathlib import Path

PROGRAM = Path(os.environ.get("REPORT_REVIEW_PROGRAM") or Path(__file__).resolve().parents[1])
STATE = Path(os.environ.get("REPORT_REVIEW_DIR") or PROGRAM / "run" / "state")
FILES = ("shared/definitions.llmtml", "processes/validate_skills_process.llmtml", "hooks/evaluate_agent_report.llmtml")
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
        p.unlink()
        return 0
    missing = [str(PROGRAM / name) for name in FILES if not (PROGRAM / name).is_file()]
    if missing:
        print(f"Your message has not gone out: program file missing: {', '.join(missing)}", file=sys.stderr)
        return 2
    program = "\n\n".join(f"# {name}\n{(PROGRAM / name).read_text()}" for name in FILES)
    print(f"""Your message has not gone out. Run this program first, line by line, from the top of the hook.

{program}

Values the program leaves open:
  <path> = {STATE}
  <task> = {task_of(data)}
  <date> = {time.strftime('%Y-%m-%d')}

accept: create the empty file {p}, then give your message again, as a send or as your last message (the fixed report, if the program fixed it).
reject: do not send the message. Do what the program tells you.""", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(json.load(sys.stdin)))
