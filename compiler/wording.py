"""Puts the meaning of a name in place of the name, inside a sentence or a condition."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import PurePosixPath
from typing import Callable, Dict, List, Optional

from reader import QUOTED, Definition, Node, Source
from scope import Conflict, Meaning, Scope, Variable, origin

DETERMINERS = ("a|an|the|every|each|any|no|this|that|these|those|another|some|my|your|his|her|its|our|their")
ARTICLE = re.compile(r"(an?|the)\s+", re.I)
TRUTH = re.compile(r"true (?:when|if)\s+", re.I)
SENTENCE_END = re.compile(r"(?<=[.!?])(?<!\bMr\.)(?<!\bMs\.)(?<!\bDr\.)(?<!\bSt\.)(?<!\bMrs\.)\s+(?=[A-Z])")
# One word that follows `if` and is no name. The page on names writes `if exist`.
PLAIN_CONDITION = ("exist", "exists")
OPERATOR = re.compile(r"\s*,\s*|\s+(?:and|or)\s+", re.I)
CODE = r"(?P<code>`[^`]*`)"
BRACKETS = r"<(?P<brackets>[A-Za-z][^<>]*)>"
UNDERSCORED = r"(?P<underscored>(?<![\w/.-])[A-Za-z][\w-]*_[\w-]*(?![\w/-]|\.\w))"


@dataclass
class Note:
    text: str
    items: List[str] = field(default_factory=list)
    # the definition the note belongs to, so one line carries it once
    source: object = None


def output_path(path: str) -> str:
    return str(PurePosixPath(path).with_suffix(".md"))


class Wording:
    def __init__(self, names_of_file: Callable[[str], Dict[str, Meaning]]):
        self._names_of_file = names_of_file

    def phrase(self, text: str, node: Node, scope: Scope, notes: List[Note], ends: bool = True, value: bool = False) -> str:
        """The text with every name replaced. `ends` says that nothing follows it, so a long meaning fits whole.
        In the text of a value, such as a command, only a name in brackets is a name."""
        pattern = _pattern([] if value else scope.plain_names(), value)
        done, position = "", 0
        while True:
            match = pattern.search(text, position)
            if not match:
                return done + text[position:]
            done += text[position:match.start()]
            after = text[match.end():]
            replaced = self._replace(match, node, scope, notes, ends and not after.strip(" .!?"), bool(after))
            position = match.end() + _repeated_noun(replaced, match, after)
            done += _sentence_case(replaced, done) if replaced != match.group() else replaced

    def _replace(self, match, node: Node, scope: Scope, notes: List[Note], ends: bool, followed: bool) -> str:
        found = match.groupdict()
        written = found.get("brackets") or found.get("name") or found.get("underscored")
        if not written or (not found.get("brackets") and _in_path(match, scope)):
            return match.group()
        meaning = known(written, node, scope)
        if not found.get("brackets") and _is_plain_word(meaning, written, scope):
            return match.group()
        if isinstance(meaning, Variable):
            return _joined(match, f"the value of {meaning.name}")
        text = self.meaning(meaning, node, scope, notes, ends)
        text = text.rstrip(".") if followed or not ends else text
        is_value = isinstance(meaning, Definition) and meaning.is_value
        return _after_determiner(found.get("determiner"), text, is_value)

    def meaning(self, meaning: Meaning, node: Node, scope: Scope, notes: List[Note], ends: bool) -> str:
        """The meaning as part of a sentence. What doesn't fit in the sentence is added to the notes."""
        if isinstance(meaning, Source):
            return f"the process {meaning.title} ({output_path(meaning.path)})"
        if origin(meaning) in [origin(m) for m in scope.inside]:
            raise node.error(f"the definition of {meaning.name} uses itself")
        inner = scope.enter(meaning, self._names_of_file(meaning.node.path))
        first = meaning.entries[0]
        if meaning.has_blocks:
            raise node.error(f"{meaning.name} holds statements with a condition or a block, so only a tag that begins with its name can use it")
        if meaning.is_value:
            text = self.phrase(", ".join(meaning.list_items) or first.text, first.node, inner, notes, value=True)
            self._note_kind(meaning.kind, text, scope, notes)
            return text
        if ends and len(meaning.entries) == 1 and not first.items:
            return self.phrase(_text(first), first.node, inner, notes)
        sentence, *rest = SENTENCE_END.split(_text(first), maxsplit=1)
        text = self.phrase(sentence, first.node, inner, notes, ends=False)
        if not _has_note(notes, meaning):
            notes.extend(self._rest(meaning, "".join(rest), inner, notes))
        return text

    def _rest(self, meaning: Definition, rest: str, inner: Scope, notes: List[Note]) -> List[Note]:
        first, *others = meaning.entries
        lines = [(first, rest)] if rest or first.items else []
        lines += [(entry, _text(entry)) for entry in others]
        return [Note(f"Note: {self.phrase(text, entry.node, inner, notes)}".strip(), self.items(entry, inner, notes), origin(meaning))
                for entry, text in lines]

    def _note_kind(self, kind: Optional[Definition], text: str, scope: Scope, notes: List[Note]) -> None:
        if not kind or _has_note(notes, kind):
            return
        inner = scope.enter(kind, self._names_of_file(kind.node.path))
        whole = " ".join(self.phrase(_text(e), e.node, inner, notes) for e in kind.entries)
        items = [item for entry in kind.entries for item in self.items(entry, inner, notes)]
        notes.append(Note(f"Note: {text} is {whole}", items, origin(kind)))

    def items(self, entry, scope: Scope, notes: List[Note]) -> List[str]:
        return [self.phrase(item, entry.node, scope, notes) for item in entry.items]

    def condition(self, text: str, node: Node, scope: Scope, notes: List[Note]) -> str:
        """A name that is a whole condition, or a whole side of `and` and `or`, is put as a statement."""
        word = re.fullmatch(r"(?:not\s+)?([A-Za-z][\w-]*)", text)
        if word and word.group(1).lower() not in PLAIN_CONDITION:
            known(word.group(1), node, scope)
        done, before, position = "", "", 0
        masked = QUOTED.sub(lambda m: "." * len(m.group()), text)
        for operator in [*OPERATOR.finditer(masked), None]:
            part = text[position:operator.start() if operator else len(text)]
            stated = "" if before == "ends with a name" else self._stated(part, node, scope, notes)
            done += stated or self.phrase(part, node, scope, notes, ends=False)
            before = "ends with a name" if not stated and _ends_with_name(part, scope) else "other"
            if operator:
                done += text[operator.start():operator.end()]
                position = operator.end()
        return done

    def _stated(self, part: str, node: Node, scope: Scope, notes: List[Note]) -> str:
        truth = re.fullmatch(r"this is\s+(not\s+)?an?\s+([A-Za-z][\w -]*)", part.strip(), re.I)
        match = truth or re.fullmatch(r"(not\s+)?<?([A-Za-z][\w -]*)>?", part.strip(), re.I)
        meaning = scope.find(match.group(2)) if match else None
        no = "not " if match and match.group(1) else ""
        if isinstance(meaning, Variable) and not truth:
            return f"{meaning.name} is {no}true"
        if not isinstance(meaning, Definition) or meaning.is_value or (truth and not TRUTH.match(meaning.entries[0].text)):
            return ""
        text = self.meaning(meaning, node, scope, notes, ends=False).rstrip(".")
        if TRUTH.match(text):
            return ("it is not true that " if no else "") + TRUTH.sub("", text, count=1)
        if ARTICLE.match(text):
            return f"this is {no}{_sentence_case(text, 'x')}"
        return no + text


def _has_note(notes: List[Note], meaning: Definition) -> bool:
    return any(note.source == origin(meaning) for note in notes)


def known(name: str, node: Node, scope: Scope) -> Meaning:
    meaning = scope.find(name)
    if meaning is None:
        raise node.error(f"{name} was never loaded or defined above this line")
    if isinstance(meaning, Conflict):
        raise node.error(f"{name} has more than one meaning here, load it in this file: {', '.join(meaning.places)}")
    return meaning


def _text(entry) -> str:
    return entry.node.inner if entry.node.is_tag else entry.text


def _pattern(names: List[str], value: bool):
    if value:
        return re.compile(BRACKETS)
    choices = [BRACKETS]
    if names:
        words = "|".join("[ _]+".join(re.escape(word) for word in name.split("_")) for name in names)
        choices.append(rf"(?P<name>(?<![\w-])(?:{words})(?![\w-]|\.\w))")
    choices.append(UNDERSCORED)
    return re.compile(rf"{CODE}|(?:(?<![\w-])(?P<determiner>{DETERMINERS})\s+)?(?:{'|'.join(choices)})", re.I)


def _is_plain_word(meaning: Meaning, written: str, scope: Scope) -> bool:
    """A variable keeps its name, a placeholder is used in brackets, and a definition may use its own name as a word."""
    if isinstance(meaning, Variable):
        return True
    if not isinstance(meaning, Definition):
        return False
    is_own = bool(scope.inside) and origin(scope.inside[-1]) == origin(meaning)
    return is_own or (meaning.is_placeholder and "_" not in written)


def _in_path(match, scope: Scope) -> bool:
    """A word of a path is left alone. `accept/reject` is no path, because each side is a name."""
    text = match.string
    start = text.rfind(" ", 0, match.end() - 1) + 1
    word = text[start:].split(" ", 1)[0].strip(".,:;?!\"'()")
    return "/" in word and not all(scope.find(part) for part in word.split("/"))


def _joined(match, text: str) -> str:
    """Keeps a value apart from the letters it is written against, as in <attempts>-file."""
    text_around = match.string[max(match.start("brackets") - 2, 0):match.start("brackets") - 1] + match.string[match.end():match.end() + 1]
    before = f"{match.group('determiner')} " if match.groupdict().get("determiner") else ""
    return before + (f"({text})" if re.search(r"[\w/-]", text_around) else text)


def _after_determiner(determiner: Optional[str], text: str, is_value: bool) -> str:
    if not determiner:
        return text
    if is_value:
        return f"{determiner} {text}"
    if determiner.lower() not in ("a", "an"):
        return f"{determiner} {ARTICLE.sub('', text, count=1) if ARTICLE.match(text) else text}"
    if not ARTICLE.match(text) and not TRUTH.match(text):
        text = f"{'an' if text[0].lower() in 'aeiou' else 'a'} {text}"
    return text[0].upper() + text[1:] if determiner[0].isupper() else text[0].lower() + text[1:]


def _sentence_case(text: str, before: str) -> str:
    """A sentence opens with a capital. An article that opened a definition loses its own in the middle of one."""
    if not before.strip():
        return text
    if before.rstrip()[-1] in ".!?":
        return text[0].upper() + text[1:]
    return text[0].lower() + text[1:] if ARTICLE.match(text) else text


def _repeated_noun(replaced: str, match, after: str) -> int:
    """`reviewer agent`, with reviewer as "an agent that ...", says agent once."""
    noun = re.match(r"(?:\w+)\s+(\w+)\s+that\b", replaced)
    if not noun or replaced == match.group():
        return 0
    again = re.match(rf"\s+{re.escape(noun.group(1))}(?![\w-])", after, re.I)
    return again.end() if again else 0


def _ends_with_name(part: str, scope: Scope) -> bool:
    words = part.strip().split(" ")
    return any(isinstance(scope.find(" ".join(words[-n:])), Definition) for n in (1, 2, 3))
