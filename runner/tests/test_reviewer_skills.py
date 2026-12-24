import importlib.util, io, json, unittest
from contextlib import redirect_stdout
from pathlib import Path

HOOK = Path(__file__).resolve().parents[1] / "reviewer-skills.py"


def load():
    spec = importlib.util.spec_from_file_location("reviewer_skills", HOOK)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def run(mod, data):
    out = io.StringIO()
    with redirect_stdout(out):
        code = mod.main(data)
    return code, out.getvalue()


class ReviewerSkills(unittest.TestCase):
    def setUp(self):
        self.mod = load()

    def test_reviewer_start_gets_program(self):
        code, out = run(self.mod, {"hook_event_name": "SubagentStart", "agent_type": "goldfish-critic"})
        context = json.loads(out)["hookSpecificOutput"]["additionalContext"]
        self.assertEqual(code, 0)
        for text in ("load reviewer skills", "Reviewer Skills Process", "<define complex_review>"):
            self.assertIn(text, context)

    def test_other_agent_start_gets_nothing(self):
        self.assertEqual(run(self.mod, {"hook_event_name": "SubagentStart", "agent_type": "general-purpose"}), (0, ""))

    def test_other_event_gets_nothing(self):
        self.assertEqual(run(self.mod, {"hook_event_name": "SubagentStop", "agent_type": "goldfish-critic"}), (0, ""))

    def test_missing_program_file_is_named(self):
        self.mod.FILES = self.mod.FILES + ("hooks/none.llmtml",)
        code, out = run(self.mod, {"hook_event_name": "SubagentStart", "agent_type": "goldfish-critic"})
        self.assertIn("hooks/none.llmtml", json.loads(out)["hookSpecificOutput"]["additionalContext"])


if __name__ == "__main__":
    unittest.main()
