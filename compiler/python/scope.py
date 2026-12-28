"""The names a line can use."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

from nodes import Conflict, Definition, Meaning, Source, Variable, key


@dataclass
class Scope:
    """`names` holds what the file defines and loads, `brought` what a loaded process brings, and `variables` what
    has been set so far. `inside` lists the definitions and processes the text is written in, the closest one first.
    In a scope with `only_as_written`, a name is found only in brackets or with an underscore. `in_condition` says that
    the text is part of a condition."""
    names: Dict[str, Meaning]
    outer: Optional["Scope"] = None
    inside: Tuple[Meaning, ...] = ()
    brought: Dict[str, Meaning] = field(default_factory=dict)
    variables: Dict[str, Meaning] = field(default_factory=dict)
    only_as_written: bool = False
    in_condition: bool = False

    def enter(self, meaning: Meaning, names: Dict[str, Meaning]) -> "Scope":
        """The scope of a text that is written in another place and used here. The values set so far hold in it too."""
        return Scope(dict(names), self, (meaning, *self.inside), variables=dict(self.variables),
                     in_condition=self.in_condition)

    def leave(self, inner: "Scope") -> None:
        """Back from a text that was carried out. Its variables hold for as long as the program is used, so they stay."""
        self.variables.update(inner.variables)

    def load(self, names: Dict[str, Meaning], brought: Dict[str, Meaning]) -> None:
        """The names of a load statement hold from its line on, also when the name had a value before."""
        for name in (*names, *brought):
            self.variables.pop(name, None)
        self.names.update(names)
        merged = merge(self.brought, brought)
        self.brought.update(merged)

    def set(self, name: str) -> None:
        self.variables[key(name)] = Variable(name)

    def find(self, name: str) -> Optional[Meaning]:
        found = self.variables.get(key(name)) or self.names.get(key(name)) or self.brought.get(key(name))
        return found or (self.outer.find(name) if self.outer else None)

    def plain_names(self) -> List[str]:
        """The names that count wherever they are written, the longest first."""
        return sorted(set(self._all_names()), key=lambda name: (-len(name), name))

    def _all_names(self) -> List[str]:
        if self.only_as_written:
            return []
        return [*self.names, *self.brought, *self.variables, *(self.outer._all_names() if self.outer else [])]

    def is_own(self, meaning: Optional[Meaning]) -> bool:
        """Says whether a text uses the name it is the meaning of, which is then an ordinary word."""
        return meaning is not None and any(is_same(one, meaning) for one in self.inside[:1])

    def is_inside(self, meaning: Meaning) -> bool:
        return any(is_same(one, meaning) for one in self.inside)


def merge(names: Dict[str, Meaning], more: Dict[str, Meaning]) -> Dict[str, Meaning]:
    """Both sets of names. A name with a different meaning in each one becomes a conflict."""
    clashes = {name: conflict(names[name], more[name]) for name in more
               if name in names and not is_same(names[name], more[name])}
    return {**names, **more, **clashes}


def conflict(one: Meaning, other: Meaning) -> Conflict:
    places = one.places if isinstance(one, Conflict) else (place(one),)
    return Conflict(tuple(dict.fromkeys((*places, place(other)))))


def is_same(one: Meaning, other: Meaning) -> bool:
    return place(one) == place(other)


def place(meaning: Meaning) -> str:
    """Where a meaning is written, which is also what makes two meanings the same one."""
    if isinstance(meaning, Definition):
        return f"{meaning.node.path}:{meaning.node.line}"
    if isinstance(meaning, Source):
        return meaning.path
    return f"the variable {key(meaning.name)}" if isinstance(meaning, Variable) else ", ".join(meaning.places)
