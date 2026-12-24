"""Tests for run-program.py."""
import contextlib, importlib.util, io, os, tempfile, unittest
from pathlib import Path

HOOK = Path(__file__).resolve().parents[1] / "run-program.py"
SEND = dict(hook_event_name="PreToolUse", tool_name="SendMessage", session_id="s1", agent_id="a1",
            tool_input=dict(to="manager", message="Scene 1 is rendered."))


def load(state: Path):
    spec = importlib.util.spec_from_file_location("run_program", HOOK)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    m.STATE = state
    return m


def run(m, data):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = m.main(data)
    return code, err.getvalue()


class RunProgram(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.m = load(Path(self.tmp.name))
        os.environ.pop("REPORT_REVIEWER", None)

    def tearDown(self):
        self.tmp.cleanup()

    def test_non_send_tool_is_ignored(self):
        code, err = run(self.m, dict(SEND, tool_name="Bash"))
        self.assertEqual((code, err), (0, ""))

    def test_send_without_pass_is_blocked_with_the_program(self):
        code, err = run(self.m, SEND)
        self.assertEqual(code, 2)
        for name in self.m.FILES:
            self.assertIn((self.m.PROGRAM / name).read_text().strip(), err)
        self.assertIn(str(self.m.pass_file(SEND)), err)
        self.assertIn("a1", err)

    def test_send_with_pass_goes_through_once(self):
        self.m.STATE.mkdir(parents=True, exist_ok=True)
        self.m.pass_file(SEND).write_text("")
        self.assertEqual(run(self.m, SEND)[0], 0)
        self.assertFalse(self.m.pass_file(SEND).exists())
        self.assertEqual(run(self.m, SEND)[0], 2)

    def test_pass_of_another_agent_does_not_count(self):
        self.m.STATE.mkdir(parents=True, exist_ok=True)
        self.m.pass_file(dict(SEND, agent_id="a2")).write_text("")
        self.assertEqual(run(self.m, SEND)[0], 2)

    def test_reviewer_session_is_ignored(self):
        os.environ["REPORT_REVIEWER"] = "1"
        try:
            self.assertEqual(run(self.m, SEND)[0], 0)
        finally:
            os.environ.pop("REPORT_REVIEWER")


if __name__ == "__main__":
    unittest.main()
