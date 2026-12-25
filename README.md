# llmtml reference

llmtml is a language for writing the instructions of an LLM as a program.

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
- [Global concepts](concepts.md), the names that mean the same in every system.
- [Global actions](actions.md), the named actions that every system shares. A system keeps the names of its own in a concepts file and an actions file of its own.
- [Proposed constructs](language/proposed.md)

## Using the reference with your programs

Programs live in their own repository, and that repository brings this reference in any way that suits it. Copying the files works, and so does a git submodule or a plain clone next to the programs. The language asks for nothing more than that the agent can read these pages.

## Other

- [Description of the approach](framework.md)
- Syntax highlight for VS Code, in `vscode/`
