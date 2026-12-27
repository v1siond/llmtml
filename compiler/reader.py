"""Reads the text of an llmtml file into lines with their blocks, and into the names it declares and loads."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import PurePosixPath
from typing import Dict, List, Optional, Tuple

CONTENT_TAGS = {"hook_name": "name", "process_name": "name", "rule_name": "name",
                "hook_description": "description", "process_description": "description",
                "rule_description": "description", "process_rules": "rules", "rule": "rule",
                "exception": "exception", "process": "process"}
PROPOSED = re.compile(r"(for each|repeat|return|takes)\b", re.I)
RESERVED = re.compile(r"(add to|define|else|if|load|start|for each|repeat|return|takes)(?![\w-])", re.I)
PLACEHOLDER = re.compile(r"\{[^{}]*\}")
ASSIGNMENT = re.compile(r"([A-Za-z][\w -]*?)\s*=(?!=)\s*(.*)$")
# The same rule as the syntax highlight in vscode/: with a space on both sides these are comparisons.
COMPARISON = re.compile(r"(?<=\s)[<>]=?(?=\s)")
COMMENT_AFTER_CODE = re.compile(r"(\s{2,}|(?<=>)\s+)#\s.*$")
QUOTED = re.compile(r'"[^"]*"|`[^`]*`')
IF = re.compile(r"(?<![\w-])if(?![\w-])", re.I)


class LlmtmlError(Exception):
    def __init__(self, path: str, line: int, message: str):
        super().__init__(f"{path}:{line}: {message}" if line else f"{path}: {message}")


@dataclass
class Node:
    path: str
    line: int
    text: str
    children: List["Node"] = field(default_factory=list)

    @property
    def is_tag(self) -> bool:
        return self.text.startswith("<")

    @property
    def is_dash(self) -> bool:
        return self.text.startswith("- ")

    @property
    def inner(self) -> str:
        """The text without the brackets of a tag or the dash of a text line."""
        if self.is_tag:
            return self.text[1:-1].strip()
        return self.text[2:].strip() if self.is_dash else self.text

    def error(self, message: str) -> LlmtmlError:
        return LlmtmlError(self.path, self.line, message)


@dataclass
class Entry:
    """One line of a block, with the list that is written under it and the block of its own."""
    node: Node
    text: str
    items: List[str] = field(default_factory=list)
    children: List[Node] = field(default_factory=list)


@dataclass(eq=False)
class Definition:
    name: str
    node: Node
    entries: List[Entry]
    kind: Optional["Definition"] = None

    @property
    def is_value(self) -> bool:
        """A value is written without a dash, and a placeholder is a value however it is written."""
        first = self.entries[0]
        return not first.node.is_dash and not first.node.is_tag or self.is_placeholder

    @property
    def is_placeholder(self) -> bool:
        return bool(PLACEHOLDER.fullmatch(self.entries[0].text))

    @property
    def list_items(self) -> List[str]:
        """The items of a value that is a list, however the list is written."""
        first = self.entries[0]
        if not self.is_value or first.items or "`" in first.text:
            return first.items if self.is_value else []
        items = [item.strip() for item in first.text.strip("[]").split(",")]
        return items if len(items) > 1 or first.text.startswith("[") else []

    @property
    def has_blocks(self) -> bool:
        """Statements with a condition or a block of their own, which don't fit inside a sentence."""
        return any(e.node.is_tag and (e.children or split_condition(e.node.inner)[1]) for e in self.entries)


@dataclass
class LoadItem:
    name: str
    new_name: str


@dataclass
class Source:
    path: str
    nodes: List[Node]
    definitions: Dict[str, Definition]

    def content(self, kind: str) -> List[Node]:
        return [n for n in self.nodes if content_kind(n) == kind]

    @property
    def title(self) -> str:
        names = [e.text for n in self.content("name") for e in entries_of(n)]
        return " ".join(names) or PurePosixPath(self.path).stem

    @property
    def only_defines(self) -> bool:
        return all(keyword(n) in ("define", "load") for n in self.nodes)


def key(name: str) -> str:
    """Names ignore case, and a space is the same as an underscore."""
    return re.sub(r"[ _]+", "_", name.strip()).lower()


def keyword(node: Node) -> str:
    return node.inner.split(" ", 1)[0].lower() if node.is_tag else ""


def content_kind(node: Node) -> str:
    return CONTENT_TAGS.get(key(node.inner), "") if node.is_tag else ""


def is_definitions(text: str) -> bool:
    """A Markdown file belongs to llmtml when its first line, comments aside, is a definition or a load."""
    lines = (line.strip() for line in text.splitlines())
    first = next((line for line in lines if line and not line.startswith("#")), "")
    return bool(re.match(r"<(define|load) [^<>]+>", first, re.I))


def read(path: str, text: str) -> Source:
    root = Node(path, 0, "")
    open_blocks: List[Tuple[int, Node]] = [(-1, root)]
    for number, raw in enumerate(text.splitlines(), 1):
        line = COMMENT_AFTER_CODE.sub("", raw.expandtabs(4).rstrip())
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        indent = len(line) - len(line.lstrip())
        while open_blocks[-1][0] >= indent:
            open_blocks.pop()
        node = Node(path, number, stripped)
        _check_brackets(node)
        open_blocks[-1][1].children.append(node)
        open_blocks.append((indent, node))
    return Source(path, root.children, _definitions(root.children))


def _check_brackets(node: Node) -> None:
    if not node.is_tag:
        return
    if node.text.startswith("</"):
        raise node.error("a tag has no closing tag, its block ends with its indentation")
    text = COMPARISON.sub(lambda m: "." * len(m.group()), node.text)
    depth = 0
    for position, char in enumerate(text):
        depth += (char == "<") - (char == ">")
        if depth == 0 and position < len(text) - 1:
            raise node.error("text after a tag on the same line, write the instruction as a line that begins with a dash")
    if depth:
        raise node.error("a tag is not closed on its line")


def _definitions(nodes: List[Node]) -> Dict[str, Definition]:
    found: Dict[str, Definition] = {}
    for node in nodes:
        if keyword(node) != "define":
            found.update(_definitions(node.children))
            continue
        name = node.inner[len("define"):].strip()
        if not re.fullmatch(r"[A-Za-z][\w -]*", name):
            raise node.error(f"'{name}' can't be a name, a name begins with a letter and holds letters, digits, _ and -")
        if RESERVED.match(name):
            raise node.error(f"'{name}' begins with a keyword of the language, so it can't be a name")
        if key(name) in found:
            raise node.error(f"{name} is already defined at line {found[key(name)].node.line}")
        found[key(name)] = Definition(name, node, entries_of(node))
    return found


def entries_of(node: Node) -> List[Entry]:
    """The lines under a tag. A line with no dash continues the line above it, and [ ] holds a list."""
    entries: List[Entry] = []
    in_list = False
    for child in _flat(node.children):
        if child.is_dash or child.is_tag:
            entries.append(_entry(child))
            continue
        if not entries:
            entries.append(Entry(child, ""))
        if child.text in ("[", "]"):
            in_list = child.text == "["
            continue
        if in_list:
            entries[-1].items.append(child.text.rstrip(",").strip())
            continue
        entries[-1].text = f"{entries[-1].text} {child.text}".strip()
    if not entries or not (entries[0].text or entries[0].items):
        raise node.error(f"{node.text} has nothing written under it")
    return entries


def statements_of(nodes: List[Node]) -> List[Entry]:
    """The lines of a block that is carried out. Here a line under a dash line belongs to that line."""
    return [_dash_statement(n) if n.is_dash else Entry(n, n.text, [], n.children) for n in nodes]


def _dash_statement(node: Node) -> Entry:
    first = entries_of(Node(node.path, node.line, "", [node]))[0]
    return Entry(node, first.text, first.items, [c for c in node.children if c.is_dash or c.is_tag])


def _entry(node: Node) -> Entry:
    if node.is_dash:
        return Entry(node, node.inner)
    return Entry(node, node.text, [], node.children)


def _flat(nodes: List[Node]) -> List[Node]:
    return [n for node in nodes for n in ([node] if node.is_tag else [node, *_flat(node.children)])]


def split_condition(text: str) -> Tuple[str, str]:
    """What comes before `if`, and the condition, which runs to the end of the line. Quoted text is skipped."""
    masked = QUOTED.sub(lambda m: "." * len(m.group()), text)
    found = IF.search(masked)
    if not found:
        return text.strip(), ""
    return text[:found.start()].strip(), text[found.end():].strip().rstrip("?").strip()


def load_parts(node: Node) -> Optional[Tuple[List[LoadItem], str]]:
    """The names and the path of a load tag, or None when it holds no path."""
    match = re.fullmatch(r"load\s+(.+)\s+from\s+(.+)", node.inner, re.I) if keyword(node) == "load" else None
    if not match:
        return None
    items = []
    for part in match.group(1).split(","):
        name, _, new_name = re.sub(r"\s+as\s+", "\0", part.strip(), flags=re.I).partition("\0")
        items.append(LoadItem(name, new_name))
    return items, match.group(2).strip()
