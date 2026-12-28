"""Puts the meaning of a name in place of the name, inside a sentence or a condition.

Every function gets the notes of the line so far and adds to them. A note is what a meaning says beyond the
sentence that fits in the line."""
from __future__ import annotations

import re
from dataclasses import replace
from typing import Dict, List, Optional, Tuple

from markdown import Line
from nodes import (LETTER, SENTENCE_END, Conflict, Definition, Entry, LlmtmlError, Meaning, Node, Source, Variable, any_case,
                   has_path_at_end, output_path, small, without_full_stop)
from reader import has_statements, is_placeholder, is_value, lines_of_text, list_items, mask_quoted, title
from scope import Scope, is_same, place

DETERMINERS = any_case("a|an|the|every|each|any|no|this|that|these|those|another|some|my|your|his|her|its|our|their")
ARTICLE = re.compile(rf"(?:{any_case('an?|the')}) +")
TRUTH = re.compile(rf"{any_case('true (?:when|if)')} +")
AND_OR = re.compile(rf"(?<![\w-])(?:{any_case('and|or')})(?![\w-])")
OPERATOR = re.compile(rf"( *, *(?:(?:{any_case('and|or')}) +)?| +(?:{any_case('and|or')}) +)")
NOT = any_case("not")
SINGLE_WORD = re.compile(rf"(?:{NOT} +)?({LETTER}[\w-]*)")
THIS_IS_A = re.compile(rf" *{any_case('this is')} +({NOT} +)?{any_case('an?')} +({LETTER}[\w -]*)")
WHOLE_SIDE = re.compile(rf" *({NOT} +)?<?({LETTER}[\w -]*?)>? *")
VOWEL = re.compile(any_case("a|e|i|o|u"))
VALUE_PATTERN = re.compile(rf"<(?P<brackets>{LETTER}[^<>]*)>")
UNDERSCORED = rf"(?P<underscored>(?<![\w/.-]){LETTER}[\w-]*_[\w-]*(?![\w/-]|\.\w))"
# One word that follows `if` and is no name. The page on names writes `if exist`.
PLAIN_CONDITIONS = ("exist", "exists")


class Wording:
    def __init__(self, own: Dict[str, Dict[str, Meaning]]):
        """`own` holds the names of every file, for the definitions written in it."""
        self._own = own

    def phrase(self, text: str, node: Node, scope: Scope, notes: List[Line], ends: bool = True, value: bool = False) -> str:
        """The text with every name replaced. Without `ends` something follows the text, so a long meaning is cut
        to its first sentence. With `value` only a name in brackets is a name, because the text is a command or a
        path."""
        pattern = VALUE_PATTERN if value else name_pattern(scope)
        done, position = "", 0
        match = pattern.search(text)
        while match:
            done += text[position:match.start()]
            words = self._replacement(match, node, scope, notes, ends)
            position = match.end() + repeated_noun(words, match) + extra_stop(words, text[match.end():])
            done += words if words == match.group() else fitted_in(words, match, scope)
            match = pattern.search(text, position)
        return done + text[position:]

    def _replacement(self, match, node: Node, scope: Scope, notes: List[Line], ends: bool) -> str:
        found = match.groupdict()
        brackets = found.get("brackets")
        written = brackets or found.get("name") or found.get("underscored")
        if not written or (not brackets and in_path(match, scope)):
            return match.group()
        meaning = known(written, node, scope)
        if not brackets and is_plain_word(meaning, written, scope):
            return match.group()
        if isinstance(meaning, Variable):
            return after_determiner(found.get("determiner"), apart(match, f"the value of {meaning.name}"), False)
        after = match.string[match.end():]
        ends = ends and bool(re.fullmatch(r"[ .!?]*", after))
        words = self.meaning(meaning, node, scope, notes, ends)
        is_a_value = isinstance(meaning, Definition) and is_value(meaning)
        words = without_full_stop(words) if not is_a_value and (after or not ends) else words
        return after_determiner(found.get("determiner"), words, is_a_value)

    def meaning(self, meaning: Meaning, node: Node, scope: Scope, notes: List[Line], ends: bool) -> str:
        """The meaning as part of a sentence. What doesn't fit in the sentence goes to the notes."""
        if isinstance(meaning, Source):
            return f"the process {title(meaning)} ({output_path(meaning.path)})"
        if is_value(meaning):
            return ", ".join(self.value(meaning, node, scope, notes))
        check_usable(meaning, node, scope)
        inner = scope.enter(meaning, self._own[meaning.node.path])
        first, *others = lines_of_text(meaning.entries)
        if ends and not others and not first.items:
            words = self.phrase(first.text, first.node, inner, notes)
            self.note_kind(meaning, without_full_stop(words), scope, notes)
            return words
        sentence, rest = first_sentence(first.text)
        # The list goes to a note, so the colon that opened it goes too.
        sentence = sentence.rstrip(":") if first.items else sentence
        words = self.phrase(sentence, first.node, inner, notes, ends=False)
        if not is_noted(notes, meaning):
            self._note_rest(meaning, [Entry(first.node, rest, first.items, []), *others], inner, notes)
        self.note_kind(meaning, without_full_stop(words), scope, notes)
        return words

    def concept(self, one: Definition, node: Node, scope: Scope, notes: List[Line]) -> str:
        """What a value holds when it is a concept."""
        words = without_full_stop(self.meaning(one, node, scope, notes, ends=False))
        words = words[:1].lower() + words[1:]
        return f"{words}, and to false when it isn't" if TRUTH.match(words) else words

    def value(self, one: Definition, node: Node, scope: Scope, notes: List[Line]) -> List[str]:
        """What a value holds: its items, or its text as the only one. Everything else written with it goes to the
        notes."""
        check_usable(one, node, scope)
        inner = scope.enter(one, self._own[one.node.path])
        first, *others = lines_of_text(one.entries)
        items = list_items(one)
        parts = ([self.phrase(item, first.node, inner, notes, ends=False) for item in items]
                 or [self.phrase(first.text, first.node, inner, notes, value=True)])
        # What the first line has besides the value: the text over a list, or the list under a placeholder.
        over = first.text.rstrip(":") if items and first.items else ""
        if not is_noted(notes, one):
            self._note_rest(one, [Entry(first.node, over, [] if items else first.items, []), *others], inner, notes)
        self.note_kind(one, ", ".join(parts), scope, notes)
        return parts

    def _note_rest(self, meaning: Definition, lines: List[Entry], inner: Scope, notes: List[Line]) -> None:
        inner = replace(inner, in_condition=False)
        for line in lines:
            if not line.text and not line.items:
                continue
            words = self.phrase(line.text, line.node, inner, notes)
            items = self.items(line, inner, notes)
            notes.append(Line(f"Note: {words or 'this list goes with it:'}", items, place(meaning)))

    def note_kind(self, one: Definition, words: str, scope: Scope, notes: List[Line]) -> None:
        """Adds what the kind of a definition says about it. One line says it once for each thing."""
        kind = one.kind
        if not kind:
            return
        both = f"{place(one)} is {place(kind)}"
        if any(note.place == both for note in notes):
            return
        inner = replace(scope.enter(kind, self._own[kind.node.path]), in_condition=False)
        lines = lines_of_text(kind.entries)
        whole = " ".join([self.phrase(line.text, line.node, inner, notes) for line in lines])
        items = [item for line in lines for item in self.items(line, inner, notes)]
        notes.append(Line(f"Note: {words} is {whole}", items, both))

    def items(self, entry: Entry, scope: Scope, notes: List[Line]) -> List[str]:
        """The items of the list under a line, with their names replaced."""
        return [self.phrase(item, entry.node, scope, notes) for item in entry.items]

    def condition(self, text: str, node: Node, scope: Scope, notes: List[Line]) -> str:
        """The words of a condition. A name that is a whole condition, or a whole side of `and` and `or`, becomes a
        statement, such as "this is an order that arrived after closing time"."""
        scope = replace(scope, in_condition=True)
        word = SINGLE_WORD.fullmatch(text)
        if word and small(word.group(1)) not in PLAIN_CONDITIONS:
            known(word.group(1), node, scope)
        done, position, after_name = "", 0, False
        sides = OPERATOR.split(mask_quoted(text))
        for index, masked in enumerate(sides):
            part = text[position:position + len(masked)]
            position += len(masked)
            if index % 2:
                done += part
                continue
            # "you're a cook or waiter": the side after `or` leans on the words before it, so it is a statement only when
            # its meaning is one that can be true.
            stated = self._stated(part, after_name, index < len(sides) - 1, node, scope, notes)
            done += self.phrase(part, node, scope, notes, ends=False) if stated is None else stated
            after_name = after_name if stated is not None else ends_with_name(part, scope)
        return done

    def _stated(self, part: str, leans: bool, goes_on: bool, node: Node, scope: Scope,
                notes: List[Line]) -> Optional[str]:
        truth = THIS_IS_A.fullmatch(part)
        found = truth or WHOLE_SIDE.fullmatch(part)
        meaning = scope.find(found.group(2)) if found else None
        no = "not " if found and found.group(1) else ""
        if isinstance(meaning, Variable) and not truth and not leans:
            return f"{meaning.name} is {no}true"
        if not isinstance(meaning, Definition) or scope.is_own(meaning) or is_value(meaning):
            return None
        if (truth or leans) and not TRUTH.match(meaning.entries[0].text):
            return None
        words = without_full_stop(self.meaning(meaning, node, scope, notes, ends=False))
        if not no or not TRUTH.match(words):
            return statement(words, no, scope)
        # What comes after "it is not true that" belongs to it, so another side of the condition stays outside.
        denied = f"it is not true that {statement(words, '', scope)}"
        return f"({denied})" if goes_on else denied


def is_concept(one: Definition) -> bool:
    """Says whether a definition is a concept that a value can hold: a thing, or something that is true or false."""
    text = one.entries[0].text
    return not has_statements(one) and bool(re.match(rf"{any_case('an?')} +", text) or TRUTH.match(text))


def name_pattern(scope: Scope):
    words = "|".join("[ _]+".join((any_case(re.escape(word)) for word in name.split("_"))) for name in scope.plain_names())
    name = rf"(?P<name>(?<![\w-])(?:{words})(?![\w-]|\.\w))|" if words else ""
    return re.compile(rf"(?P<code>`[^`]*`)|(?:(?<![\w-])(?P<determiner>{DETERMINERS}) +)?"
                      rf"(?:<(?P<brackets>{LETTER}[^<>]*)>|{name}{UNDERSCORED})")


def known(name: str, node: Node, scope: Scope) -> Meaning:
    """The meaning of a name, or an error when it has none or more than one."""
    meaning = scope.find(name)
    if meaning is None:
        raise LlmtmlError(node, f"{name} was never loaded or defined above this line")
    if isinstance(meaning, Conflict):
        raise LlmtmlError(node, f"{name} has more than one meaning here, load it in this file: {', '.join(meaning.places)}")
    return meaning


def begins_with_value(text: str, scope: Scope) -> bool:
    """Says whether a line opens with a value, which can be a command or a path and keeps its small letter."""
    match = name_pattern(scope).match(text)
    if not match or match.group("determiner"):
        return False
    found = match.groupdict()
    written = found["brackets"] or found.get("name") or found["underscored"]
    meaning = scope.find(written) if written else None
    if not isinstance(meaning, Definition) or not is_value(meaning):
        return False
    return bool(found["brackets"]) or not (in_path(match, scope) or is_plain_word(meaning, written, scope))


def fitted_in(words: str, match, scope: Scope) -> str:
    """The meaning with the letter and the brackets it needs in its place. A value keeps its first letter."""
    found = match.groupdict()
    meaning = scope.find(found["brackets"] or found.get("name") or found.get("underscored"))
    if found.get("determiner") or not isinstance(meaning, Definition) or not is_value(meaning):
        words = sentence_case(words, match.string[:match.start()])
    # In "no guest who eats and pays" the brackets begin after `no`. An article is a part of the meaning.
    word = found.get("determiner") or "a"
    begins = 0 if small(word) in ("a", "an") else len(word) + 1
    return words[:begins] + in_brackets(words[begins:], scope)


def in_brackets(words: str, scope: Scope) -> str:
    """A condition reads another way when a meaning brings its own `and` or `or`, so that meaning stays together."""
    is_open = scope.in_condition and AND_OR.search(re.sub(r"\([^()]*\)", "", mask_quoted(words)))
    return f"({words})" if is_open else words


def is_plain_word(meaning: Meaning, written: str, scope: Scope) -> bool:
    """A variable keeps its name, a placeholder is used in brackets or with its underscore, and a definition or a
    process may use its own name as an ordinary word."""
    if isinstance(meaning, Variable):
        return True
    return scope.is_own(meaning) or (isinstance(meaning, Definition) and is_placeholder(meaning) and "_" not in written)


def in_path(match, scope: Scope) -> bool:
    """A word of a path is left alone. `accept/reject` is no path, because each side is a name."""
    first = match.string[:match.end()].split(" ")[-1]
    last = match.string[match.end():].split(" ")[0]
    word = (first + last).strip(".,:;?!\"'()")
    return "/" in word and not all(scope.find(part) for part in word.split("/"))


def apart(match, words: str) -> str:
    """Keeps a value apart from the letters it is written against, as in <attempts>-file."""
    is_joined_before = not match.groupdict().get("determiner") and re.search(r"[\w/-]$", match.string[:match.start()])
    return f"({words})" if is_joined_before or re.match(r"[\w/-]", match.string[match.end():]) else words


def check_usable(one: Definition, node: Node, scope: Scope) -> None:
    if scope.is_inside(one):
        raise LlmtmlError(node, f"the definition of {one.name} uses itself")
    if has_statements(one):
        raise LlmtmlError(node, f"{one.name} holds statements, so it is used only in a tag that begins with its name")


def is_noted(notes: List[Line], meaning: Definition) -> bool:
    return any(note.place == place(meaning) for note in notes)


def statement(words: str, no: str, scope: Scope) -> str:
    if TRUTH.match(words):
        return in_brackets(TRUTH.sub("", words, count=1), scope)
    if ARTICLE.match(words):
        return f"this is {no}{in_brackets(words[0].lower() + words[1:], scope)}"
    return no + in_brackets(words, scope)


def ends_with_name(part: str, scope: Scope) -> bool:
    words = part.strip(" ").split(" ")
    return any(isinstance(scope.find(" ".join(words[-count:])), Definition) for count in (1, 2, 3))


def extra_stop(words: str, rest: str) -> int:
    """A path that ends in dots or a slash needs no full stop after it, because one more dot would make another path."""
    return int(has_path_at_end(words) and bool(re.match(r"\.(?![\w.])", rest)))


def after_determiner(determiner: Optional[str], words: str, value: bool) -> str:
    if not determiner:
        return words
    if value:
        return f"{determiner} {words}"
    if small(determiner) not in ("a", "an"):
        return f"{determiner} {words[ARTICLE.match(words).end():] if ARTICLE.match(words) else words}"
    if not ARTICLE.match(words) and not TRUTH.match(words):
        words = f"{'an' if VOWEL.match(words) else 'a'} {words}"
    return (words[:1].upper() if determiner[0] == "A" else words[:1].lower()) + words[1:]


def sentence_case(words: str, before: str) -> str:
    """A sentence opens with a capital. An article that opened a definition loses its own in the middle of one."""
    before = before.strip(" ")
    if not before:
        return words
    if re.search(rf"{SENTENCE_END}$", before):
        return words[:1].upper() + words[1:]
    return words[0].lower() + words[1:] if ARTICLE.match(words) else words


def repeated_noun(words: str, match) -> int:
    """`cook helper`, with cook as "a helper that ...", says helper once."""
    noun = re.match(r"\w+ +(\w+) +that(?!\w)", words)
    if not noun or words == match.group():
        return 0
    again = re.match(rf" +{any_case(noun.group(1))}(?![\w-])", match.string[match.end():])
    return again.end() if again else 0


def first_sentence(text: str) -> Tuple[str, str]:
    """A sentence ends before a capital letter, and a title such as "Mr." ends none."""
    for end in re.finditer(rf"{SENTENCE_END}( +)", text):
        following, sentence = text[end.end():], text[:end.start(1)]
        is_capital = following[:1].lower() != following[:1]
        if is_capital and not re.search(rf"(?<!{LETTER})(?:Mr|Mrs|Ms|Dr|St)\.$", sentence):
            return sentence, following
    return text, ""
