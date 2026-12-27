"""Translates one llmtml file into the text of an instruction file."""
from __future__ import annotations

import re
from dataclasses import dataclass, field, replace
from pathlib import PurePosixPath
from typing import Dict, List, Optional

from reader import (ASSIGNMENT, PROPOSED, Definition, Entry, Node, Source, content_kind, entries_of, key, keyword,
                    load_parts, split_condition, statements_of)
from scope import Meaning, Scope, Variable, merged, origin
from wording import Note, Wording, known

STEPS_OPENING = ("Carry out these steps in order. Read the condition of a step first: when it is false, skip the step and "
                 "everything under it. When you can't carry out a step, stop there and report the step and the reason to "
                 "whoever gave you these instructions.")
EXCEPTIONS_OPENING = "These are the only cases in which a rule above is not mandatory."
ADD_TO = re.compile(r"add to\s+([A-Za-z][\w -]*?)\s*:\s*(.+)", re.I)
ELSE = re.compile(r"else(?![\w-])\s*(.*)", re.I)
SEPARATOR = re.compile(r"\s*,\s*(?:and\s+)?|\s+and\s+", re.I)
INDENT = " " * 4


@dataclass
class Step:
    text: str
    children: List["Step"] = field(default_factory=list)
    notes: List[Note] = field(default_factory=list)
    is_condition: bool = False


class Translator:
    """`folder` gives the sources by path, and finds what the path of a load statement names."""

    def __init__(self, folder):
        self._folder = folder
        self._file_names: Dict[str, Dict[str, Meaning]] = {}
        self._wording = Wording(self._names_of_file)
        self._content = {"rules": self._process_rules, "rule": self._rule, "exception": self._exceptions,
                         "process": lambda node, scope: self._steps_section(node.children, scope)}

    def translate(self, source: Source) -> str:
        blocks = self._definitions(source) if source.only_defines else self._program(source)
        return "\n\n".join([f"# {source.title}", *blocks]) + "\n"

    # names

    def _names_of_file(self, path: str) -> Dict[str, Meaning]:
        """Every name a file defines or loads, for the text of the definitions written in it."""
        if path not in self._file_names:
            source = self._folder.source(path)
            scope = Scope(dict(source.definitions))
            self._file_names[path] = scope.names
            for node in _walk(source.nodes):
                parts = load_parts(node)
                if parts and self._folder.find(parts[1]):
                    self._load(node, scope)
        return self._file_names[path]

    def _load(self, node: Node, scope: Scope) -> bool:
        """Carries out a load statement. False when the line loads something at run time, such as a list of skills."""
        parts = load_parts(node)
        if not parts:
            return False
        items, path = parts
        if scope.find(path) or ("/" not in path and " " in path):
            return False
        target = self._folder.find(path)
        if target is None:
            raise node.error(f"{path} is not in the source folder")
        for item in items:
            meaning = self._loaded(node, item.name, target, scope)
            new_name = item.new_name or (meaning.name if isinstance(meaning, Definition) else item.name)
            scope.load(node, {key(new_name): meaning})
            if isinstance(meaning, Source):
                scope.bring(self._names_of_file(meaning.path))
        return True

    def _loaded(self, node: Node, name: str, target: str, scope: Scope) -> Meaning:
        if self._folder.is_folder(target):
            return self._process(node, name, target)
        definitions = self._folder.source(target).definitions
        if key(name) in definitions:
            return definitions[key(name)]
        kind_name, _, thing = name.partition(" ")
        if not thing or key(thing) not in definitions:
            raise node.error(f"{target} does not define {thing or name}")
        kind = known(kind_name, node, scope)
        if not isinstance(kind, Definition):
            raise node.error(f"{kind_name} is not a concept, so {thing} can't be a thing of that kind")
        return replace(definitions[key(thing)], kind=kind)

    def _process(self, node: Node, name: str, folder: str) -> Source:
        """The file with that name wins, then the file whose Process Name is that name."""
        inside = [s for s in self._folder.sources.values()
                  if str(PurePosixPath(s.path).parent) == folder and s.content("process")]
        by_file = [s for s in inside if key(PurePosixPath(s.path).stem) == key(name)]
        found = by_file or [s for s in inside if key(s.title) == key(name)]
        if not found:
            raise node.error(f"{folder} has no process named {name}")
        return found[0]

    def _inherited(self, source: Source, seen: tuple = ()) -> Dict[str, Meaning]:
        """A process is carried out inside the program that loads it, so it knows the names of that program."""
        names: Dict[str, Meaning] = {}
        if source.path in seen:
            return names
        for program in self._folder.sources.values():
            loaded = self._names_of_file(program.path)
            if source.path not in [m.path for m in loaded.values() if isinstance(m, Source)]:
                continue
            given = {**self._inherited(program, (*seen, source.path)), **_variables(program), **loaded}
            names = merged(names, given)
        return names

    def _all_definitions(self) -> Dict[str, Meaning]:
        names: Dict[str, Meaning] = {}
        for source in self._folder.sources.values():
            names = merged(names, source.definitions if source.only_defines else {})
        return names

    # a file of definitions

    def _definitions(self, source: Source) -> List[str]:
        """The text of a definition may name what its program loads, so a name the file lacks is looked up in the others."""
        blocks = []
        for definition in source.definitions.values():
            others = Scope(self._all_definitions(), as_written_only=True)
            scope = others.enter(definition, self._names_of_file(source.path))
            text = ("\n".join(_numbered(self._steps(definition.entries, scope), "")) if definition.has_blocks
                    else self._body(definition.entries, scope, definition.is_value))
            blocks += [f"## {definition.name}", text]
        return blocks

    def _body(self, entries: List[Entry], scope: Scope, value: bool = False) -> str:
        lines: List[Note] = []
        for entry in entries:
            notes: List[Note] = []
            text = self._wording.phrase(entry.node.inner if entry.node.is_tag else entry.text, entry.node, scope, notes, value=value)
            lines += [Note(text, self._wording.items(entry, scope, notes)), *notes]
        if len(lines) > 1:
            return "\n".join(_bullets(lines, ""))
        items = "\n".join(f"- {item}" for item in lines[0].items)
        return "\n\n".join(part for part in (lines[0].text, items) if part)

    # a program

    def _program(self, source: Source) -> List[str]:
        scope = Scope(dict(source.definitions), Scope(self._inherited(source)))
        blocks: List[str] = []
        statements: List[Node] = []
        for node in source.nodes:
            kind = content_kind(node)
            if not kind:
                self._check_outside_process(source, node)
                statements.append(node)
                continue
            blocks += self._steps_section(statements, scope)
            statements = []
            blocks += self._content_section(kind, node, scope)
        blocks += self._steps_section(statements, scope)
        return blocks

    def _check_outside_process(self, source: Source, node: Node) -> None:
        if source.content("process") and keyword(node) not in ("define", "load"):
            raise node.error("in a process file every statement is written under <process>")

    def _content_section(self, kind: str, node: Node, scope: Scope) -> List[str]:
        if kind == "name":
            entries_of(node)
            return []
        if kind == "description":
            return [self._body(entries_of(node), scope)]
        return self._content[kind](node, scope)

    def _process_rules(self, node: Node, scope: Scope) -> List[str]:
        return ["## Rules", self._list(node, scope)]

    def _rule(self, node: Node, scope: Scope) -> List[str]:
        notes: List[Note] = []
        opening = "Follow every rule below at all times."
        if scope.find("rule"):
            opening = self._wording.phrase("Each of these is <rule>", node, scope, notes)
        return ["## Rules", opening, *(["\n".join(_bullets(notes, ""))] if notes else []), self._list(node, scope)]

    def _exceptions(self, node: Node, scope: Scope) -> List[str]:
        return ["## Exceptions", EXCEPTIONS_OPENING, self._list(node, scope)]

    def _list(self, node: Node, scope: Scope) -> str:
        lines: List[str] = []
        for entry in entries_of(node):
            notes: List[Note] = []
            text = self._wording.phrase(entry.text, entry.node, scope, notes)
            lines += _bullets([Note(text, self._wording.items(entry, scope, notes))], "") + _bullets(notes, INDENT)
        return "\n".join(lines)

    def _steps_section(self, nodes: List[Node], scope: Scope) -> List[str]:
        steps = self._steps(statements_of(nodes), scope)
        return ["## Steps", STEPS_OPENING, "\n".join(_numbered(steps, ""))] if steps else []

    # statements

    def _steps(self, entries: List[Entry], scope: Scope) -> List[Step]:
        steps: List[Step] = []
        after_if = False
        for entry in entries:
            if keyword(entry.node) == "define" or self._load(entry.node, scope):
                continue
            other = ELSE.fullmatch(entry.node.inner)
            if other and not after_if:
                raise entry.node.error("else has no if above it")
            steps += self._statement(entry, scope, other.group(1) if other else None)
            after_if = bool(steps) and steps[-1].is_condition and not (other and steps[-1].text == "otherwise")
        return steps

    def _statement(self, entry: Entry, scope: Scope, otherwise: Optional[str]) -> List[Step]:
        node = entry.node
        if content_kind(node):
            raise node.error(f"{node.text} holds content and can't be written among statements")
        if PROPOSED.match(node.inner) and node.is_tag:
            raise node.error(f"'{PROPOSED.match(node.inner).group()}' is only proposed in the language, so it has no translation yet")
        if not node.is_tag and not node.is_dash:
            return [self._assignment(node, scope)]
        text = node.inner if node.is_tag else entry.text
        head, condition = split_condition(text if otherwise is None else otherwise)
        notes: List[Note] = []
        opening = self._opening(condition, otherwise is not None, node, scope, notes)
        steps = self._head(head, entry, scope) if head else []
        block = self._steps(statements_of(entry.children), scope.block())
        if not steps and not (block and opening):
            raise node.error("nothing is carried out here, write the instruction before if or under the tag")
        if opening:
            return [Step(opening, steps + block, notes, is_condition=True)]
        steps[-1].children += block
        return steps

    def _opening(self, condition: str, is_else: bool, node: Node, scope: Scope, notes: List[Note]) -> str:
        words = self._wording.condition(condition, node, scope, notes) if condition else ""
        return ", ".join(part for part in ("otherwise" if is_else else "", f"if {words}" if words else "") if part)

    def _head(self, head: str, entry: Entry, scope: Scope) -> List[Step]:
        node = entry.node
        add = ADD_TO.fullmatch(head) if node.is_tag else None
        if add:
            return [self._add_to(add.group(1), add.group(2), node, scope)]
        names = SEPARATOR.split(head)
        meanings = [scope.find(name) for name in names]
        if all(meanings) and not any(isinstance(m, Variable) for m in meanings):
            return [step for name in names for step in self._carry_out(known(name, node, scope), node, scope)]
        if node.is_tag and all(re.fullmatch(r"[\w-]+", name) for name in names):
            for name in names:
                known(name, node, scope)
            raise node.error(f"{head} holds a variable, and a variable can't be carried out")
        notes: List[Note] = []
        text = self._wording.phrase(head, node, scope, notes)
        return [Step(text, [], [*(Note(i) for i in self._wording.items(entry, scope, notes)), *notes])]

    def _carry_out(self, meaning: Meaning, node: Node, scope: Scope) -> List[Step]:
        if origin(meaning) in [origin(m) for m in scope.inside]:
            raise node.error(f"{node.inner} carries itself out without end")
        if isinstance(meaning, Source):
            return [self._carry_out_process(meaning, scope)]
        if meaning.is_value:
            notes: List[Note] = []
            return [Step(self._wording.meaning(meaning, node, scope, notes, ends=True), [], notes)]
        return self._steps(meaning.entries, scope.enter(meaning, self._names_of_file(meaning.node.path)))

    def _carry_out_process(self, process: Source, scope: Scope) -> Step:
        inner = scope.enter(process, dict(process.definitions))
        step = Step(f"carry out {process.title}")
        for node in process.nodes:
            kind = content_kind(node)
            if not kind:
                self._check_outside_process(process, node)
                self._load(node, inner)
                continue
            self._add_content(step, kind, node, inner)
        return step

    def _add_content(self, step: Step, kind: str, node: Node, scope: Scope) -> None:
        if kind == "process":
            step.children += self._steps(statements_of(node.children), scope)
            return
        for entry in entries_of(node) if kind in ("description", "rules") else ():
            notes: List[Note] = []
            text = self._wording.phrase(entry.text, entry.node, scope, notes)
            items = self._wording.items(entry, scope, notes)
            if kind == "description":
                step.text = f"{_ended(step.text)} {text}"
                step.notes += [*(Note(item) for item in items), *notes]
                continue
            step.notes += [Note(f"Rule: {text}", items), *notes]

    def _add_to(self, name: str, item: str, node: Node, scope: Scope) -> Step:
        notes: List[Note] = []
        target = known(name, node, scope)
        if not isinstance(target, Variable):
            raise node.error(f"{name} is a definition and can't grow, copy it into a list of the program first: my_list = {name}")
        return Step(f"add {self._wording.phrase(item, node, scope, notes, ends=False)} to {target.name}", [], notes)

    def _assignment(self, node: Node, scope: Scope) -> Step:
        match = ASSIGNMENT.fullmatch(node.text)
        if not match:
            raise node.error("an instruction written out as text begins with a dash")
        name, value = match.groups()
        if not value:
            raise node.error("a map is only proposed in the language, so it has no translation yet")
        step = self._assigned(name, value, node, scope)
        scope.variables[key(name)] = Variable(name)
        return step

    def _assigned(self, name: str, value: str, node: Node, scope: Scope) -> Step:
        notes: List[Note] = []
        copied = scope.find(value)
        listed = copied.list_items if isinstance(copied, Definition) else []
        if listed or (value.startswith("[") and value.endswith("]")):
            written = listed or [item.strip() for item in value[1:-1].split(",") if item.strip()]
            items = [self._wording.phrase(item, node, scope, notes) for item in written]
            return Step(f"make a list named {name} with: {', '.join(items)}" if items else f"make an empty list named {name}", [], notes)
        instruction = value[1:-1].strip() if value.startswith("<") and value.endswith(">") else ""
        meaning = scope.find(instruction or value)
        if isinstance(meaning, Source) or isinstance(meaning, Definition) and not meaning.is_value:
            return Step(f"do this and keep the result as {name}:", self._carry_out(meaning, node, scope))
        if instruction and not meaning:
            return Step(f"set {name} to the result of this: {self._wording.phrase(instruction, node, scope, notes)}", [], notes)
        return Step(f"set {name} to {self._wording.phrase(value, node, scope, notes)}", [], notes)


def _walk(nodes: List[Node]) -> List[Node]:
    return [n for node in nodes for n in (node, *_walk(node.children))]


def _variables(source: Source) -> Dict[str, Meaning]:
    nodes = [*source.nodes, *(n for process in source.content("process") for n in process.children)]
    matches = [ASSIGNMENT.fullmatch(n.text) for n in nodes if not n.is_tag and not n.is_dash]
    return {key(m.group(1)): Variable(m.group(1)) for m in matches if m}


def _ended(text: str) -> str:
    return text if text[-1] in ".!?:" else f"{text}."


def _bullets(notes: List[Note], indent: str) -> List[str]:
    return [line for note in notes
            for line in (f"{indent}- {note.text}", *(f"{indent}{INDENT}- {item}" for item in note.items))]


def _numbered(steps: List[Step], indent: str) -> List[str]:
    lines: List[str] = []
    for number, step in enumerate((_on_one_line(step) for step in steps), 1):
        text = _ended(step.text)
        lines.append(f"{indent}{number}. {text[0].upper()}{text[1:]}")
        lines += _bullets(step.notes, indent + INDENT) + _numbered(step.children, indent + INDENT)
    return lines


def _on_one_line(step: Step) -> Step:
    """A condition with one instruction reads as one sentence."""
    if not step.is_condition:
        return step
    child = step.children[0] if len(step.children) == 1 else None
    if child is None or child.is_condition:
        return replace(step, text=f"{step.text}:")
    return Step(f"{step.text}: {child.text}", child.children, step.notes + child.notes)
