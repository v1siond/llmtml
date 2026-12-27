#!/usr/bin/env python3
"""Translates a folder of llmtml into a folder of instruction files.
Run: python3 compiler/compile.py <source folder> <output folder> [--path name=folder]"""
from __future__ import annotations

import argparse, re, sys
from pathlib import Path, PurePosixPath
from typing import Dict, List, Optional

from reader import LlmtmlError, Source, is_definitions, read
from translator import Translator
from wording import output_path


class Folder:
    """The files of the source folder. Every path is relative to it."""

    def __init__(self, root: Path, trigger_paths: Dict[str, str]):
        self._root, self._trigger_paths = root, trigger_paths
        self.sources: Dict[str, Source] = {}
        self.left_out: List[str] = []
        self.errors: List[str] = []
        for path in sorted(p for p in root.rglob("*") if p.is_file() and p.suffix in (".llmtml", ".md")):
            name = path.relative_to(root)
            if not any(part.startswith(".") for part in name.parts):
                self._add(path, name.as_posix())

    def _add(self, path: Path, name: str) -> None:
        try:
            text = path.read_text(encoding="utf-8-sig")
            if path.suffix == ".md" and not is_definitions(text):
                self.left_out.append(name)
                return
            self.sources[name] = read(name, text)
        except LlmtmlError as error:
            self.errors.append(str(error))
        except UnicodeDecodeError:
            self.errors.append(f"{name}: the file is not UTF-8 text")

    def source(self, path: str) -> Source:
        """A load may name a file that gets no output, such as a page of documentation, which then defines nothing."""
        return self.sources.get(path) or Source(path, [], {})

    def is_folder(self, path: str) -> bool:
        return (self._root / path).is_dir()

    def find(self, path: str) -> Optional[str]:
        """The first part of a path may be a name the trigger gives. The value comes from --path, and without one
        <word>_folder_path is the folder <word>. What isn't in that folder is looked up from the source folder."""
        first, _, rest = path.strip("/").partition("/")
        named = re.fullmatch(r"(.+)_folder_path", first)
        folder = self._trigger_paths.get(first) or (named.group(1) if named else None)
        choices = [f"{folder}/{rest}", rest] if folder and not (self._root / first).exists() else [path.strip("/")]
        return next((str(PurePosixPath(c)) for c in choices if c and (self._root / c).exists()), None)


def translate(folder: Folder) -> Dict[str, str]:
    """The text of every output file by its path. What goes wrong is added to the errors of the folder."""
    outputs: Dict[str, str] = {}
    origins: Dict[str, str] = {}
    translator = Translator(folder)
    for path, source in folder.sources.items():
        target = output_path(path)
        if target in outputs:
            folder.errors.append(f"{path}: {origins[target]} is also written to {target}, rename one of them")
            continue
        try:
            outputs[target], origins[target] = translator.translate(source), path
        except LlmtmlError as error:
            folder.errors.append(str(error))
    return outputs


def trigger_path(text: str) -> List[str]:
    name, separator, folder = text.partition("=")
    if not separator or not name or not folder:
        raise argparse.ArgumentTypeError("write it as name=folder")
    return [name, folder.strip("/")]


def fail(messages: List[str]) -> int:
    print("\n".join(dict.fromkeys(messages)), file=sys.stderr)
    return 1


def main(arguments: List[str]) -> int:
    parser = argparse.ArgumentParser(description="Translates a folder of llmtml into a folder of instruction files.")
    parser.add_argument("source", type=Path, help="the folder that holds the programs")
    parser.add_argument("output", type=Path, help="the folder the instruction files are written to")
    parser.add_argument("--path", action="append", default=[], type=trigger_path, metavar="name=folder",
                        help="the folder, inside the source, of a name that the trigger gives, such as shared_folder_path=shared")
    options = parser.parse_args(arguments)
    source, output = options.source.resolve(), options.output.resolve()
    if not source.is_dir():
        return fail([f"{options.source} is not a folder"])
    if source == output or source in output.parents or output in source.parents:
        return fail(["the output folder can't hold the source folder or be inside it"])
    folder = Folder(source, dict(options.path))
    outputs = {} if folder.errors else translate(folder)
    if folder.errors:
        return fail(folder.errors)
    for name, text in outputs.items():
        target = output / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(text.encode("utf-8"))
    print(f"{len(outputs)} files written to {options.output}")
    if folder.left_out:
        print("Left out, because they hold no llmtml:", *(f"  {name}" for name in folder.left_out), sep="\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
