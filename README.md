# llmtml reference

llmtml is a language we use to write the instructions of an LLM as a program.

This reference describes version 0.5.0 of the language. We list the changes of every version in the [changelog](CHANGELOG.md).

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

Every program can load these names. We declare the concepts, such as `rule` and `report_message`, in `concepts.md`, and the named actions, such as `accept` and `reject`, in `actions.md`.

When only one system uses a concept or a named action, we declare it in a file of that system.

## Using the reference with your programs

We keep our programs in their own repository. That repository can bring this reference in any way that suits it. We can copy the files, use a git submodule or put a plain clone next to the programs. The only thing the language needs is that the agent can read these pages.

## Other

- [Changelog](CHANGELOG.md)
- [Description of the approach](framework.md)
- Syntax highlight for VS Code, in `vscode/`
