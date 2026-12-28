"""Reads the text of a file into lines with their blocks, and into the names it defines.

A line ends with a line feed, a carriage return or both. A tab goes to the next fourth column, so inside a line
the only white space is the space."""
from __future__ import annotations

import re
from itertools import accumulate
from pathlib import PurePosixPath
from typing import Dict, List, Optional, Tuple

from nodes import FULL_STOP, LETTER, Definition, Entry, LlmtmlError, Node, Source, any_case, content, key, keyword, walk

RESERVED = re.compile(rf"(?:{any_case('add to|define|else|if|load|start|for each|repeat|return|takes')})(?![\w-])")
OPENING = re.compile(rf"<(?:{any_case('define|load')}) [^<>]+>")
LOAD = re.compile(rf"{any_case('load')} +(.+) +{any_case('from')} +(.+)")
AS = re.compile(rf" +{any_case('as')} +")
IF = re.compile(rf"(?<![\w-]){any_case('if')}(?![\w-])")


def read(path: str, text: str) -> Source:
    nodes = tree([found for number, line in enumerate(lines(text), 1) for found in node_of(path, number, line)])
    for node in nodes:
        find_values(node)
    for node in nodes:
        check_content(node)
    return Source(path, nodes, definitions(nodes))


def check_content(node: Node) -> None:
    if content(node) == "process" and not node.children:
        raise LlmtmlError(node, f"<{node.text}> has nothing written under it")
    if content(node) not in (None, "process"):
        content_lines(node)


def is_llmtml(text: str) -> bool:
    """A Markdown file belongs to llmtml when its first line, comments aside, is a definition or a load."""
    written = (line.strip(" ") for line in lines(text))
    first = next((line for line in written if line and not line.startswith("#")), "")
    return bool(OPENING.match(first))


def lines(text: str) -> List[str]:
    return [expand_tabs(line) for line in re.split(r"\r\n|\r|\n", text)]


def expand_tabs(line: str) -> str:
    *before, last = line.split("\t")
    return "".join(part + " " * (4 - len(part) % 4) for part in before) + last


def node_of(path: str, number: int, raw: str) -> List[Tuple[int, Node]]:
    """The line with its indentation, or nothing for an empty line and a comment."""
    line = re.sub(r"(  +|(?<=>) +)# .*$", "", raw.rstrip(" "))
    text = line.strip(" ")
    if not text or text.startswith("#"):
        return []
    indent = len(line) - len(line.lstrip(" "))
    if text.startswith("- "):
        return [(indent, Node(path, number, "dash", text[2:].strip(" ")))]
    if not text.startswith("<"):
        return [(indent, Node(path, number, "plain", text))]
    node = Node(path, number, "tag", text[1:-1].strip(" "))
    check_brackets(text, node)
    return [(indent, node)]


def check_brackets(text: str, node: Node) -> None:
    if text.startswith("</"):
        raise LlmtmlError(node, "a tag has no closing tag, its block ends with its indentation")
    # With a space on both sides `<` and `>` are comparisons, the same rule as the syntax highlight in vscode/.
    marks = re.sub(r"(?<= )[<>]=?(?= )", ".", text)
    depths = list(accumulate({"<": 1, ">": -1}.get(mark, 0) for mark in marks))
    if 0 not in depths:
        raise LlmtmlError(node, "a tag is not closed on its line")
    if depths.index(0) != len(marks) - 1:
        raise LlmtmlError(node, "there is text after the tag, write the instruction as a line that begins with a dash")


def tree(indented: List[Tuple[int, Node]]) -> List[Node]:
    root = Node("", 0, "tag", "")
    blocks = [(-1, root)]
    for indent, node in indented:
        while blocks[-1][0] >= indent:
            blocks.pop()
        blocks[-1][1].children.append(node)
        blocks.append((indent, node))
    for node in reversed((root, *walk(root.children))):
        node.children = with_lists(node.children)
    return root.children


def with_lists(nodes: List[Node]) -> List[Node]:
    """A list can also begin right under its line, without going further in."""
    found: List[Node] = []
    rest = list(nodes)
    while rest:
        node = rest.pop(0)
        found.append(node)
        if node.type != "dash" or not rest or rest[0].type != "plain" or rest[0].text != "[":
            continue
        end = next((index for index, one in enumerate(rest) if one.type != "plain" or one.text == "]"), None)
        if end is not None and rest[end].type == "plain":
            node.children += rest[:end + 1]
            rest = [node, *rest[end + 1:]]
            found.pop()
    return found


def find_values(node: Node) -> None:
    """Finds the lines that set a value inside an action. An action is a definition with a dash or a tag, and in any
    other definition such a line is text."""
    if content(node) not in (None, "process"):
        return
    if node.type == "dash":
        check_values(node)
    is_action = keyword(node) == "define" and any(child.type != "plain" for child in node.children)
    for child in node.children:
        child.type = "set" if is_action and assignment(child) else child.type
        find_values(child)


def check_values(node: Node) -> None:
    in_list = False
    for line in with_plain_lines(node)[1:]:
        in_list = line.text == "[" if line.text in ("[", "]") else in_list
        if not in_list and re.match(rf"{LETTER}[\w-]* *=(?!=)", line.text):
            raise LlmtmlError(line, "name = value sets nothing under a line with a dash, write it in the column of that dash")


def definitions(nodes: List[Node]) -> List[Definition]:
    found = [definition(node) for node in walk(nodes) if keyword(node) == "define"]
    seen: Dict[str, Definition] = {}
    for one in found:
        first = seen.setdefault(key(one.name), one)
        if first is not one:
            raise LlmtmlError(one.node, f"{one.name} is already defined at line {first.node.line}")
    return found


def definition(node: Node) -> Definition:
    name = node.text[len("define"):].strip(" ")
    check_name(name, node)
    return Definition(name, node, entries(node))


def check_name(name: str, node: Node) -> None:
    """Stops at a name that the language doesn't allow, wherever a line introduces it."""
    if not re.fullmatch(rf"{LETTER}[\w -]*", name):
        raise LlmtmlError(node, f"'{name}' can't be a name, a name begins with a letter and holds letters, digits, _ and -")
    if RESERVED.match(name):
        raise LlmtmlError(node, f"'{name}' begins with a keyword of the language, so it can't be a name")


NOT_CONTINUED = {
    "set": "nothing can be written under a line that sets a value",
    "tag": "an instruction written out as text begins with a dash, and a line that continues it goes further in",
}


def entries(node: Node) -> List[Entry]:
    """The lines written under a tag. A line with no dash continues the line above it, and [ ] holds a list."""
    found: List[Entry] = []
    in_list = False
    for child in (line for one in node.children for line in with_plain_lines(one)):
        if child.type != "plain":
            found.append(entry(child))
            continue
        if found and found[-1].node.type in NOT_CONTINUED:
            raise LlmtmlError(child, NOT_CONTINUED[found[-1].node.type])
        block = [one for one in child.children if one.type != "plain"]
        if block and (found or child.text == "["):
            raise LlmtmlError(block[0], "only plain lines can be written in a list or under a line that continues another one")
        if not found:
            found.append(Entry(child, "", [], block))
        if child.text in ("[", "]"):
            in_list = child.text == "["
            continue
        if in_list:
            found[-1].items.append(re.sub(r",+$", "", child.text).strip(" "))
            continue
        found[-1].text = f"{found[-1].text} {child.text}".strip(" ")
    if not found or not (found[0].text or found[0].items):
        raise LlmtmlError(node, f"<{node.text}> has nothing written under it")
    return found


def with_plain_lines(node: Node) -> List[Node]:
    if node.type == "tag":
        return [node]
    return [node, *(line for child in node.children if child.type == "plain" for line in with_plain_lines(child))]


def entry(node: Node) -> Entry:
    return Entry(node, node.text, [], [n for n in node.children if node.type == "tag" or n.type != "plain"])


def lines_of_text(found: List[Entry]) -> List[Entry]:
    """The entries of a text that is read, where a line under another line is one more line of the text."""
    return [line for one in found
            for line in (Entry(one.node, one.text, one.items, []), *lines_of_text(statements(one.children)))]


def content_lines(node: Node) -> List[Entry]:
    """The lines under a tag that holds text, such as a description or a rule. Each one begins with a dash."""
    found = lines_of_text(entries(node))
    for line in found:
        if line.node.type != "dash":
            raise LlmtmlError(line.node, f"<{node.text}> holds text, and every line of it begins with a dash")
    return found


def statements(nodes: List[Node]) -> List[Entry]:
    """The lines of a block that is carried out."""
    return [entries(Node(n.path, n.line, n.type, n.text, [n]))[0] if n.type == "dash" else entry(n) for n in nodes]


def split_condition(text: str) -> Tuple[str, str]:
    """What comes before `if`, and the condition, which runs to the end of the line. An `if` inside quotes or
    backticks begins no condition."""
    found = IF.search(mask_quoted(text))
    if not found:
        return text.strip(" "), ""
    return text[:found.start()].strip(" ").rstrip(" ,"), without_stop(text[found.end():].strip(" ").rstrip(" ?:"))


def without_stop(text: str) -> str:
    """The text without the mark that ends a sentence. The dots of a path stay."""
    return re.sub(rf"(?:{FULL_STOP}|!)+$", "", text)


def mask_quoted(text: str) -> str:
    """The text with everything in quotes or backticks covered, at the same positions."""
    return re.sub(r'"[^"]*"|`[^`]*`', lambda quoted: "." * len(quoted.group()), text)


def load_parts(node: Node) -> Optional[Tuple[List[Tuple[str, Optional[str]]], str]]:
    """The names and the path of a load tag, or None when the tag holds none."""
    parts = LOAD.fullmatch(node.text) if keyword(node) == "load" else None
    return ([load_item(name) for name in parts.group(1).split(",")], parts.group(2)) if parts else None


def load_item(text: str) -> Tuple[str, Optional[str]]:
    name, *new_name = AS.split(text.strip(" "), maxsplit=1)
    return name, new_name[0] if new_name else None


def assignment(node: Node) -> Optional[Tuple[str, str]]:
    """The name and the value of `name = value`."""
    parts = re.fullmatch(rf"({LETTER}[\w -]*?) *=(?!=) *(.*)", node.text) if node.type in ("plain", "set") else None
    return (parts.group(1), parts.group(2)) if parts else None


# definitions


def is_value(one: Definition) -> bool:
    """A value is written without a dash. A placeholder is a value however it is written."""
    return one.entries[0].node.type == "plain" or is_placeholder(one)


def is_placeholder(one: Definition) -> bool:
    return bool(re.fullmatch(r"\{[^{}]*\}", one.entries[0].text))


def list_items(one: Definition) -> List[str]:
    """The items of a value that is a list. A list of one line is written in square brackets or with a space after each
    comma, so the commas of a command make no list. A placeholder is never a list."""
    first = one.entries[0]
    if not is_value(one) or is_placeholder(one):
        return []
    if first.items:
        return first.items
    inside = re.fullmatch(r"\[(.*)\]", first.text)
    is_list = "`" not in first.text and (inside or re.fullmatch(r"[^,]+(?:, [^,]*)+,?", first.text))
    items = [item.strip(" ") for item in (inside.group(1) if inside else first.text).split(",")]
    return [item for item in items if is_list and item]


def has_statements(one: Definition) -> bool:
    """Says whether it holds statements of its own: a tag, a value, or a condition with a block under it, also when they
    are under one of its lines. They don't fit inside a sentence, so such a definition is only carried out."""
    return any(is_statement(line) for line in one.entries)


def is_statement(line: Entry) -> bool:
    if line.node.type in ("tag", "set") or not line.children:
        return line.node.type in ("tag", "set")
    return bool(split_condition(line.text)[1]) or any(is_statement(under) for under in statements(line.children))


# files


def content_of(source: Source, kind: str) -> List[Node]:
    return [node for node in source.nodes if content(node) == kind]


def is_process(source: Source) -> bool:
    return bool(content_of(source, "process"))


def title(source: Source) -> str:
    """The name the file gives itself, or its file name."""
    names = [" ".join([line.text, *line.items]) for node in content_of(source, "name") for line in entries(node)]
    return " ".join(names).strip(" ") or file_name(source)


def file_name(source: Source) -> str:
    return PurePosixPath(source.path).stem


def only_defines(source: Source) -> bool:
    """Says whether the file only defines names for other files."""
    return all(keyword(node) in ("define", "load") for node in source.nodes)
