# The shared cases

Every compiler runs these cases, so they all have to write the same bytes and print the same errors. The programs are about a small restaurant that doesn't exist.

Each folder is one case:

- `source` is the folder we give to the command.
- `expected` is the folder it has to write. When it isn't there, the command has to fail and write nothing.
- `printed.txt` is what the command prints.
- `arguments.txt` holds the arguments, one in each line, when a case needs its own. `{output}` is the folder the test makes. Without this file the arguments are `source` and that folder.

Each test runs the command twice in the folder of the case, and the second run can't change anything.

Start with `kitchen`. It shows the whole language in one folder: names, conditions, statements, processes and rules. You can read each file of its `source` next to the file with the same name in `expected`.

In the cases with errors, each file of the source has one mistake and is named after it. You can read all the messages together in `printed.txt`.

When we change a rule, we change the expected files here first. Then the tests fail in every language until its compiler follows.
