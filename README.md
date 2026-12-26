# llmtml reference

llmtml is a language for writing the instructions of an LLM as a program.

This reference describes version 0.5.0 of the language. The [changelog](CHANGELOG.md) lists the changes of every version.

## Language

- [Language](language.md)
- [Basic concepts](language/basic_concepts.md)
  - [Keywords](language/keywords.md)
  - [Names](language/names.md)
  - [Programs](language/programs.md)
- [Values](language/values.md)
  - [Lists](language/lists.md)
- [Declarations](language/declarations.md)
  - [Concepts](language/concepts.md)
  - [Variables](language/variables.md)
  - [load](language/load.md)
- [Statements](language/statements.md)
  - [Tags](language/tags.md)
  - [Actions](language/actions.md)
  - [if](language/if.md)
- [Processes](language/processes.md)
- [Rules](language/rules.md)
- [Proposed constructs](language/proposed.md)
- [Reading a program](reading.md), the page that an agent receives before a program

## Global names

- [Global concepts](concepts.md)
- [Global actions](actions.md)

`concepts.md` declares the concepts that every program can load, such as `rule` and `report_message`. `actions.md` declares the named actions that every program can load, such as `accept` and `reject`.

A concept or a named action that only one system uses is declared in a file of that system.

## Using the reference with your programs

Programs live in their own repository, and that repository brings this reference in any way that suits it. Copying the files works, and so does a git submodule or a plain clone next to the programs. The language asks for nothing more than that the agent can read these pages.

## Other

- [Changelog](CHANGELOG.md)
- [Description of the approach](framework.md)
- Syntax highlight for VS Code, in `vscode/`
