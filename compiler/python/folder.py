"""The files of the source folder. Every path in it is relative to that folder."""
from __future__ import annotations

import os, re
from pathlib import Path
from typing import Dict, List, Optional

from nodes import LlmtmlError, Source
from reader import is_llmtml, read


class Folder:
    def __init__(self, root: Path, trigger_paths: Dict[str, str]):
        self.root, self._trigger_paths = root, trigger_paths
        self.sources: List[Source] = []
        self.left_out: List[str] = []
        self.errors: List[str] = []
        for path in sorted(self._files("")):
            self._add(path)

    def _files(self, inside: str) -> List[str]:
        """A folder that is a link is not entered, because a link can lead back to a folder above it."""
        found: List[str] = []
        for item in os.scandir(self.root / inside):
            path = f"{inside}/{item.name}".lstrip("/")
            if item.name.startswith("."):
                continue
            if item.is_dir(follow_symlinks=False):
                found += self._files(path)
                continue
            found += [path] if item.is_file() and Path(path).suffix in (".llmtml", ".md") else []
        return found

    def _add(self, path: str) -> None:
        try:
            text = (self.root / path).read_bytes().decode("utf-8")
            text = text[1:] if text.startswith("\ufeff") else text
            if path.endswith(".md") and not is_llmtml(text):
                self.left_out.append(path)
                return
            self.sources.append(read(path, text))
        except UnicodeDecodeError:
            self.errors.append(f"{path}: the file is not UTF-8 text")
        except LlmtmlError as error:
            self.errors.append(str(error))

    def source(self, path: str) -> Source:
        """A page of documentation can be named in a load too, and it defines nothing."""
        return next((source for source in self.sources if source.path == path), Source(path))

    def is_folder(self, path: str) -> bool:
        return (self.root / path).is_dir()

    def find(self, path: str) -> Optional[str]:
        """Finds what the path of a load names. The first part may be a name that the trigger gives. Its folder
        comes from `--path`, and without one `<word>_folder_path` is the folder `<word>`. What isn't in that folder
        is looked up from the source folder."""
        path = clean(path)
        first, _, rest = path.partition("/")
        ending = re.fullmatch(r"(.+)_folder_path", first)
        named = self._trigger_paths.get(first) or (ending.group(1) if ending else None)
        is_given = named is not None and not self._exists(first)
        choices = [clean(f"{named}/{rest}"), rest] if is_given else [path]
        return next((choice for choice in choices if choice and self._exists(choice)), None)

    def _exists(self, path: str) -> bool:
        """A path that leads out of the source folder names nothing in it."""
        return not path.startswith("..") and (self.root / path).exists()


def clean(path: str) -> str:
    """The path without empty parts, `.` and `..`. We do it ourselves, because each language cleans a path in its own
    way."""
    parts: List[str] = []
    for part in path.split("/"):
        if part == ".." and parts and parts[-1] != "..":
            parts.pop()
            continue
        parts += [part] if part not in ("", ".") else []
    return "/".join(parts)
