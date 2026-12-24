"""Tests for reviewer-writes.py."""
import contextlib, importlib.util, io, tempfile, unittest
from pathlib import Path

HOOK = Path(__file__).resolve().parents[1] / "reviewer-writes.py"


def load(state: Path):
    spec = importlib.util.spec_from_file_location("reviewer_writes", HOOK)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    m.STATE = state
    return m


def run(m, data):
    err = io.StringIO()
    with contextlib.redirect_stderr(err):
        return m.main(data), err.getvalue()


class ReviewerWrites(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.state = Path(self.tmp.name) / "state"
        self.m = load(self.state)

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, path, agent_type="goldfish-critic", tool="Write"):
        return dict(hook_event_name="PreToolUse", tool_name=tool, agent_id="a1", agent_type=agent_type,
                    tool_input=dict(file_path=str(path)))

    def test_reviewer_write_inside_state_passes(self):
        self.assertEqual(run(self.m, self.write(self.state / "pass-a1"))[0], 0)

    def test_reviewer_write_outside_state_is_blocked(self):
        code, err = run(self.m, self.write(Path(self.tmp.name) / "src" / "app.py"))
        self.assertEqual(code, 2)
        self.assertIn(str(self.state), err)

    def test_reviewer_edit_outside_state_is_blocked(self):
        self.assertEqual(run(self.m, self.write(Path(self.tmp.name) / "app.py", tool="Edit"))[0], 2)

    def test_reviewer_path_that_climbs_out_of_state_is_blocked(self):
        self.assertEqual(run(self.m, self.write(self.state / ".." / "app.py"))[0], 2)

    def test_other_agent_write_passes(self):
        self.assertEqual(run(self.m, self.write(Path(self.tmp.name) / "app.py", agent_type="general-purpose"))[0], 0)

    def test_main_session_write_passes(self):
        data = self.write(Path(self.tmp.name) / "app.py")
        del data["agent_type"]
        self.assertEqual(run(self.m, data)[0], 0)

    def test_reviewer_other_tool_passes(self):
        self.assertEqual(run(self.m, self.write(Path(self.tmp.name) / "app.py", tool="Read"))[0], 0)


if __name__ == "__main__":
    unittest.main()
