"""Tests of the report review hook. The reviewer is replaced by fixed answers, so nothing leaves this machine."""
import contextlib, importlib.util, io, json, os, stat, sys, tempfile, unittest
from pathlib import Path

HOOK = Path(__file__).resolve().parents[1] / "report-review.py"


def load(state: Path):
    spec = importlib.util.spec_from_file_location("report_review", HOOK)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    m.STATE = state
    return m


def run(m, data):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = m.main(data)
    return code, out.getvalue(), err.getvalue()


SEND = dict(hook_event_name="PreToolUse", tool_name="SendMessage", session_id="s1", agent_id="a1",
            tool_input=dict(to="manager", message="The render of the first scene is done and its check passed."))
FINAL = dict(hook_event_name="SubagentStop", session_id="s1", agent_id="a1",
             last_assistant_message="The render of the first scene is done and its check passed.")


class ReportReview(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.m = load(Path(self.tmp.name))
        os.environ.pop("REPORT_REVIEWER", None)

    def tearDown(self):
        self.tmp.cleanup()

    def answers(self, report=True, **verdict):
        self.m.is_report = lambda text: report
        self.m.review = lambda data, text, sent=False: dict(verdict)

    def test_a_message_that_is_no_report_goes_out(self):
        self.answers(report=False)
        self.assertEqual(run(self.m, SEND)[0], 0)

    def test_a_call_that_sends_nothing_is_left_alone(self):
        self.m.is_report = lambda text: self.fail("the reviewer was started for a call that sends no message")
        self.assertEqual(run(self.m, dict(hook_event_name="PreToolUse", tool_name="Bash", tool_input=dict(command="ls")))[0], 0)

    def test_a_reviewer_is_never_reviewed(self):
        self.m.is_report = lambda text: self.fail("the reviewer was reviewed")
        os.environ["REPORT_REVIEWER"] = "1"
        try:
            self.assertEqual(run(self.m, SEND)[0], 0)
        finally:
            os.environ.pop("REPORT_REVIEWER")

    def test_a_report_whose_skills_were_followed_goes_out_and_clears_the_retries(self):
        self.m.STATE.mkdir(exist_ok=True)
        self.m.retry_file(SEND).write_text("2")
        self.answers(followed=True)
        self.assertEqual(run(self.m, SEND)[0], 0)
        self.assertFalse(self.m.retry_file(SEND).is_file())

    def test_a_rejected_report_is_refused_and_counted(self):
        self.answers(followed=False, only_language=False, good_reason=False, why="No board was read.", instruction="Read the board.")
        code, _, err = run(self.m, SEND)
        self.assertEqual(code, 2)
        self.assertIn("No board was read.", err)
        self.assertEqual(self.m.retry_file(SEND).read_text(), "1")
        run(self.m, SEND)
        self.assertEqual(self.m.retry_file(SEND).read_text(), "2")

    def test_past_three_retries_the_manager_is_told_and_the_note_passes(self):
        self.m.STATE.mkdir(exist_ok=True)
        self.m.retry_file(SEND).write_text("4")
        self.m.review = lambda data, text, sent=False: self.fail("the reviewer ran past the limit")
        self.m.is_report = lambda text: True
        code, _, err = run(self.m, SEND)
        self.assertEqual(code, 2)
        self.assertFalse(self.m.retry_file(SEND).is_file())
        self.assertTrue((self.m.STATE / "issues.md").is_file())
        note = err.split("nothing else:\n\n")[1].strip()
        again = dict(SEND, tool_input=dict(to="manager", message=note))
        self.assertEqual(run(self.m, again)[0], 0)

    def test_before_a_send_the_fixed_text_takes_the_place_of_the_waiting_one(self):
        self.answers(followed=False, only_language=True, fixed=True, fixed_text="The first scene is rendered and its check passed.")
        code, out, _ = run(self.m, SEND)
        self.assertEqual(code, 0)
        got = json.loads(out)["hookSpecificOutput"]
        self.assertEqual(got["updatedInput"], dict(to="manager", message="The first scene is rendered and its check passed."))
        self.assertEqual(got["permissionDecision"], "allow")
        self.assertIn("communication", got["additionalContext"])

    def test_at_a_final_message_the_fixed_text_is_handed_back_and_passes_once(self):
        fixed = "The first scene is rendered and its check passed."
        self.answers(followed=False, only_language=True, fixed=True, fixed_text=fixed)
        code, _, err = run(self.m, FINAL)
        self.assertEqual(code, 2)
        self.assertIn(fixed, err)
        self.m.is_report = lambda text: self.fail("the fixed text was reviewed again")
        self.assertEqual(run(self.m, dict(FINAL, last_assistant_message=fixed))[0], 0)

    def test_a_reply_already_on_the_screen_is_never_sent_a_second_time(self):
        self.m.GATE = Path(self.tmp.name) / "gate"
        self.m.GATE.mkdir()
        shown = dict(hook_event_name="Stop", session_id="s1", last_assistant_message="The first scene is done.")
        self.m.gate_record(shown).write_text(json.dumps(dict(need=["communication"], loaded=["communication"], done=True)))
        self.m.is_report = lambda text: True
        self.m.review = lambda data, text, sent=False: dict(followed=False, only_language=True, fixed=True, fixed_text="Fixed.", sent=sent)
        code, out, err = run(self.m, shown)
        self.assertEqual((code, out, err), (0, "", ""))
        rec = json.loads(self.m.gate_record(shown).read_text())
        self.assertEqual((rec["done"], rec["loaded"], rec["why"]), (False, [], "language"))

    def test_a_good_reason_sends_the_fixed_report(self):
        self.answers(followed=False, only_language=False, good_reason=True, fixed=True, fixed_text="Fixed.")
        code, out, _ = run(self.m, SEND)
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["hookSpecificOutput"]["updatedInput"]["message"], "Fixed.")

    def test_a_reviewer_with_no_answer_lets_the_message_through(self):
        self.m.is_report = lambda text: True
        self.m.review = lambda data, text, sent=False: {}
        self.assertEqual(run(self.m, SEND)[0], 0)

    def test_an_idle_reviewer_is_stopped_and_gives_no_answer(self):
        fake = Path(self.tmp.name) / "bin"
        fake.mkdir()
        (fake / "claude").write_text("#!/bin/sh\nsleep 30\n")
        (fake / "claude").chmod(stat.S_IRWXU)
        self.m.PROGRAM, self.m.IDLE = Path(self.tmp.name) / "program", 1
        old = os.environ["PATH"]
        os.environ["PATH"] = f"{fake}:{old}"
        try:
            self.assertEqual(self.m.ask("anything", ""), "")
        finally:
            os.environ["PATH"] = old


if __name__ == "__main__":
    unittest.main()
