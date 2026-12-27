"""The data the compiler works on: lines, definitions, files and the meanings a name can have."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import PurePosixPath
from typing import List, Optional, Tuple, Union

CONTENT = {
    "hook_name": "name", "process_name": "name", "rule_name": "name",
    "hook_description": "description", "process_description": "description", "rule_description": "description",
    "process_rules": "rules", "rule": "rule", "exception": "exception", "process": "process",
}


@dataclass
class Node:
    """One line of a file, with the lines indented under it. `text` leaves out the brackets of a tag and the dash
    of a line of text."""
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
    return node.text.split(" ", 1)[0].lower() if node.type == "tag" else None


def key(name: str) -> str:
    """Names ignore case, and a space is the same as an underscore."""
    return re.sub(r"[ _]+", "_", name.strip(" ")).lower()


def walk(nodes: List[Node]) -> List[Node]:
    return [found for node in nodes for found in (node, *walk(node.children))]


def output_path(path: str) -> str:
    return str(PurePosixPath(path).with_suffix(".md"))
