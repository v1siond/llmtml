"""Translates one file into the text of an instruction file."""
from __future__ import annotations

import re
from itertools import groupby
from typing import List, Optional, Tuple

import markdown
from markdown import Line, Step, ended
from names import Names, defined
from nodes import (LETTER, SENTENCE_END, Definition, Entry, LlmtmlError, Meaning, Node, Source, Variable, any_case, content,
                   has_path_at_end, keyword, without_full_stop)
from reader import (assignment, check_name, content_lines, content_of, has_statements, is_process, is_value, lines_of_text,
                    list_items, only_defines, split_condition, statements, title, without_stop)
from scope import Scope
from wording import Wording, begins_with_value, is_concept, known

NAME_END = re.compile(r"(?<=[\w-])(?![\w/-]|\.\w)")
STEPS_OPENING = ("Carry out these steps in order. Read the condition of a step first: when it is false, skip the step "
                 "and everything under it. When you can't carry out a step, stop there and report the step and the "
                 "reason to whoever gave you these instructions.")
EXCEPTIONS_OPENING = "These are the only cases in which a rule above is not mandatory."
ELSE = re.compile(rf"{any_case('else')}(?![\w-]) *(.*)")
ADD_TO = re.compile(rf"{any_case('add to')} +({LETTER}[\w -]*?) *: *(.+)")
AND = re.compile(rf" *, *(?:{any_case('and')} +)?| +{any_case('and')} +")
PROPOSED = re.compile(rf"(?:{any_case('for each|repeat|return|takes')})(?![\w-])")

Leading = Tuple[Meaning, str, str]  # a name that a line begins with: its meaning, the name and the words after it


class Translator:
    def __init__(self, names: Names):
        self._names = names
        self._wording = Wording(names.own)

    def translate(self, source: Source) -> str:
        blocks = self._definitions(source) if only_defines(source) else self._program(source)
        return "\n\n".join([f"# {title(source)}", *blocks]) + "\n"

    # a file of definitions

    def _definitions(self, source: Source) -> List[str]:
        """The text of a definition may name what its program loads, so a name the file lacks is looked up in the
        others."""
        others = Scope(self._names.all(), only_as_written=True)
        blocks: List[str] = []
        for one in source.definitions:
            scope = others.enter(one, self._names.own[source.path])
            text = markdown.steps(self._steps(one.entries, scope)) if has_statements(one) else markdown.text(
                self._definition_lines(one, scope))
            blocks += [f"## {one.name}", text]
        return blocks

    def _definition_lines(self, one: Definition, scope: Scope) -> List[Line]:
        """A value of one line can be a command or a path, so only a name in brackets counts in it."""
        first, *others = lines_of_text(one.entries)
        return self._text_lines([first], scope, is_value(one) and not list_items(one)) + self._text_lines(others, scope)

    def _text_lines(self, lines: List[Entry], scope: Scope, value: bool = False) -> List[Line]:
        """Each line with its names replaced, followed by its notes."""
        found = [self._text_line(line, scope, value) for line in lines]
        return [written for line, notes in found for written in (line, *notes)]

    def _text_line(self, line: Entry, scope: Scope, value: bool = False) -> Tuple[Line, List[Line]]:
        notes: List[Line] = []
        text = self._wording.phrase(line.text, line.node, scope, notes, value=value)
        return Line(text, self._wording.items(line, scope, notes)), notes

    # a program

    def _program(self, source: Source) -> List[str]:
        scope = Scope(defined(source), Scope(self._names.inherited(source)), (source,))
        blocks: List[str] = []
        for _, group in groupby(source.nodes, lambda node: content(node) and node.line):
            blocks += self._section(list(group), source, scope)
        return blocks

    def _section(self, nodes: List[Node], source: Source, scope: Scope) -> List[str]:
        kind = content(nodes[0])
        if kind is None:
            check_outside_process(source, nodes)
            return self._steps_section(nodes, scope)
        if kind == "process":
            return self._steps_section(nodes[0].children, scope)
        if kind in ("rule", "exception") and is_process(source):
            raise LlmtmlError(nodes[0], f"<{nodes[0].text}> belongs to a rule, and a process writes its rules under <Process Rules>")
        if kind == "exception" and not content_of(source, "rule"):
            raise LlmtmlError(nodes[0], f"<{nodes[0].text}> belongs to a rule, and this file has no <rule>")
        return self._content(kind, nodes[0], scope)

    def _content(self, kind: str, node: Node, scope: Scope) -> List[str]:
        lines = content_lines(node)
        if kind == "name":
            return []
        if kind == "description":
            return [markdown.text(self._text_lines(lines, scope))]
        opening = {"rules": lambda: ["## Rules"], "exception": lambda: ["## Exceptions", EXCEPTIONS_OPENING],
                   "rule": lambda: ["## Rules", *self._rule_opening(node, scope)]}[kind]()
        return [*opening, markdown.list_with_notes([self._text_line(line, scope) for line in lines])]

    def _rule_opening(self, node: Node, scope: Scope) -> List[str]:
        if not scope.find("rule"):
            return ["Follow every rule below at all times."]
        notes: List[Line] = []
        text = self._wording.phrase("Each of these is <rule>", node, scope, notes)
        return [ended(text), markdown.as_list(notes)] if notes else [ended(text)]

    def _steps_section(self, nodes: List[Node], scope: Scope) -> List[str]:
        steps = self._steps(statements(nodes), scope)
        return ["## Steps", STEPS_OPENING, markdown.steps(steps)] if steps else []

    # statements

    def _steps(self, lines: List[Entry], scope: Scope) -> List[Step]:
        """The steps of a block. A line can add names to the scope for the lines after it."""
        steps: List[Step] = []
        after_if = False
        for line in lines:
            if keyword(line.node) == "define":
                continue
            loaded = self._names.loaded_at(line.node) if keyword(line.node) == "load" else None
            if loaded:
                scope.load(*loaded)
                continue
            other = ELSE.fullmatch(line.text) if line.node.type in ("dash", "tag") else None
            if other and not after_if:
                raise LlmtmlError(line.node, "else has no if above it")
            found = self._statement(line, other.group(1) if other else None, scope)
            condition = split_condition(other.group(1) if other else line.text)[1]
            after_if = line.node.type in ("dash", "tag") and condition != ""
            steps += found
        return steps

    def _statement(self, line: Entry, otherwise: Optional[str], scope: Scope) -> List[Step]:
        node = line.node
        if node.type in ("plain", "set"):
            return [self._assignment(node, scope)]
        check_statement(node)
        head, condition = split_condition(line.text if otherwise is None else otherwise)
        if not head:
            check_no_list(line)
        notes: List[Line] = []
        words = [f"if {self._wording.condition(condition, node, scope, notes)}"] if condition else []
        opening = ", ".join([*(["otherwise"] if otherwise is not None else []), *words])
        steps = self._head(head, line, scope) if head else []
        block = self._steps(statements(line.children), scope)
        if not steps and not (block and opening):
            raise LlmtmlError(node, "nothing is carried out here, write the instruction before if or under the tag")
        if opening:
            return [Step(opening, notes, steps + block, is_condition=True)]
        # An action can end in a condition of its own, and that one doesn't decide about the block. A step that explains
        # its names has their meaning under it, so the block comes after it.
        if steps[-1].is_condition or steps[-1].explains:
            return steps + block
        steps[-1].steps += block
        return steps

    def _head(self, head: str, line: Entry, scope: Scope) -> List[Step]:
        """The part of a line before its condition: a list that grows, loaded names, or an instruction in words."""
        node, is_tag = line.node, line.node.type == "tag"
        add = ADD_TO.fullmatch(head) if is_tag else None
        if add:
            return [self._add_to(add.group(1), add.group(2), node, scope)]
        said = without_stop(head)
        parts = AND.split(said)
        meanings = [scope.find(part) for part in parts]
        is_word = [isinstance(one, Variable) or (not is_tag and scope.is_own(one)) for one in meanings]
        if all(meanings) and not any(is_word):
            check_no_list(line)
            found = [known(part, node, scope) for part in parts]
            return [step for meaning in found for step in self._carry_out(meaning, node, scope)]
        if is_tag and all(re.fullmatch(r"[\w-]+", part) for part in parts):
            for part in parts:
                known(part, node, scope)
            raise LlmtmlError(node, f"{head} holds a variable, and a variable can't be carried out")
        leading = leading_names(said, scope) if is_tag else []
        if leading:
            return self._run_each(leading, node, scope) or [self._sentence("", leading, said, node, scope)]
        notes: List[Line] = []
        text = self._wording.phrase(head, node, scope, notes)
        items = [Line(item) for item in self._wording.items(line, scope, notes)]
        return [Step(text, items + notes, as_written=begins_with_value(head, scope))]

    def _run_each(self, leading: List[Leading], node: Node, scope: Scope) -> List[Step]:
        """The steps of names that are carried out one by one: processes with their words, as in `<check_stock for the bar>`,
        and names with nothing but a stop after them. It is empty for any other tag."""
        if not (all(isinstance(meaning, Source) for meaning, _, _ in leading) or all(is_bare(words) for _, _, words in leading)):
            return []
        steps: List[Step] = []
        for meaning, _, words in leading:
            notes: List[Line] = []
            text = "" if is_bare(words) else self._wording.phrase(words, node, scope, notes, ends=False)
            found = self._carry_out(meaning, node, scope)
            if isinstance(meaning, Source):
                found = [with_words(found[0], f"carry out {title(meaning)}", text, notes)]
            steps += found
        return steps

    def _sentence(self, text: str, leading: List[Leading], head: str, node: Node, scope: Scope) -> Step:
        """`<reject the late order>` keeps its sentence, and what its names mean comes after it. Nothing in the words says
        if a name is an action or a thing, and this way it reads right for both."""
        joints = AND.findall(head) if len(leading) > 1 else []
        notes: List[Line] = []
        known_already: List[Meaning] = []
        clauses: List[Step] = []
        for (meaning, name, words), joint in zip(leading, [*joints, ""]):
            text += name.replace("_", " ") + self._wording.phrase(words, node, scope, notes, ends=False) + joint
            if any(meaning is one for one in known_already):
                continue
            known_already.append(meaning)
            clauses.append(clause(name.replace("_", " "), self._carry_out(meaning, node, scope)))
        text = without_stop(text.rstrip(" ,:;"))
        if len(clauses) == 1:
            return Step(f"{text}, where {clauses[0].text}", notes + clauses[0].notes, clauses[0].steps, explains=True)
        if any(one.steps or re.search(rf"{SENTENCE_END} ", one.text) for one in clauses):
            return Step(f"{text}, where:", notes, clauses, explains=True)
        *first, last = [without_full_stop(one.text) for one in clauses]
        notes += [note for one in clauses for note in one.notes]
        return Step(f"{text}, where {', '.join(first)}, and {last}", notes, explains=True)

    def _add_to(self, name: str, item: str, node: Node, scope: Scope) -> Step:
        notes: List[Line] = []
        target = known(name, node, scope)
        if not isinstance(target, Variable):
            raise LlmtmlError(node, f"{name} is a definition and can't grow, copy it into a list of the program first: "
                                    f"my_list = {name}")
        return Step(f"add {self._wording.phrase(item, node, scope, notes, ends=False)} to {target.name}", notes)

    def _carry_out(self, meaning: Meaning, node: Node, scope: Scope) -> List[Step]:
        """What a name says when a line carries it out."""
        if scope.is_inside(meaning):
            raise LlmtmlError(node, f"{node.text} carries itself out without end")
        if isinstance(meaning, Source):
            return [self._process_step(meaning, scope)]
        if not is_value(meaning):
            inner = scope.enter(meaning, self._names.own[meaning.node.path])
            steps = self._steps(meaning.entries, inner)
            self._note_kind(meaning, steps, scope)
            scope.leave(inner)
            return steps
        notes: List[Line] = []
        return [Step(self._wording.meaning(meaning, node, scope, notes, ends=True), notes, as_written=True)]

    def _note_kind(self, action: Definition, steps: List[Step], scope: Scope) -> None:
        """The kind of an action goes under its first step. An action of one sentence is named by its text."""
        if not steps:
            return
        is_sentence = len(steps) == 1 and not steps[0].steps and not re.search(r"\. |:$", steps[0].text)
        text = without_full_stop(steps[0].text) if is_sentence else action.name.replace("_", " ")
        self._wording.note_kind(action, text, scope, steps[0].notes)

    def _process_step(self, process: Source, scope: Scope) -> Step:
        """One step that holds the description, the rules and the steps of the process."""
        inner = scope.enter(process, defined(process))
        step = Step(f"carry out {title(process)}")
        for node in process.nodes:
            self._add_part(content(node), node, process, step, inner)
        scope.leave(inner)
        return step

    def _add_part(self, kind: Optional[str], node: Node, process: Source, step: Step, scope: Scope) -> None:
        if kind is None:
            check_outside_process(process, [node])
            self._steps(statements([node]), scope)
        if kind == "process":
            step.steps += self._steps(statements(node.children), scope)
        if kind not in ("description", "rules"):
            return
        for line, notes in [self._text_line(line, scope) for line in content_lines(node)]:
            if kind == "rules":
                step.notes += [Line(f"Rule: {line.text}", line.items), *notes]
                continue
            step.text = f"{ended(step.text)} {ended(line.text)}"
            step.notes += [*(Line(item) for item in line.items), *notes]

    # values

    def _assignment(self, node: Node, scope: Scope) -> Step:
        name, value = assignment(node) or ("", "")
        if value:
            check_name(name, node)
        if not name:
            raise LlmtmlError(node, "an instruction written out as text begins with a dash, and a line that continues it goes further in")
        if not value:
            raise LlmtmlError(node, "a map is only proposed in the language, so it has no translation yet")
        if node.children:
            raise LlmtmlError(node.children[0], "nothing can be written under a line that sets a value")
        step = self._value(name, value, node, scope)
        scope.set(name)
        return step

    def _value(self, name: str, value: str, node: Node, scope: Scope) -> Step:
        notes: List[Line] = []
        in_brackets = re.fullmatch(r"<(.*)>", value)
        text = (in_brackets.group(1) if in_brackets else value).strip(" ")
        found = scope.find(text)
        meaning = found if in_brackets or not scope.is_own(found) else None
        written = re.fullmatch(r"\[(.*)\]", value)
        items = [item.strip(" ") for item in written.group(1).split(",") if item.strip(" ")] if written else []
        words = [self._wording.phrase(item, node, scope, notes, ends=False) for item in items]
        if isinstance(meaning, Definition) and list_items(meaning):
            # A copied list is read with the names of its own file.
            words = self._wording.value(meaning, node, scope, notes)
        if words:
            return Step(f"make a list named {name} with: {', '.join(words)}", notes)
        if written:
            return Step(f"make an empty list named {name}")
        if isinstance(meaning, Definition) and not is_value(meaning) and is_concept(meaning):
            return Step(f"set {name} to {self._wording.concept(meaning, node, scope, notes)}", notes)
        if isinstance(meaning, Source) or (isinstance(meaning, Definition) and not is_value(meaning)):
            return Step(f"set {name} to the result of this:", steps=self._carry_out(meaning, node, scope))
        # An instruction that begins with a name is read the same as a tag.
        said = without_stop(text)
        leading = leading_names(said, scope) if in_brackets and not meaning else []
        if leading:
            steps = self._run_each(leading, node, scope)
            if steps:
                return Step(f"set {name} to the result of this:", steps=steps)
            return self._sentence(f"set {name} to the result of this: ", leading, said, node, scope)
        opening = f"set {name} to the result of this: " if in_brackets and not meaning else f"set {name} to "
        text = f"<{text}>" if in_brackets and meaning else text
        return Step(opening + self._wording.phrase(text, node, scope, notes), notes)


def check_outside_process(source: Source, nodes: List[Node]) -> None:
    for node in nodes if is_process(source) else []:
        if keyword(node) not in ("define", "load"):
            raise LlmtmlError(node, "in a process file every statement is written under <process>")


def check_no_list(line: Entry) -> None:
    """Names that are carried out and a condition have no place for a list, so it would be lost."""
    if line.items:
        raise LlmtmlError(line.node, "a list goes with an instruction in words, and this line has none")


def check_statement(node: Node) -> None:
    if content(node):
        raise LlmtmlError(node, f"<{node.text}> holds content and can't be written among statements")
    proposed = PROPOSED.match(node.text) if node.type == "tag" else None
    if proposed:
        raise LlmtmlError(node, f"'{proposed.group()}' is only proposed in the language, so it has no translation yet")


def with_words(step: Step, opening: str, words: str, notes: List[Line]) -> Step:
    """The step of a process with the words of its tag after its name, and its description after that. After a path that
    ends in dots or a slash the description is a note, because one more dot would make another path."""
    description = step.text[len(opening):]
    if description and has_path_at_end(words):
        return Step(opening + words, [*notes, Line(f"Note: {description[2:]}"), *step.notes], step.steps)
    return Step(opening + words + description, notes + step.notes, step.steps)


def is_bare(words: str) -> bool:
    return bool(re.fullmatch(r"\.*[ ,:;!?]*", words))


def clause(name: str, steps: List[Step]) -> Step:
    """What a name means goes in the same line when it is one instruction, and under the line when it has more."""
    only = steps[0]
    if len(steps) > 1 or only.is_condition or only.steps or only.text.endswith(":"):
        return Step(f"{name} means this:", steps=steps)
    return Step(f"{name} means: {only.text}", only.notes)


def leading_names(head: str, scope: Scope) -> List[Leading]:
    """The names a line begins with, each with its meaning and the words after it.

    `<reject and close_shop before noon>` has a name in front of each part. In `<reject and call the cook>` only the
    whole line begins with one."""
    each = [leading_name(part, scope) for part in AND.split(head)]
    found = each if all(each) else [leading_name(head, scope)]
    return [one for one in found if one]


def leading_name(text: str, scope: Scope) -> Optional[Leading]:
    """The longest name that a text begins with, when it is something to carry out. A name ends where its letters end."""
    ends = reversed([found.start() for found in NAME_END.finditer(text)])
    end = next((end for end in ends if scope.find(text[:end])), 0)
    meaning = scope.find(text[:end])
    is_action = isinstance(meaning, Definition) and not is_value(meaning) and not is_concept(meaning)
    return (meaning, text[:end], text[end:]) if isinstance(meaning, Source) or is_action else None
