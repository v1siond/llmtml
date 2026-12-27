"""The names a line can use, each with its meaning."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set, Tuple, Union

from reader import Definition, Node, Source, key


@dataclass(frozen=True)
class Variable:
    name: str


@dataclass(frozen=True)
class Conflict:
    """A name that two programs give a different meaning, so a file they share can't pick one."""
    places: Tuple[str, ...]


Meaning = Union[Definition, Source, Variable, Conflict]


def origin(meaning: Meaning) -> object:
    """What makes two meanings the same one: the place where they are written."""
    if isinstance(meaning, Definition):
        return meaning.node.path, meaning.node.line
    return meaning.path if isinstance(meaning, Source) else meaning


def place(meaning: Meaning) -> str:
    if isinstance(meaning, Definition):
        return f"{meaning.node.path}:{meaning.node.line}"
    return meaning.path if isinstance(meaning, Source) else str(meaning)


@dataclass
class Scope:
    names: Dict[str, Meaning]
    outer: Optional["Scope"] = None
    variables: Dict[str, Meaning] = field(default_factory=dict)
    # names that a loaded process brings, used when the file gives the name no meaning of its own
    brought: Dict[str, Meaning] = field(default_factory=dict)
    # the definitions and processes this text is written in, the closest one last
    inside: Tuple[Meaning, ...] = ()
    # definitions whose further sentences this output already holds
    noted: Set[object] = field(default_factory=set)
    # names found only when they are written in brackets or with an underscore
    as_written_only: bool = False

    def block(self) -> "Scope":
        """Names are visible to the end of the file, variables only in their block."""
        return Scope(self.names, self.outer, dict(self.variables), self.brought, self.inside, self.noted)

    def enter(self, meaning: Meaning, names: Dict[str, Meaning]) -> "Scope":
        return Scope(names, self, {}, {}, (*self.inside, meaning), self.noted)

    def find(self, name: str) -> Optional[Meaning]:
        found = self.variables.get(key(name)) or self.names.get(key(name)) or self.brought.get(key(name))
        if found or not self.outer:
            return found
        return self.outer.find(name)

    def plain_names(self) -> List[str]:
        """The names that count wherever they are written, the longest first."""
        own = [] if self.as_written_only else [*self.names, *self.variables, *self.brought]
        outer = self.outer.plain_names() if self.outer else []
        return sorted({*own, *outer}, key=lambda name: (-len(name), name))

    def load(self, node: Node, loaded: Dict[str, Meaning]) -> None:
        for name, meaning in loaded.items():
            known = self.names.get(name)
            if known and origin(known) != origin(meaning):
                raise node.error(f"{name} already has a meaning in this file, from {place(known)}")
            self.names[name] = meaning

    def bring(self, given: Dict[str, Meaning]) -> None:
        self.brought = merged(self.brought, given)


def merged(names: Dict[str, Meaning], more: Dict[str, Meaning]) -> Dict[str, Meaning]:
    """Both sets of names. A name that they give different meanings is a conflict, reported where it is used."""
    clashes = {name: Conflict((place(names[name]), place(meaning))) for name, meaning in more.items()
               if name in names and origin(names[name]) != origin(meaning)}
    return {**names, **more, **clashes}
