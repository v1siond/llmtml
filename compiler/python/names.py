"""Resolves every load statement of the folder before anything is translated."""
from __future__ import annotations

import re
from dataclasses import replace
from pathlib import PurePosixPath
from typing import Dict, List, Optional, Tuple

from folder import Folder
from nodes import Definition, LlmtmlError, Meaning, Node, Source, Variable, content, key, keyword, walk
from reader import assignment, check_name, file_name, is_process, load_parts, only_defines, title
from scope import is_same, merge, place


class Names:
    """`own` holds every name a file defines or loads, by file. `_loads` holds the names each load line introduces,
    by file and line."""

    def __init__(self, folder: Folder):
        self.folder = folder
        self.own: Dict[str, Dict[str, Meaning]] = {}
        self.errors: List[str] = []
        self._loads: Dict[Tuple[str, int], Dict[str, Meaning]] = {}
        for source in folder.sources:
            self._resolve(source)

    def _resolve(self, source: Source) -> None:
        self.own[source.path] = defined(source)
        try:
            for node in walk(source.nodes):
                self._resolve_line(node, self.own[source.path])
        except LlmtmlError as error:
            self.errors.append(str(error))

    def _resolve_line(self, node: Node, own: Dict[str, Meaning]) -> None:
        items, path = load_parts(node) or ([], "")
        if not items or not self._is_path(path):
            return
        if node.children:
            raise LlmtmlError(node.children[0], "nothing can be written under a load statement")
        target = self.folder.find(path)
        if target is None:
            raise LlmtmlError(node, f"{path} is not in the source folder")
        loaded: Dict[str, Meaning] = {}
        for name, new_name in items:
            meaning = self._meaning(node, target, name, own)
            known_as = new_name or (meaning.name if isinstance(meaning, Definition) else name)
            check_name(known_as, node)
            new_key = key(known_as)
            if new_key in own and not is_same(own[new_key], meaning):
                raise LlmtmlError(node, f"{new_key} already has a meaning in this file, from {place(own[new_key])}")
            loaded[new_key] = own[new_key] = meaning
        self._loads[node.path, node.line] = loaded

    def _is_path(self, path: str) -> bool:
        """Anything else after `from` is a name of the program or plain words, so the line is an instruction."""
        looks_like_one = " " not in path and ("/" in path or bool(re.search(r"\.(md|llmtml)$", path)))
        return looks_like_one or self.folder.find(path) is not None

    def _meaning(self, node: Node, target: str, name: str, own: Dict[str, Meaning]) -> Meaning:
        if self.folder.is_folder(target):
            return self._process(node, target, name)
        definitions = defined(self.folder.source(target))
        if key(name) in definitions:
            return definitions[key(name)]
        kind_name, _, thing = name.partition(" ")
        if key(thing) not in definitions:
            raise LlmtmlError(node, f"{target} does not define {name}")
        kind = own.get(key(kind_name))
        if not isinstance(kind, Definition):
            raise LlmtmlError(node, f"{kind_name} was never loaded or defined above this line")
        return replace(definitions[key(thing)], kind=kind)

    def _process(self, node: Node, target: str, name: str) -> Source:
        """The file with that name wins, then the file whose Process Name is that name."""
        inside = [s for s in self.folder.sources if str(PurePosixPath(s.path).parent) == target and is_process(s)]
        found = [s for s in inside if key(file_name(s)) == key(name)] or [s for s in inside if key(title(s)) == key(name)]
        if not found:
            raise LlmtmlError(node, f"{target} has no process named {name}")
        return found[0]

    def loaded_at(self, node: Node) -> Optional[Tuple[Dict[str, Meaning], Dict[str, Meaning]]]:
        """The names a load line introduces, with the names its processes bring. None when it loads nothing here."""
        loaded = self._loads.get((node.path, node.line))
        return None if loaded is None else (loaded, self._brought(loaded))

    def _brought(self, loaded: Dict[str, Meaning]) -> Dict[str, Meaning]:
        names: Dict[str, Meaning] = {}
        for _, meaning in sorted(loaded.items(), key=lambda item: item[0]):
            names = merge(names, self.own[meaning.path]) if isinstance(meaning, Source) else names
        return names

    def inherited(self, source: Source, seen: Tuple[str, ...] = ()) -> Dict[str, Meaning]:
        """The names a process has from the programs that load it. A process is carried out inside such a program,
        so it knows what the program knows."""
        names: Dict[str, Meaning] = {}
        for program in self.folder.sources if source.path not in seen else ():
            own = self.own[program.path]
            if not any(isinstance(meaning, Source) and meaning.path == source.path for meaning in own.values()):
                continue
            around = self.inherited(program, (source.path, *seen))
            names = merge(names, {**around, **self._brought(own), **self._variables(program, source), **own})
        return names

    def _variables(self, program: Source, process: Source) -> Dict[str, Meaning]:
        """What a program sets, itself or in the files it loads from. We can't know the order from here, so a process
        knows all of it."""
        reached, following = {process.path}, [program.path]
        while following:
            path = following.pop()
            reached.add(path)
            meanings = self.own.get(path, {}).values()
            following += {written_in(one) for one in meanings} - reached
        others = sorted(reached - {process.path, program.path})
        sources = [*map(self.folder.source, others), program]
        return assigned_in(sources)

    def all(self) -> Dict[str, Meaning]:
        """Every value of the folder and every definition of the files that only define names, for a text that names what
        its program loads or sets."""
        names: Dict[str, Meaning] = {}
        for source in self.folder.sources:
            names = merge(names, defined(source)) if only_defines(source) else names
        return {**assigned_in(self.folder.sources), **names}


def defined(source: Source) -> Dict[str, Meaning]:
    """The names a file defines itself. They hold in the whole file."""
    return {key(one.name): one for one in source.definitions}


def written_in(meaning: Meaning) -> str:
    return meaning.path if isinstance(meaning, Source) else meaning.node.path


def assigned_in(sources: List[Source]) -> Dict[str, Meaning]:
    return {name: one for source in sources for name, one in assigned(source.nodes).items()}


def assigned(nodes: List[Node]) -> Dict[str, Meaning]:
    lines = [assignment(line) for node in nodes for line in carried_out(node)]
    return {key(found[0]): Variable(found[0]) for found in lines if found}


def carried_out(node: Node) -> List[Node]:
    """The plain lines that can set a value. A plain line under a dash or a definition is text, so it sets nothing."""
    if node.type in ("plain", "set"):
        return [node]
    if content(node) not in (None, "process"):
        return []
    is_block = node.type == "tag" and keyword(node) != "define"
    return [found for child in node.children if is_block or child.type != "plain" for found in carried_out(child)]
