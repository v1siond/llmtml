# Changelog

This page lists the changes of every version of the llmtml language and of this reference. The version of the reference is kept in the file `VERSION`.

The syntax highlight for VS Code in `vscode/` has a version of its own, which is kept in `vscode/package.json`.

## 0.5.0 (2026-12-25)

### Added

- [Reading a program](reading.md), the page that an agent receives before a program.
- The concept `strict_use`, which says what following instructions strictly means: every step is followed and executed, none is skipped, and the only exceptions are the ones the instructions define.

### Changed

- A named action or a process that the program loaded is executed by a tag that begins with its name: `<reject and finish_hook>`, `<check_stock>`. `run` is no longer written.
- An instruction written out as text is a line that begins with a dash: `- delete the attempts file`. A tag is only for a keyword or a loaded name.
- Every line of text begins with a dash: the name and the description of a program, the text of a definition, an item of a rule, and an instruction written out as text. Only a value, such as a path or a list, is written without one.
- In a process file, `<Process Rules>` is written above the load statements.
- A condition is read before anything else on its line: the agent answers everything from `if` to the end of the line first, and carries out the part before `if` only when the answer is true.
- A loaded name is replaced by what its file defines, wherever the name is written in the program.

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

- A load statement is written in one line, with its names before the file: `<load name, name as new_name from file>`.
- The name of a concept or of a named action is written with underscores.
- The file of definitions is split into a file of concepts and a file of named actions.

## 0.3.0 (2026-12-24)

### Added

- The language reference, one page for each construct.
- [Proposed constructs](language/proposed.md): map, `for each`, `repeat`, and the inputs and the result of a process.

### Changed

- This repository holds only the reference. Programs are kept in a repository of their own, which brings the reference in.

## 0.2.0 (2026-12-24)

### Added

- An action is written as a line that begins with a dash.
- An instruction and its condition are written in one tag: `<instruction if condition>`.
- A value is written in one line or as a named block.
- Syntax highlight for VS Code.
- The named actions `create_report_file`, `accept`, `reject` and `finish_hook`.

### Changed

- The agent that receives a program executes it. The trigger only hands over the text of the program.

## 0.1.0 (2026-12-23)

### Added

- The description of the approach.
- The first program written in llmtml, a hook that reviews the report of an agent.
