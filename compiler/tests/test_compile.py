"""Runs the compiler on small invented programs and checks the files it writes.
Run: python3 -B -m unittest discover -s compiler/tests"""
from __future__ import annotations

import subprocess, sys, tempfile, unittest
from pathlib import Path

COMMAND = Path(__file__).resolve().parents[1] / "compile.py"

CONCEPTS = """<define rule>
  - An instruction that always holds. Only the rule says where it stops
<define late_order>
  - an order that arrived after closing time
<define cook>
  - a person who prepares orders
<define kitchen_report>
  - a message about a late_order. For example, the note a cook leaves at night.
<define vegetarian>
  - true when the order has no meat
<define table>
  {table}
"""
ACTIONS = """<define reject>
  - the order goes back to the waiter. Tell the waiter the reason.
<define close_order>
  - write the bill of <table> into the book
<define settle>
  - close_order and thank the guest
<define load_attempts>
  - load the attempts file if it exists
  - create the file with 0 if it doesn't exist
"""
HOOK = """<Hook Name>
  - check order
<hook description>
  - Runs before an order is sent to the kitchen
"""
STOCK = """<Process Name>
  - Check Stock
<Process description>
  - Counts what is left.
<Process Rules>
  - The cook executes every statement.
<load late_order from shared/concepts.md>
<process>
  - count the plates
  <if the order is a late_order>
    <reject>
"""


class Compile(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.source, self.out = Path(folder.name) / "source", Path(folder.name) / "out"
        self.write("shared/concepts.md", CONCEPTS)
        self.write("shared/actions.md", ACTIONS)

    def write(self, name: str, text: str) -> None:
        path = self.source / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def run_command(self, *options: str) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, "-B", str(COMMAND), str(self.source), str(self.out), *options],
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True)

    def compiled(self, name: str, *options: str) -> str:
        done = self.run_command(*options)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertTrue((self.out / name).is_file(), f"{name} was not written")
        return (self.out / name).read_text(encoding="utf-8")

    def hook(self, statements: str, *options: str) -> str:
        self.write("hooks/check_order.llmtml", HOOK + statements)
        return self.compiled("hooks/check_order.md", *options)

    def error(self, statements: str) -> str:
        self.write("hooks/check_order.llmtml", HOOK + statements)
        done = self.run_command()
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
        return done.stderr

    # names

    def test_a_name_loaded_from_a_path_is_replaced_by_its_definition(self):
        text = self.hook("<load late_order from shared/concepts.md>\n- set every late_order aside\n")
        self.assertIn("1. Set every order that arrived after closing time aside.", text)
        self.assertNotIn("late_order", text)

    def test_a_meaning_written_in_place_is_used_in_the_whole_file(self):
        text = self.hook("- greet the vip\n<define vip>\n  - a guest with a reservation\n")
        self.assertIn("1. Greet the guest with a reservation.", text)
        self.assertNotIn("vip", text)

    def test_a_name_loaded_with_as_goes_by_its_new_name(self):
        text = self.hook("<load late_order as overdue from shared/concepts.md>\n- drop the overdue\n")
        self.assertIn("1. Drop the order that arrived after closing time.", text)

    def test_a_definition_that_uses_another_name_is_resolved_too(self):
        text = self.hook("<load kitchen_report from shared/concepts.md>\n- send a kitchen_report to the owner\n")
        self.assertIn("1. Send a message about an order that arrived after closing time to the owner.\n"
                      "    - Note: For example, the note a person who prepares orders leaves at night.", text)

    def test_a_word_that_only_contains_a_name_is_left_alone(self):
        text = self.hook("<load cook from shared/concepts.md>\n- cooking starts when the cook-book is open\n")
        self.assertIn("1. Cooking starts when the cook-book is open.", text)

    def test_a_value_is_used_only_where_it_is_written_in_brackets(self):
        text = self.hook("<load table from shared/concepts.md>\n- write <table>-bill and clean the table\n")
        self.assertIn("1. Write {table}-bill and clean the table.", text)

    def test_a_definition_may_use_its_own_name_as_a_plain_word(self):
        text = self.hook("<load rule from shared/concepts.md>\n- follow the rule\n")
        self.assertIn("1. Follow the instruction that always holds. Only the rule says where it stops.", text)

    def test_a_thing_of_a_kind_brings_how_the_kind_is_used(self):
        self.write("shared/pens.md", "<define pen>\n  - a tool that writes. Hold it upright.\n<define red_pen>\n  `drawer 3`\n")
        text = self.hook("<load pen, pen red_pen from shared/pens.md>\n- sign with <red_pen> today\n")
        self.assertIn("1. Sign with `drawer 3` today.\n    - Note: `drawer 3` is a tool that writes. Hold it upright.", text)

    def test_an_unknown_name_is_an_error_with_its_file_and_line(self):
        for statement in ("<refuse>", "- send it to <nobody>", "- drop the lost_order", "<refuse_order if it is late>",
                          "<if the order is a lost_order>\n  - stop"):
            with self.subTest(statement):
                self.assertIn("hooks/check_order.llmtml:5: ", self.error(statement + "\n"))

    def test_a_name_used_above_its_load_is_an_error(self):
        message = self.error("- drop the late_order\n<load late_order from shared/concepts.md>\n")
        self.assertIn("hooks/check_order.llmtml:5: late_order", message)

    def test_a_load_of_a_missing_name_or_file_is_an_error(self):
        self.assertIn("hooks/check_order.llmtml:5: shared/actions.md does not define refuse",
                      self.error("<load refuse from shared/actions.md>\n"))
        self.assertIn("hooks/check_order.llmtml:5: shared/none.md", self.error("<load reject from shared/none.md>\n"))

    def test_definitions_that_use_each_other_are_an_error(self):
        message = self.error("<define day_one>\n  - before day_two\n<define day_two>\n  - after day_one\n- wait for day_one\n")
        self.assertIn("hooks/check_order.llmtml:", message)
        self.assertIn("day_one", message)
        self.assertFalse(self.out.exists(), "an error must leave no output behind")

    def test_every_use_of_a_long_meaning_carries_all_its_lines(self):
        text = self.hook("<define fill_book>\n  - write the bill\n  - close the book\n"
                         "<fill_book for the bar if it is monday>\n<fill_book for the kitchen if it is tuesday>\n")
        self.assertEqual(text.count("    - Note: close the book\n"), 2, text)

    def test_a_list_or_a_plain_value_is_used_wherever_its_name_is_written(self):
        text = self.hook("<define toppings>\n  cheese, tomato, basil\n<define spices>\n  [salt,pepper]\n<define limit>\n  3\n"
                         "- put the toppings on the pizza\n- add spices up to the limit\n")
        self.assertIn("1. Put the cheese, tomato, basil on the pizza.\n2. Add salt, pepper up to the 3.", text)

    def test_a_placeholder_with_an_underscore_is_used_without_brackets_too(self):
        text = self.hook("<define table_number>\n  {table_number}\n- clean table_number and leave the table number sign\n")
        self.assertIn("1. Clean {table_number} and leave the table number sign.", text)

    def test_a_variable_is_visible_only_in_its_block(self):
        self.assertIn(":7: n_tries", self.error("<if it is late>\n  n_tries = 0\n- raise n_tries\n"))
        self.assertIn("Raise n_tries", self.hook("<if it is late>\n  n_tries = 0\n  - raise n_tries\n"))

    def test_a_definition_keeps_the_block_under_its_condition(self):
        define = "<define decide>\n  <if the guest is angry>\n    - offer a coffee\n  - wave\n"
        self.write("shared/moods.md", define)
        steps = "1. If the guest is angry: offer a coffee.\n2. Wave.\n"
        self.assertIn(steps, self.hook("<load decide from shared/moods.md>\n<decide>\n"))
        self.assertIn("## decide\n\n" + steps, (self.out / "shared/moods.md").read_text())
        self.assertIn(":6: decide", self.error("<load decide from shared/moods.md>\n- smile and decide on a table\n"))

    def test_a_keyword_can_not_be_a_name(self):
        self.assertIn(":5: ", self.error("<define start>\n  - open the door\n"))

    def test_a_title_with_a_period_does_not_cut_a_meaning(self):
        text = self.hook("<define owner>\n  - the brother of Mr. Smith. He pays.\n- call the owner today\n")
        self.assertIn("1. Call the brother of Mr. Smith today.\n    - Note: He pays.", text)

    def test_a_list_from_a_definition_is_copied_before_it_grows(self):
        define = "<define toppings>\n  cheese, tomato\n"
        self.assertIn(":7: toppings", self.error(define + "<add to toppings: basil>\n"))
        self.assertIn("1. Make a list named mine with: cheese, tomato.\n2. Add basil to mine.",
                      self.hook(define + "mine = toppings\n<add to mine: basil>\n"))

    # statements

    def test_a_condition_comes_first_and_holds_the_whole_line(self):
        text = self.hook("<load reject, close_order from shared/actions.md>\n"
                         "<load table, late_order from shared/concepts.md>\n"
                         "<reject and close_order if this is a late_order and it is unpaid>\n"
                         "- call the waiter if the table is waiting\n")
        self.assertIn("1. If this is an order that arrived after closing time and it is unpaid:\n"
                      "    1. The order goes back to the waiter. Tell the waiter the reason.\n"
                      "    2. Write the bill of {table} into the book.\n"
                      "2. If the table is waiting: call the waiter.\n", text)

    def test_a_block_with_else_keeps_its_order_and_its_comparison(self):
        text = self.hook("attempts = 0\n<if attempts > 3>\n  - stop\n<else if attempts == 3>\n  - warn the cook\n"
                         "<else>\n  - go on\n- finish\n")
        self.assertIn("1. Set attempts to 0.\n2. If attempts > 3: stop.\n3. Otherwise, if attempts == 3: warn the cook.\n"
                      "4. Otherwise: go on.\n5. Finish.\n", text)

    def test_a_name_that_is_a_whole_condition_is_put_in_words(self):
        text = self.hook("<load vegetarian, late_order, cook from shared/concepts.md>\n"
                         "- add basil if vegetarian\n- stop if not late_order or cook\n")
        self.assertIn("1. If the order has no meat: add basil.", text)
        self.assertIn("2. If this is not an order that arrived after closing time or this is a person who prepares orders: stop.", text)

    def test_one_unknown_word_as_a_condition_is_an_error(self):
        self.assertIn(":5: vegetarian", self.error("- add basil if vegetarian\n"))
        self.assertIn("1. If exist: delete the file.", self.hook("- delete the file if exist\n"))

    def test_a_truth_named_with_an_article_reads_as_a_condition(self):
        text = self.hook("<load vegetarian from shared/concepts.md>\n- add basil if this is a vegetarian\n")
        self.assertIn("1. If the order has no meat: add basil.", text)

    def test_a_named_action_with_several_lines_becomes_several_steps(self):
        text = self.hook("<load load_attempts from shared/actions.md>\nattempts = load_attempts\n")
        self.assertIn("1. Do this and keep the result as attempts:\n"
                      "    1. If it exists: load the attempts file.\n"
                      "    2. If it doesn't exist: create the file with 0.\n", text)

    def test_a_value_that_comes_from_an_instruction_keeps_its_if_in_place(self):
        text = self.hook("tries = <load the file, create it with 0 if it doesn't exist>\n")
        self.assertIn("1. Set tries to the result of this: load the file, create it with 0 if it doesn't exist.", text)

    def test_a_list_is_made_and_added_to(self):
        text = self.hook("toppings = [cheese,tomato]\n<add to toppings: basil if it is summer>\n<load spices from toppings>\n")
        self.assertIn("1. Make a list named toppings with: cheese, tomato.\n2. If it is summer: add basil to toppings.\n"
                      "3. Load spices from toppings.\n", text)

    def test_an_action_with_a_condition_and_a_block_carries_out_both_or_none(self):
        text = self.hook("<ask the guest: why? if the plate is full>\n  - take the plate\n")
        self.assertIn("1. If the plate is full:\n    1. Ask the guest: why?\n    2. Take the plate.\n", text)

    def test_a_replaced_name_that_opens_a_sentence_gets_a_capital(self):
        text = self.hook("<load close_order from shared/actions.md>\n<load table from shared/concepts.md>\n- wave goodbye. close_order\n")
        self.assertIn("1. Wave goodbye. Write the bill of {table} into the book.", text)

    def test_a_condition_with_nothing_to_carry_out_is_an_error(self):
        for statement in ("<if it is late>", "- if it is late, stop", "<>\n  - stop", "<else>\n  - stop"):
            with self.subTest(statement):
                self.assertIn("check_order.llmtml:5: ", self.error(statement + "\n"))

    def test_a_proposed_construct_and_a_line_without_a_dash_are_errors(self):
        self.assertIn("check_order.llmtml:5: ", self.error("<for each plate in plates>\n  - wash it\n"))
        self.assertIn("check_order.llmtml:5: ", self.error("wash the plates\n"))
        self.assertIn("check_order.llmtml:5: ", self.error("<if the plate is dirty\n  - wash it\n"))

    def test_a_loaded_process_is_carried_out_where_it_is_named(self):
        self.write("processes/check_stock.llmtml", STOCK)
        text = self.hook("<load reject from shared/actions.md>\n<load check_stock from processes>\n<check_stock if it is monday>\n- go home\n")
        self.assertIn("1. If it is monday: carry out Check Stock. Counts what is left.\n"
                      "    - Rule: The cook executes every statement.\n"
                      "    1. Count the plates.\n"
                      "    2. If the order is an order that arrived after closing time: "
                      "the order goes back to the waiter. Tell the waiter the reason.\n"
                      "2. Go home.\n", text)

    def test_a_process_knows_the_names_of_the_program_that_loads_it(self):
        self.write("processes/check_stock.llmtml", STOCK)
        self.assertIn("processes/check_stock.llmtml:11: reject", self.error("- go home\n"))
        self.hook("<load reject from shared/actions.md>\n<load check_stock from processes>\n<check_stock>\n")
        self.assertIn("the order goes back to the waiter", (self.out / "processes/check_stock.md").read_text())

    def test_a_program_knows_the_names_its_process_loads_from_the_load_on(self):
        self.write("processes/check_stock.llmtml", STOCK)
        text = self.hook("<load reject from shared/actions.md>\n<load check_stock from processes>\n<check_stock if this is a late_order>\n")
        self.assertIn("1. If this is an order that arrived after closing time: carry out Check Stock.", text)
        self.assertIn(":6: late_order", self.error("<load reject from shared/actions.md>\n- drop the late_order\n<load check_stock from processes>\n"))

    def test_a_shared_process_can_not_use_a_name_its_programs_give_two_meanings(self):
        self.write("processes/check_stock.llmtml", STOCK)
        self.write("shared/other.md", "<define reject>\n  - throw it away\n")
        load = "<load reject from {}>\n<load check_stock from processes>\n<check_stock>\n"
        self.write("hooks/close_day.llmtml", HOOK + load.format("shared/other.md"))
        message = self.error(load.format("shared/actions.md"))
        self.assertIn("processes/check_stock.llmtml:11: reject has more than one meaning", message)

    def test_a_process_is_found_by_its_process_name_and_mentioned_by_its_title(self):
        self.write("processes/stock_v2.llmtml", STOCK)
        text = self.hook("<load reject from shared/actions.md>\n<load check_stock from processes>\n- never repeat check_stock today\n")
        self.assertIn("1. Never repeat the process Check Stock (processes/stock_v2.md) today.", text)

    def test_a_second_meaning_for_a_loaded_name_is_an_error(self):
        self.write("shared/other.md", "<define reject>\n  - throw it away\n")
        self.assertIn(":6: reject already has a meaning in this file, from shared/actions.md:1",
                      self.error("<load reject from shared/actions.md>\n<load reject from shared/other.md>\n"))

    def test_quotes_backticks_and_paths_keep_their_text(self):
        text = self.hook("<load cook from shared/concepts.md>\n- ask \"tell me if it is hot\" and run `cook my_file` on food/cook/list.txt\n")
        self.assertIn('1. Ask "tell me if it is hot" and run `cook my_file` on food/cook/list.txt.', text)

    # files

    def test_names_and_descriptions_open_the_file(self):
        text = self.hook("- go home\n")
        self.assertTrue(text.startswith("# check order\n\nRuns before an order is sent to the kitchen\n\n## Steps\n"), text)

    def test_a_rule_file_becomes_plain_rules_with_its_exceptions(self):
        self.write("rules/clean_hands.llmtml", "<load rule from shared/concepts.md>\n<Rule Name>\n  - Clean Hands\n"
                   "<Rule Description>\n  - Keeps dishes clean\n<rule>\n  - Wash your hands if you touch food.\n"
                   "<exception>\n  - Not between two dishes.\n")
        text = self.compiled("rules/clean_hands.md")
        self.assertEqual(text, "# Clean Hands\n\nKeeps dishes clean\n\n## Rules\n\n"
                         "Each of these is an instruction that always holds. Only the rule says where it stops\n\n"
                         "- Wash your hands if you touch food.\n\n## Exceptions\n\n"
                         "These are the only cases in which a rule above is not mandatory.\n\n- Not between two dishes.\n")

    def test_a_file_of_definitions_gets_a_file_too(self):
        text = self.compiled("shared/actions.md")
        self.assertTrue(text.startswith("# actions\n\n## reject\n\nthe order goes back to the waiter."), text)
        self.assertIn("## settle\n\nwrite the bill of", text)
        self.assertNotIn("<", text)

    def test_the_output_has_the_folders_and_file_names_of_the_source(self):
        self.write("a/b/deep.llmtml", HOOK + "- go home\n")
        self.write("README.md", "# About\n\nText with an example:\n\n```\n<define x>\n  - y\n```\n")
        self.hook("- go home\n")
        self.assertEqual(sorted(str(p.relative_to(self.out)) for p in self.out.rglob("*") if p.is_file()),
                         ["a/b/deep.md", "hooks/check_order.md", "shared/actions.md", "shared/concepts.md"])
        self.assertIn("README.md", self.run_command().stdout)

    def test_a_folder_named_by_the_trigger_is_found_by_its_name_or_by_the_option(self):
        load = "<load late_order from {}/concepts.md>\n- drop the late_order\n"
        self.assertIn("after closing time", self.hook(load.format("shared_folder_path")))
        self.assertIn("after closing time", self.hook(load.format("common"), "--path", "common=shared"))

    def test_a_second_run_writes_the_same_bytes(self):
        self.hook("<load reject, close_order from shared/actions.md>\n<load table from shared/concepts.md>\n<reject and close_order>\n")
        first = {p: p.read_bytes() for p in self.out.rglob("*.md")}
        self.assertEqual(self.run_command().returncode, 0)
        self.assertEqual(first, {p: p.read_bytes() for p in self.out.rglob("*.md")})
        self.assertEqual(len(first), 3)

    def test_a_file_with_a_byte_order_mark_is_read(self):
        self.write("shared/marked.md", "\ufeff<define dish>\n  - a plate of food\n")
        self.assertIn("a plate of food", self.compiled("shared/marked.md"))

    def test_two_sources_with_one_output_or_an_output_inside_the_source_are_refused(self):
        self.write("shared/actions.llmtml", HOOK + "- go home\n")
        self.assertIn("shared/actions.md", self.run_command().stderr)
        (self.source / "shared/actions.llmtml").unlink()
        self.out = self.source / "out"
        self.assertEqual(self.run_command().returncode, 1)
        self.assertFalse(self.out.exists())


if __name__ == "__main__":
    unittest.main()
