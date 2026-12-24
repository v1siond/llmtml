"""Tests for run-program.py."""
import contextlib, importlib.util, io, os, unittest
from pathlib import Path

HOOK = Path(__file__).resolve().parents[1] / "run-program.py"
SEND = dict(hook_event_name="PostToolUse", tool_name="SendMessage", session_id="s1", agent_id="a1",
            tool_input=dict(to="manager", message="Scene 1 is rendered."))
END = dict(hook_event_name="SubagentStop", session_id="s1", agent_id="a1", last_assistant_message="Scene 1 is rendered.")


def load():
    spec = importlib.util.spec_from_file_location("run_program", HOOK)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def run(m, data):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = m.main(data)
    return code, err.getvalue()


class RunProgram(unittest.TestCase):
    def setUp(self):
        self.m = load()

    def expected(self):
        files = "\n\n".join(f"# {self.m.PROGRAM / n}\n{(self.m.PROGRAM / n).read_text().rstrip()}" for n in self.m.FILES)
        return f"{self.m.ORDER}\n_\n{files}\n"

    def test_send_prints_the_order_and_the_files_unchanged(self):
        self.assertEqual(run(self.m, SEND), (2, self.expected()))

    def test_send_prints_the_same_every_time(self):
        self.assertEqual(run(self.m, SEND), run(self.m, SEND))

    def test_subagent_stop_prints_the_order_and_the_files_unchanged(self):
        self.assertEqual(run(self.m, END), (2, self.expected()))

    def test_non_send_tool_is_ignored(self):
        self.assertEqual(run(self.m, dict(SEND, tool_name="Bash")), (0, ""))

    def test_other_events_are_ignored(self):
        self.assertEqual(run(self.m, dict(END, hook_event_name="Stop")), (0, ""))
        self.assertEqual(run(self.m, dict(SEND, hook_event_name="PreToolUse")), (0, ""))

    def test_empty_entry_in_sends_matches_no_tool(self):
        os.environ["REPORT_REVIEW_SENDS"] = "SendMessage,"
        try:
            m = load()
        finally:
            os.environ.pop("REPORT_REVIEW_SENDS")
        self.assertEqual(run(m, dict(SEND, tool_name="Bash"))[0], 0)
        self.assertEqual(run(m, SEND)[0], 2)

    def test_script_writes_no_file(self):
        text = HOOK.read_text()
        for word in ("mkdir", "unlink", "write_text", "replace(", "pass-"):
            self.assertNotIn(word, text)


if __name__ == "__main__":
    unittest.main()
