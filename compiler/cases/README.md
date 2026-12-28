# The shared cases

Every compiler runs these cases, so they all have to write the same bytes and print the same errors. The programs are about a bookshop and a small restaurant that don't exist.

Each folder is one case:

- `source` is the folder we give to the command.
- `expected` is the folder it has to write. When it isn't there, the command has to fail and write nothing.
- `printed.txt` is what the command prints.
- `arguments.txt` holds the arguments, one in each line, when a case needs its own. `{output}` is the folder the test makes. Without this file the arguments are `source` and that folder.

Each test runs the command twice in the folder of the case. The second run can't change anything.

Start with `example`. It has three files about a bookshop that checks an order. You can read each file of its `source` next to the file with the same name in `expected`. Then `kitchen` shows the whole language in one folder: names, conditions, statements, processes and rules.

`values-that-last` shows that a value set inside a block is still read after it.

The cases that begin with `page-` follow the pages of the language, one folder for each page. We wrote their expected files by hand, and `RULES.md` says which rule each one shows. `rules-together` shows what happens when some of those rules meet in one line.

In the cases with errors, each file of the source has one mistake and is named after it. You can read all the messages together in `printed.txt`.

When we change a rule, we change the expected files here first. Then the tests fail in every language until its compiler follows.
