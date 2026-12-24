"""The agent types that count as a reviewer, read from <define reviewer_types> in shared/definitions.llmtml."""
from __future__ import annotations

import os
from pathlib import Path


def reviewer_types(program: Path) -> tuple:
    """REPORT_REVIEW_REVIEWERS wins when set. Otherwise the lines under <define reviewer_types>, split on commas."""
    listed = os.environ.get("REPORT_REVIEW_REVIEWERS")
    if listed is None:
        lines = (program / "shared" / "definitions.llmtml").read_text().splitlines()
        start = next((i for i, line in enumerate(lines) if line.strip() == "<define reviewer_types>"), None)
        body = [] if start is None else lines[start + 1:]
        end = next((i for i, line in enumerate(body) if line.lstrip().startswith("<")), len(body))
        listed = ",".join(body[:end])
    return tuple(t.strip() for t in listed.split(",") if t.strip())
