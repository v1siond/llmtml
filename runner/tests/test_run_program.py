"""Tests for run-program.py."""
import contextlib, importlib.util, io, json, os, tempfile, unittest
from pathlib import Path

HOOK = Path(__file__).resolve().parents[1] / "run-program.py"
SEND = dict(hook_event_name="PreToolUse", tool_name="SendMessage", session_id="s1", agent_id="a1",
            tool_input=dict(to="manager", message="Scene 1 is rendered."))
END = dict(hook_event_name="SubagentStop", session_id="s1", agent_id="a1", last_assistant_message="Scene 1 is rendered.")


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

    def tearDown(self):
        self.tmp.cleanup()

    def test_non_send_tool_is_ignored(self):
        code, err = run(self.m, dict(SEND, tool_name="Bash"))
        self.assertEqual((code, err), (0, ""))

    def test_send_without_pass_is_blocked_with_the_program(self):
        code, err = run(self.m, SEND)
        self.assertEqual(code, 2)
        self.assertTrue(err.startswith(self.m.ORDER + "\n_\n"))
        for name in self.m.FILES[1:]:
            self.assertIn((self.m.PROGRAM / name).read_text().strip(), err)
        self.assertIn(f"<define path>\n  {self.m.STATE}\n", err)
        self.assertIn("<define task>\n  a1\n", err)
        self.assertNotIn("{path}", err)
        self.assertNotIn("{task}", err)
        self.assertNotIn("{date}", err)

    def test_block_prints_nothing_after_the_program(self):
        code, err = run(self.m, SEND)
        self.assertEqual(err.rstrip(), err.rstrip()[: err.rstrip().rfind("<")] + (self.m.PROGRAM / self.m.FILES[-1]).read_text().rstrip().splitlines()[-1].strip())

    def test_block_prints_accept_reject_and_finish_hook(self):
        code, err = run(self.m, SEND)
        self.assertIn("<define create report file>\n  write the report into the file pass-<task> inside <path>. The next time the agent sends, the hook sends the report from that file.\n<define accept>\n  all validations pass, message is sent. Create report file with the message and send it.\n", err)
        self.assertIn("<define reject>\n  the message is not sent. Go back to work on the findings.\n", err)
        self.assertIn("<define finish hook>\n  the reviewer sends its answer and findings to the agent that started it", err)

    def test_block_defines_reviewer_manager_and_director(self):
        code, err = run(self.m, SEND)
        for name in ("reviewer", "manager", "director"):
            self.assertIn(f"<define {name}>\n", err)
        self.assertIn("<define manager>\n  the top and main agent that manages multilayer harness", err)
        self.assertIn("<define director>\n  a manager like agent that is specifically focused in art related tasks", err)

    def test_hook_program_loads_accept_reject_and_finish_hook(self):
        text = (self.m.PROGRAM / "hooks/evaluate_agent_report.llmtml").read_text()
        self.assertIn("<load definitions from shared_folder_path/definitions.md>\n  create report file, accept, reject, finish hook, path, task, date, reviewer_types, reviewer, manager, director\n", text)

    def test_process_ends_the_reviewer_block_with_the_answer_line(self):
        lines = (self.m.PROGRAM / "processes/validate_skills_process.llmtml").read_text().rstrip().splitlines()
        self.assertEqual(lines[-1], "    <send your answer and findings to the agent that started you and finish hook>")

    def test_send_with_pass_goes_through_once(self):
        self.m.STATE.mkdir(parents=True, exist_ok=True)
        self.m.pass_file(SEND).write_text("")
        self.assertEqual(run(self.m, SEND)[0], 0)
        self.assertFalse(self.m.pass_file(SEND).exists())
        self.assertEqual(run(self.m, SEND)[0], 2)

    def test_send_with_pass_sends_the_message_from_the_file(self):
        self.m.STATE.mkdir(parents=True, exist_ok=True)
        self.m.pass_file(SEND).write_text("Scene 1 is rendered and checked.\n")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = self.m.main(SEND)
        answer = json.loads(out.getvalue())["hookSpecificOutput"]
        self.assertEqual(code, 0)
        self.assertEqual(answer["updatedInput"], dict(to="manager", message="Scene 1 is rendered and checked."))
        self.assertEqual(answer["permissionDecision"], "allow")
        self.assertFalse(self.m.pass_file(SEND).exists())

    def test_send_with_empty_pass_keeps_the_message_of_the_call(self):
        self.m.STATE.mkdir(parents=True, exist_ok=True)
        self.m.pass_file(SEND).write_text("")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = self.m.main(SEND)
        self.assertEqual((code, out.getvalue()), (0, ""))

    def test_pass_of_another_agent_does_not_count(self):
        self.m.STATE.mkdir(parents=True, exist_ok=True)
        self.m.pass_file(dict(SEND, agent_id="a2")).write_text("")
        self.assertEqual(run(self.m, SEND)[0], 2)

    def test_subagent_stop_without_pass_is_blocked_with_the_program(self):
        code, err = run(self.m, END)
        self.assertEqual(code, 2)
        self.assertIn((self.m.PROGRAM / self.m.FILES[-1]).read_text().strip(), err)

    def test_subagent_stop_with_pass_goes_through(self):
        self.m.STATE.mkdir(parents=True, exist_ok=True)
        self.m.pass_file(END).write_text("")
        self.assertEqual(run(self.m, END)[0], 0)
        self.assertFalse(self.m.pass_file(END).exists())

    def test_other_events_are_ignored(self):
        self.assertEqual(run(self.m, dict(END, hook_event_name="Stop"))[0], 0)

    def test_empty_entry_in_sends_matches_no_tool(self):
        os.environ["REPORT_REVIEW_SENDS"] = "SendMessage,"
        try:
            m = load(Path(self.tmp.name))
        finally:
            os.environ.pop("REPORT_REVIEW_SENDS")
        self.assertEqual(run(m, dict(SEND, tool_name="Bash"))[0], 0)
        self.assertEqual(run(m, SEND)[0], 2)

    def test_missing_program_file_blocks_and_names_it(self):
        self.m.PROGRAM = Path(self.tmp.name) / "gone"
        code, err = run(self.m, SEND)
        self.assertEqual(code, 2)
        self.assertIn(str(self.m.PROGRAM / self.m.FILES[0]), err)

    def test_block_creates_the_state_folder(self):
        self.m.STATE = self.m.STATE / "new"
        run(self.m, SEND)
        self.assertTrue(self.m.STATE.is_dir())


if __name__ == "__main__":
    unittest.main()
