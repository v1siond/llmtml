# llmtml

Pseudo code for agent instructions. We use it for hooks and processes today, and the skills move to it later.

A tag names a step and indentation nests it:

```
<if "is this a report message?" is true and you're not a reviewer>
  <validate_skills_process>
<if not report message or reviewer>
  <accept and finish hook>
```

The syntax isn't fixed yet. `framework.md` describes the language and has the full example.

## Layout

```
framework.md   the language, with the report hook as its example
shared/        definitions used by more than one program
processes/     processes a hook can call
hooks/         the hooks
runner/        the script that runs the report hook, and its tests
reviews/       reviews of the language and the script, by date
```

## Report hook

`hooks/evaluate_agent_report.llmtml` reviews an agent's report before its manager gets it. `runner/report-review.py` reads the `.llmtml` files, starts a reviewer agent and applies its verdict.

If the reviewer hangs for 4 minutes or the script crashes, the message goes through and the error is logged.

## Tests

```
cd runner/tests
python3 -B -m unittest test_report_review
```

The reviewer is stubbed, so they run offline.

## Changes

The script runs the `.llmtml` files, so when you edit one, update `framework.md` too. Send changes as a PR.
