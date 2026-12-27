# The llmtml compiler

The compiler reads a folder of llmtml and writes a folder of ordinary instruction files. In the output every name is replaced by what it means, so an agent can follow a file without knowing llmtml. The same input always gives the same bytes.

## How to call it

```
python3 compiler/compile.py <source folder> <output folder>
```

It needs Python 3.8 or later and nothing else. The source folder is the one that holds the programs, because the paths in the load statements begin there.

- The output has the folders and the file names of the source, with the extension `.md`, which this repository already uses for its files of concepts and actions.
- Every `.llmtml` file gets a file, and so does every `.md` file whose first line, after any comment, is a definition or a load statement. Other `.md` files are documentation: they are left out and listed at the end of the run.
- When something is wrong, the command prints the file, the line and the reason, writes nothing and ends with exit code 1.
- It never deletes a file. After you remove or rename a program, start from an empty output folder.

A path may begin with a name that the trigger gives, such as `shared_folder_path`. The compiler reads `shared_folder_path` as the folder `shared`. Give any other name its folder like this:

```
python3 compiler/compile.py programs instructions --path common=shared
```

What isn't in that folder is looked up from the source folder, so `shared_folder_path/processes` finds `shared/processes` first and `processes` after it.

## An example

`shared/concepts.md` and `shared/actions.md`:

```
<define late_order>
  - an order that arrived after closing time
```

```
<define reject>
  - the order goes back to the waiter. Tell the waiter the reason.
```

`hooks/check_order.llmtml`:

```
<Hook Name>
  - Check Order
<hook description>
  - Runs before an order is sent to the kitchen
<load late_order from shared/concepts.md>
<load reject from shared/actions.md>
<reject if this is a late_order>
- send the order to the kitchen
```

`hooks/check_order.md`, after the sentence that opens every list of steps:

```
1. If this is an order that arrived after closing time: the order goes back to the waiter. Tell the waiter the reason.
2. Send the order to the kitchen.
```

## What each part becomes

| llmtml | instruction file |
|---|---|
| the name of a hook, a process or a rule | the title |
| its description | the opening text |
| `<Process Rules>`, `<rule>` | a list under Rules |
| `<exception>` | a list under Exceptions |
| statements | numbered steps, in their order |
| `if`, `else if`, `else` | `If ...:` and `Otherwise:` in front of what they decide |
| a named action | its text, as one or more steps |
| a loaded process | a step that holds the rules and the steps of the process |
| `<define name>` in a program | nothing of its own, its text stands where the name is used |
| a file of definitions | one section for each name |
| `name = value` | a step that sets the value, and the name stays in the text |
| `{name}` | the same text, because the trigger fills it in |
| a comment | nothing |

A meaning can be longer than fits in the middle of a sentence. Then its first sentence takes the place of the name, and the rest follows under the line as a note. Every line that uses the name carries its note again, because an earlier one may sit under a condition that was false.

## Notes: cases the language leaves open

The pages of the language don't settle these cases. This is how the compiler reads each one.

1. **A program and the processes it loads share their names.** A process is carried out inside the program, so it knows the names the program loaded, and the program knows the names the process loaded, from the load of the process on. The example in `framework.md` depends on both. When two programs give a shared process different meanings for one name, the use of that name is an error.
2. **A definition in a program holds in the whole file,** also above its line. `declarations.md` asks for it above the first use, while the example in `actions.md` writes it below. A loaded name holds only from its load statement on, as `reading.md` says.
3. **A definition may use names of its own file** that the program didn't load. Without this the program would hold a word that nothing explains.
4. **A definition may use its own name as an ordinary word,** and it stays that word. Definitions that need each other are an error.
5. **A placeholder counts as a name only in brackets or with an underscore in it.** With `path` defined as `{path}`, `<path>` is replaced and the word "path" is left alone. Any other meaning, a list or a number included, is replaced wherever its name is written.
6. **How an unknown name is recognized.** It is a word in brackets, a word with an underscore, a tag that holds only single words, such as `<reject and close_order>`, or a single word that is a whole condition, such as `if vegetarian`. The words `exist` and `exists` are the exception, because `names.md` writes `if exist`. A tag of several plain words, such as `<ask the guest: why?>`, is an instruction. A word in backticks or inside a path is never a name.
7. **`if` in a value stays where it is.** `tries = <load the file, create it with 0 if it doesn't exist>` always loads the file, as the example in `variables.md` means it. In a tag or a dash line the condition runs to the end of the line, and everything after `if` belongs to it.
8. **`if` inside quotes or backticks begins no condition,** and neither does `if` in a rule, a description or any other content, because content is never carried out.
9. **An action with a condition and a block** carries out the action and then the block when the condition is true, and neither when it is false.
10. **A name that is a whole condition** is read as a statement: `if late_order` becomes "If this is an order that arrived after closing time", and a meaning that begins with "true when" becomes what follows those words.
11. **`<load x from y>` where y is a name of the program** is an instruction for the agent, such as loading every skill of a list.
12. **A process is found by its file name,** and by its `<Process Name>` when no file has that name.
13. **A process named inside a sentence** is written with its title and its output file. Only a tag that begins with its name carries it out.
14. **One name has one meaning in a file.** Loading a second meaning for it is an error.
15. **In a file of definitions,** a name in brackets or with an underscore that the file lacks is looked up in the other files of definitions.
16. **The proposed constructs** (`for each`, `repeat`, `return`, `takes` and the map) are errors, because their syntax may still change.
17. **A list that comes from a definition can't grow,** because the definition is the same for every program. `mine = toppings` copies it into a list of the program, and `<add to mine: basil>` adds to that one.
18. **A definition with a condition or a block** is carried out by a tag that begins with its name. Inside a sentence it is an error, because its steps don't fit there.
19. **A load or a definition alone under an `if`** is an error, because the condition would decide nothing: a name keeps its meaning to the end of the file.

The articles are fitted to the sentence, so "every late_order" becomes "every order that ...". The rest of the grammar is left as the definition has it: a definition written as a noun reads well where the name is used as a noun.

## The code

- `reader.py` reads the lines, their blocks and the definitions.
- `scope.py` holds the names a line can use.
- `wording.py` puts a meaning in place of its name.
- `translator.py` turns a file into sections and steps.
- `compile.py` is the command. It finds the files and writes the output.

The syntax highlight in `vscode/` colours one line at a time and knows no blocks and no names, so the compiler has its own reader. Both follow the same rule for `<` and `>` as comparisons.

## Tests

```
python3 -B -m unittest discover -s compiler/tests
```
