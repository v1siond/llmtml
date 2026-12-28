#!/usr/bin/env python3
"""Translates a folder of llmtml into a folder of instruction files.
Run: python3 compiler/python/compile.py <source folder> <output folder> [--path name=folder]"""
from __future__ import annotations

import os, sys
from pathlib import Path
from typing import Dict, List, Tuple

from folder import Folder
from names import Names
from nodes import LlmtmlError, output_path
from translator import Translator

USAGE = "Usage: <source folder> <output folder> [--path name=folder]"


class Stop(Exception):
    """What went wrong, one message a line."""


def run(arguments: List[str]) -> str:
    """Runs the command and gives the text to print."""
    source, output, trigger_paths = read_arguments(arguments)
    check_folders(source, output)
    folder = Folder(Path(source), trigger_paths)
    stop_on(folder.errors)
    stop_on(same_targets(folder))
    names = Names(folder)
    stop_on(names.errors)
    files = translate(folder, names)
    for path, text in files:
        write(output, path, text)
    return printed(len(files), folder.left_out)


def write(output: str, path: str, text: str) -> None:
    target = Path(output, path)
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(text.encode("utf-8"))
    except OSError:
        raise Stop(f"{path} can't be written in {output}")


def read_arguments(arguments: List[str]) -> Tuple[str, str, Dict[str, str]]:
    folders: List[str] = []
    trigger_paths: Dict[str, str] = {}
    rest = iter(arguments)
    for argument in rest:
        if not argument.startswith("--"):
            folders.append(argument)
            continue
        name, _, folder = next(rest, "").partition("=")
        if argument != "--path" or not name or not folder:
            raise Stop(USAGE)
        trigger_paths[name] = folder.strip("/")
    if len(folders) != 2:
        raise Stop(USAGE)
    return folders[0], folders[1], trigger_paths


def check_folders(source: str, output: str) -> None:
    if not os.path.isdir(source):
        raise Stop(f"{source} is not a folder")
    inside, outside = os.path.join(os.path.abspath(source), ""), os.path.join(os.path.abspath(output), "")
    if inside.startswith(outside) or outside.startswith(inside):
        raise Stop("the output folder can't hold the source folder or be inside it")
    place = Path(os.path.abspath(output))
    if not next(folder for folder in (place, *place.parents) if folder.exists()).is_dir():
        raise Stop(f"{output} can't be a folder, because there is a file in its place")


def same_targets(folder: Folder) -> List[str]:
    first: Dict[str, str] = {}
    clashes = [(output_path(source.path), source.path) for source in folder.sources
               if first.setdefault(output_path(source.path), source.path) != source.path]
    return [f"{path}: {first[target]} is also written to {target}, rename one of them" for target, path in sorted(clashes)]


def translate(folder: Folder, names: Names) -> List[Tuple[str, str]]:
    translator = Translator(names)
    files: List[Tuple[str, str]] = []
    errors: List[str] = []
    for source in folder.sources:
        try:
            files.append((output_path(source.path), translator.translate(source)))
        except LlmtmlError as error:
            errors.append(str(error))
    stop_on(errors)
    return files


def stop_on(errors: List[str]) -> None:
    if errors:
        raise Stop("\n".join(dict.fromkeys(errors)))


def printed(count: int, left_out: List[str]) -> str:
    files = "1 file written\n" if count == 1 else f"{count} files written\n"
    names = "".join(f"  {path}\n" for path in left_out)
    return f"{files}Left out, because they hold no llmtml:\n{names}" if left_out else files


if __name__ == "__main__":
    try:
        sys.stdout.write(run(sys.argv[1:]))
    except Stop as stop:
        sys.exit(str(stop))
