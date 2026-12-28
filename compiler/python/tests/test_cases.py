"""Runs the command on every case in compiler/cases and compares what it writes and prints, byte for byte.
The README of that folder says what a case holds.
Run: python3 -B -m unittest discover -s compiler/python/tests"""
from __future__ import annotations

import subprocess, sys, tempfile, unittest
from pathlib import Path
from typing import Dict

COMMAND = Path(__file__).resolve().parents[1] / "compile.py"
CASES = Path(__file__).resolve().parents[2] / "cases"


def files(folder: Path) -> Dict[str, bytes]:
    return {str(path.relative_to(folder)): path.read_bytes() for path in folder.rglob("*") if path.is_file()}


class Cases(unittest.TestCase):
    def test_every_case(self):
        cases = sorted(path for path in CASES.iterdir() if path.is_dir())
        self.assertTrue(cases, f"no cases in {CASES}")
        for case in cases:
            with self.subTest(case.name):
                self.check(case)

    def check(self, case: Path) -> None:
        expected = (case / "printed.txt").read_bytes(), files(case / "expected")
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder, "output")
            written = case / "arguments.txt"
            text = written.read_text(encoding="utf-8") if written.exists() else "source\n{output}\n"
            arguments = text.replace("{output}", str(output)).splitlines()
            # The second run writes over the first one and must change nothing.
            for _ in range(2):
                done = subprocess.run([sys.executable, "-B", str(COMMAND), *arguments], cwd=str(case),
                                      stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                self.assertEqual((done.stdout + done.stderr, files(output)), expected)
                self.assertEqual(done.returncode, 0 if (case / "expected").exists() else 1)


if __name__ == "__main__":
    unittest.main()
