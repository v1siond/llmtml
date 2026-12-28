"""The data the compiler works on: lines, definitions, files and the meanings a name can have."""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from pathlib import PurePosixPath
from typing import List, Optional, Tuple, Union

# Python counts signs such as ⅷ or ² as letters, and Unicode calls them numbers. They all come before this limit.
NUMBERS = "".join(sign for sign in map(chr, range(0x20000)) if unicodedata.category(sign) in ("Nl", "No"))
LETTER = rf"[^\W\d_{NUMBERS}]"

CONTENT = {
    "hook_name": "name", "process_name": "name", "rule_name": "name",
    "hook_description": "description", "process_description": "description", "rule_description": "description",
    "process_rules": "rules", "rule": "rule", "exception": "exception", "process": "process",
}


@dataclass
class Node:
    """One line of a file, with the lines indented under it. `text` leaves out the brackets of a tag and the dash
    of a line of text. A `set` line sets a value inside an action."""
    path: str
    line: int
    type: str
    text: str
    children: List["Node"] = field(default_factory=list)


class LlmtmlError(Exception):
    """A fault in a program. It stops the file it is in, and the command prints it with the file and the line."""

    def __init__(self, node: Node, text: str):
        super().__init__(f"{node.path}:{node.line}: {text}")


@dataclass
class Entry:
    """A line written under a tag, with its list and the block under it."""
    node: Node
    text: str
    items: List[str]
    children: List[Node]


@dataclass(frozen=True)
class Definition:
    """What `<define name>` says. `entries` are the lines written under it."""
    name: str
    node: Node
    entries: List[Entry]
    kind: Optional["Definition"] = None


@dataclass(frozen=True)
class Source:
    """One file of the source folder, read into lines and definitions."""
    path: str
    nodes: List[Node] = field(default_factory=list)
    definitions: List[Definition] = field(default_factory=list)


@dataclass(frozen=True)
class Variable:
    name: str


@dataclass(frozen=True)
class Conflict:
    """A name that two programs give different meanings, so a file they share can't pick one."""
    places: Tuple[str, ...]


Meaning = Union[Definition, Source, Variable, Conflict]


def content(node: Node) -> Optional[str]:
    """What a tag holds, when it is one of the tags that hold content."""
    return CONTENT.get(key(node.text)) if node.type == "tag" else None


def keyword(node: Node) -> Optional[str]:
    """The first word of a tag."""
    return small(node.text.split(" ", 1)[0]) if node.type == "tag" else None


def key(name: str) -> str:
    """Names ignore case, and a space is the same as an underscore."""
    return small(re.sub(r"[ _]+", "_", name.strip(" ")))


def small(text: str) -> str:
    """The text in small letters. We don't leave this to the language, because each one ignores case in its own way.
    For us two letters are the same one only when each is the capital or the small letter of the other, so İ, ß and ς
    are the same as no other letter."""
    return "".join(map(small_letter, text))


# A dot after a space, a slash or another dot belongs to a path, as in `../..` and `git add .`,
# and so do two dots, as in `git diff main..`.
FULL_STOP = r"(?<=[^ /\\.])(?:\.(?!\.)|\.{3,})"
SENTENCE_END = rf"(?:{FULL_STOP}|[!?])"


def without_full_stop(words: str) -> str:
    return re.sub(rf"{FULL_STOP}$", "", words)


def has_path_at_end(words: str) -> bool:
    """True when the text ends in a path that ends in a slash or in dots. A full stop after it would make another
    path."""
    return words.endswith((".", "/", "\\"))


def any_case(words: str) -> str:
    """A pattern that finds the words in small letters and in capitals."""
    return "".join(map(both_cases, words))


def both_cases(letter: str) -> str:
    one, other = small_letter(letter), capital(letter)
    return one if one == other else f"[{one}{other}]"


def small_letter(letter: str) -> str:
    return letter.lower() if letter.lower().upper() == letter else letter


def capital(letter: str) -> str:
    return letter.upper() if letter.upper().lower() == letter else letter


def walk(nodes: List[Node]) -> List[Node]:
    return [found for node in nodes for found in (node, *walk(node.children))]


def output_path(path: str) -> str:
    return str(PurePosixPath(path).with_suffix(".md"))
