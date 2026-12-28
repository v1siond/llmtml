"""Writes lines, lists and numbered steps."""
from __future__ import annotations

import re
from dataclasses import dataclass, field, replace
from typing import List, Optional, Tuple

INDENT = " " * 4


@dataclass
class Line:
    """A line of the output with its list. A note also holds the place of the meaning it belongs to."""
    text: str
    items: List[str] = field(default_factory=list)
    place: Optional[str] = None


@dataclass
class Step:
    """With `as_written` the text keeps a small letter at the beginning. With `explains` it says what its names mean."""
    text: str
    notes: List[Line] = field(default_factory=list)
    steps: List["Step"] = field(default_factory=list)
    is_condition: bool = False
    as_written: bool = False
    explains: bool = False


def text(lines: List[Line]) -> str:
    """One line is written as a paragraph with its list under it, and several lines as a list."""
    if len(lines) > 1:
        return as_list(lines)
    items = "\n".join(f"- {item}" for item in lines[0].items)
    return "\n\n".join(part for part in (lines[0].text, items) if part)


def as_list(lines: List[Line]) -> str:
    return "\n".join(bullets(lines, ""))


def list_with_notes(lines: List[Tuple[Line, List[Line]]]) -> str:
    """A list in which every line is followed by its notes, one level deeper."""
    return "\n".join(written for line, notes in lines for written in (*bullets([line], ""), *bullets(notes, INDENT)))


def steps(found: List[Step]) -> str:
    return "\n".join(numbered(found, ""))


def ended(words: str) -> str:
    """The text with a period, unless it already ends or ends in a slash, which belongs to a path."""
    return words if re.search(r"[.!?:/\\]$", words) else f"{words}."


def bullets(lines: List[Line], indent: str) -> List[str]:
    return [written for line in lines
            for written in (f"{indent}- {line.text}", *(f"{indent}{INDENT}- {item}" for item in line.items))]


def numbered(found: List[Step], indent: str) -> List[str]:
    written: List[str] = []
    for number, step in enumerate(map(on_one_line, found), 1):
        words = ended(step.text)
        written.append(f"{indent}{number}. {words[:1] if step.as_written else words[:1].upper()}{words[1:]}")
        written += bullets(step.notes, indent + INDENT) + numbered(step.steps, indent + INDENT)
    return written


def on_one_line(step: Step) -> Step:
    """A condition with one instruction reads as one sentence."""
    if not step.is_condition:
        return step
    if len(step.steps) != 1 or step.steps[0].is_condition:
        return replace(step, text=f"{step.text}:")
    single = step.steps[0]
    return replace(single, text=f"{step.text}: {single.text}", notes=step.notes + single.notes, as_written=False)
