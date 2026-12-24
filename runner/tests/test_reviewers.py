"""Tests for reviewers.py and for the two hooks that use its list."""
import importlib.util, os, tempfile, unittest
from pathlib import Path

RUNNER = Path(__file__).resolve().parents[1]
TYPES = ("goldfish-codebase", "goldfish-comprehension", "goldfish-concept", "goldfish-critic", "goldfish-readiness")


def load(name):
    spec = importlib.util.spec_from_file_location(name.replace("-", "_"), RUNNER / f"{name}.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


class Reviewers(unittest.TestCase):
    def setUp(self):
        os.environ.pop("REPORT_REVIEW_REVIEWERS", None)

    def program(self, definitions):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        (Path(tmp.name) / "shared").mkdir()
        (Path(tmp.name) / "shared" / "definitions.llmtml").write_text(definitions)
        return Path(tmp.name)

    def test_types_come_from_the_definitions_file(self):
        program = self.program("<define AI SLOP>\n  text\n<define reviewer_types>\n  one, two\n<define other>\n  three\n")
        self.assertEqual(load("reviewers").reviewer_types(program), ("one", "two"))

    def test_env_list_wins_over_the_file(self):
        os.environ["REPORT_REVIEW_REVIEWERS"] = "x,,y"
        self.addCleanup(os.environ.pop, "REPORT_REVIEW_REVIEWERS", None)
        self.assertEqual(load("reviewers").reviewer_types(self.program("<define reviewer_types>\n  one\n")), ("x", "y"))

    def test_file_without_the_definition_gives_no_types(self):
        self.assertEqual(load("reviewers").reviewer_types(self.program("<define AI SLOP>\n  text\n")), ())

    def test_repo_definitions_name_the_five_reviewers(self):
        self.assertEqual(load("reviewers").reviewer_types(RUNNER.parent), TYPES)

    def test_both_hooks_use_the_list_of_the_definitions(self):
        for name in ("reviewer-writes", "reviewer-skills"):
            self.assertEqual(load(name).REVIEWERS, load("reviewers").reviewer_types(RUNNER.parent), name)


if __name__ == "__main__":
    unittest.main()
