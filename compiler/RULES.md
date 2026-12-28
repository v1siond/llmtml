# The rules and their cases

This is every rule we found in the pages of the language, page by page, with the case that shows it. The path in the last column starts at `compiler/cases`, and we leave out the `source` or `expected` folder.

We wrote the expected files of the `page-` cases by hand, from the page. When a page changes, we change its rows here and its case first, and the compilers after that.

| Page | Rule | Case |
|---|---|---|
| `reading.md` | A line with `#` and a path names the file of the next lines | nothing to write, for us it is a comment |
| `reading.md` | The lines are carried out in order | `page-reading/hooks/order` |
| `reading.md` | A definition carries out nothing until a line uses it | `page-reading/hooks/only_where_used` |
| `reading.md` | A loaded name means its definition in a tag, a dash line and a condition | `page-reading/hooks/loaded_name` |
| `reading.md` | A name that was not loaded has no meaning | `page-errors/hooks/not_listed` |
| `reading.md` | A dash line under a content tag is content | `page-rules/rules/clean_hands` |
| `reading.md` | A tag that begins with an action carries it out | `page-actions/hooks/forms` |
| `reading.md` | A dash line anywhere else is an instruction | `page-actions/hooks/forms` |
| `reading.md` | The condition is read before the rest of its line | `page-reading/hooks/condition_first` |
| `reading.md` | `<name>` is replaced by its value | `page-reading/hooks/until_the_end` |
| `reading.md` | A value holds until the program ends | `page-reading/hooks/until_the_end` |
| `reading.md` | An agent that can't carry out a line stops and reports it | the opening text of every program |
| `basic_concepts.md` | A comment is never carried out | `page-basic-concepts/hooks/comments` |
| `basic_concepts.md` | A block ends at the first line that isn't deeper than its tag | `page-tags/hooks/blocks` |
| `tags.md` | A tag can hold content or a block | `page-tags/processes/check_stock` |
| `tags.md` | A tag has no closing tag | `errors-in-lines/closing` |
| `tags.md` | The lines of a tag that holds content begin with a dash | `errors-in-lines/no_dash` |
| `tags.md` | A name in brackets inside a tag is replaced | `page-tags/hooks/names_inside` |
| `tags.md` | An action and its condition fit in one tag | `page-actions/hooks/forms_with_condition` |
| `tags.md` | `<` and `>` with a space on both sides compare | `page-tags/hooks/comparisons` |
| `names.md` | A name has letters, digits, spaces, underscores and dashes | `page-names/hooks/spellings` |
| `names.md` | A name begins with a letter | `page-errors-in-names/hooks/letter_first` |
| `names.md` | Capitals make no difference, and a space is an underscore | `page-names/hooks/spellings` |
| `names.md` | A placeholder stays, because the trigger fills it in | `page-names/hooks/placeholders` |
| `names.md` | A name from outside the program stays as it is written | `page-names/hooks/names_from_outside` |
| `names.md` | A name is declared above the first line that uses it | `page-errors/hooks/above_first_use` |
| `keywords.md` | A name can't begin with a keyword | `page-errors-in-names/hooks/keyword_as_name` |
| `keywords.md` | A variable can't begin with a keyword either | `page-errors/hooks/keyword_as_value` |
| `keywords.md` | A loaded name can't get a new name that begins with a keyword | `errors-in-loads/as_keyword` |
| `keywords.md` | `as`, `from`, `rule` and `exception` are reserved only where they belong | `page-keywords/hooks/only_in_their_construct` |
| `declarations.md` | There are four kinds of declaration | `page-declarations/hooks/four_kinds` |
| `declarations.md` | A definition and a loaded name hold to the end of the file, also from inside a block | `page-declarations/hooks/to_the_end_of_the_file` |
| `declarations.md` | A value holds for as long as the agent uses the program | `values-that-last` |
| `declarations.md` | Another agent doesn't see the variables | nothing to write, `page-declarations/hooks/another_agent` keeps the line as it is |
| `concepts.md` | The text of a concept takes the place of its name | `page-concepts/hooks/in_place_of_the_name`, `page-concepts/hooks/long_meanings` |
| `concepts.md` | A concept executes nothing, also at the start of a tag | `page-concepts/hooks/at_the_start_of_a_tag`, `page-concepts/hooks/any_first_word` |
| `concepts.md` | A path or a command of one line without a dash is copied letter by letter, except in the two cases of number 8 in the README, and `../..` keeps its dots | `page-concepts/hooks/paths_and_commands`, `page-concepts/hooks/dots` |
| `concepts.md` | Every program can load the global concepts | `page-concepts/hooks/in_place_of_the_name` |
| `actions.md` | One tag can hold several actions | `page-actions/hooks/forms` |
| `actions.md` | A tag with the name of a process carries the process out | `page-actions/hooks/forms` |
| `actions.md` | `<start text>` starts another agent | `page-actions/hooks/forms` |
| `actions.md` | Every form can have a condition | `page-actions/hooks/forms_with_condition` |
| `actions.md` | A tag that begins with a name carries it out, also when more words follow | `page-actions/hooks/words_after_the_name` |
| `actions.md` | An action belongs to the tag above it | `page-actions/hooks/whose_block` |
| `actions.md` | A line can hold a few instructions with commas | `page-actions/hooks/forms` |
| `actions.md` | A named action can be a text or a sequence of actions | `page-actions/shared/actions` |
| `actions.md` | A named action can be used as a value | `page-actions/hooks/as_a_value` |
| `actions.md` | Every program can load the global actions | `page-actions/hooks/global_actions` |
| `load.md` | Only the names in the list are loaded | `page-errors/hooks/not_listed` |
| `load.md` | `as` gives a loaded name another name | `page-load/hooks/names` |
| `load.md` | A process is loaded from its folder | `page-load/hooks/a_process` |
| `load.md` | A kind says how each of its things is used | `page-load/hooks/a_kind` |
| `load.md` | A kind has to be loaded too | `errors-in-loads/kind` |
| `load.md` | A path begins at the programs folder, or at a folder that the trigger names | `page-load/hooks/paths` |
| `variables.md` | A variable holds a value | `page-variables/hooks/three_forms` |
| `variables.md` | A variable holds the result of an instruction | `page-variables/hooks/three_forms` |
| `variables.md` | A variable holds the result of a named action | `page-variables/hooks/three_forms` |
| `variables.md` | An instruction that begins with a name carries it out, with its other words and with more names | `page-variables/hooks/an_action_with_words` |
| `variables.md` | An `if` inside a value belongs to the instruction | `page-variables/hooks/attempts` |
| `variables.md` | A variable ends with the program | nothing to write |
| `variables.md` | A value that a later execution needs is kept in a file | nothing to write, the lines of the program name the file |
| `values.md` | A value is a text, a number, true or false, a list or an instruction | `page-values/hooks/five_kinds` |
| `values.md` | The meaning of a name that is true or false is a truth value | `page-values/hooks/meanings` |
| `values.md` | The operators stay as they are written | `page-values/hooks/operators` |
| `values.md` | The agent answers a question | `page-values/hooks/operators` |
| `lists.md` | A variable can hold a list | `page-lists/hooks/toppings` |
| `lists.md` | A definition can hold a list | `page-lists/hooks/toppings` |
| `lists.md` | `add to` puts an item at the end of a list, with or without a condition | `page-lists/hooks/toppings` |
| `lists.md` | The items keep their order | `page-lists/hooks/toppings` |
| `lists.md` | A line that names a list applies to every item | nothing to write, `page-lists/hooks/toppings` keeps the line |
| `if.md` | A block is carried out when its condition is true | `page-if/hooks/forms` |
| `if.md` | One condition can decide about several names | `page-if/hooks/forms` |
| `if.md` | A dash line can have a condition | `page-if/hooks/forms` |
| `if.md` | `else if` and `else` follow an `if` | `page-if/hooks/else` |
| `if.md` | A condition is a comparison, a question or a name that is true or false | `page-if/hooks/true_or_false`, `page-values/hooks/operators` |
| `if.md` | `not` belongs to its own part of the condition | `page-if/hooks/true_or_false` |
| `if.md` | A condition goes to the end of its line | `page-if/hooks/to_the_end_of_the_line` |
| `processes.md` | A process has a name, a description, rules, loads and statements | `page-processes/shared/processes/check_stock` |
| `processes.md` | `<Process Rules>` can be left out | `page-processes/shared/processes/b` |
| `processes.md` | A process is found by its Process Name | `page-processes/hooks/run` |
| `processes.md` | The program goes on after the tag of the process | `page-processes/hooks/run`, `page-processes/hooks/with_words` |
| `processes.md` | A statement of the process can end the program | nothing to write, the text of the statement says it |
| `programs.md` | A program has a name, a description, loads and statements | `page-programs/hooks/check_order` |
| `rules.md` | A rule has a name, a description and instructions | `page-rules/rules/clean_hands` |
| `rules.md` | The instructions of a rule hold at the same time, so they have no numbers | `page-rules/rules/clean_hands` |
| `rules.md` | A rule file loads the concept `rule` | `page-rules/rules/clean_hands` |
| `rules.md` | The only exceptions are the ones the rule lists | `page-rules/rules/clean_hands` |
| `rules.md` | A program, a process or another rule can't add an exception | `page-errors/hooks/exception`, `errors-in-use/processes/wrong_exception` |
| `rules.md` | The exceptions are optional | `page-rules/rules/quiet` |
| `statements.md` | A program can hold the five types of statements | `page-statements/hooks/five_types` |
| `proposed.md` | A map is only proposed | `page-errors/hooks/map` |
| `proposed.md` | `for each` is only proposed | `page-errors/hooks/for_each` |
| `proposed.md` | `repeat` is only proposed | `page-errors/hooks/repeat` |
| `proposed.md` | `takes` is only proposed | `page-errors/hooks/takes` |
| `proposed.md` | `return` is only proposed | `page-errors/hooks/return` |
