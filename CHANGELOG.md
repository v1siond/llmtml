# Changelog

On this page we list the changes of every version of the llmtml language and of this reference. We keep the version of the reference in the file `VERSION`.

The syntax highlight for VS Code in `vscode/` has its own version. We keep it in `vscode/package.json`.

## 0.5.0 (2026-12-25)

### Added

- [Reading a program](reading.md), the page that an agent receives before a program.
- The concept `strict_use`, which says what following instructions strictly means: every step is followed and executed, none is skipped, and the only exceptions are the ones the instructions define.

### Changed

- To execute a named action or a process that the program loaded, we write a tag that begins with its name: `<reject and finish_hook>`, `<check_stock>`. We don't write `run` anymore.
- We write an instruction as text on a line that begins with a dash: `- delete the attempts file`. We use a tag only for a keyword or a loaded name.
- We begin every line of text with a dash: the name and the description of a program, the text of a definition, an item of a rule, and an instruction written out as text. Only a value, such as a path or a list, goes without one.
- In a process file, we write `<Process Rules>` above the load statements.
- The agent reads the condition before anything else on its line: it answers everything from `if` to the end of the line first, and carries out the part before `if` only when the answer is true.
- The agent replaces a loaded name with what its file defines, wherever we write the name in the program.

## 0.4.1 (2026-12-25)

### Added

- The version of the language, in `VERSION` and on the first page of the reference.
- This changelog.
- [load](language/load.md) describes where a path begins, and a path whose first part is named by the trigger.

### Changed

- The first page lists the global concepts and the global actions under a heading of their own.
- The example of shared files in the [description of the approach](framework.md) shows the programs as they are written today.

## 0.4.0 (2026-12-25)

### Added

- [Rules](language/rules.md): a rule file, with `<rule>` and `<exception>`.
- [Global concepts](concepts.md) and [global actions](actions.md), which every program can load.
- The global concept `text_model`.
- [load](language/load.md) of one name as a thing of a kind: `<load kind name from file>`.

### Changed

- We write a load statement in one line, with its names before the file: `<load name, name as new_name from file>`.
- We write the name of a concept or of a named action with underscores.
- We split the file of definitions into a file of concepts and a file of named actions.

## 0.3.0 (2026-12-24)

### Added

- The language reference, one page for each construct.
- [Proposed constructs](language/proposed.md): map, `for each`, `repeat`, and the inputs and the result of a process.

### Changed

- This repository holds only the reference. We keep the programs in their own repository, which brings the reference in.

## 0.2.0 (2026-12-24)

### Added

- We write an action as a line that begins with a dash.
- We write an instruction and its condition in one tag: `<instruction if condition>`.
- We write a value in one line or as a named block.
- Syntax highlight for VS Code.
- The named actions `create_report_file`, `accept`, `reject` and `finish_hook`.

### Changed

- The agent that receives a program executes it. The trigger only hands over the text of the program.

## 0.1.0 (2026-12-23)

### Added

- The description of the approach.
- The first program written in llmtml, a hook that reviews the report of an agent.
