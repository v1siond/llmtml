# Basic concepts

This section provides definitions for the terminology and the concepts used when describing the llmtml language.

An llmtml [program](programs.md) is a text file that contains [statements](statements.md) and [declarations](declarations.md). The agent that receives the program executes its lines in sequence, from the first line to the last.

Certain words in a program have a special meaning, and these are known as [keywords](keywords.md). Other words can be used as [names](names.md).

Declarations introduce names and give them a meaning or a [value](values.md). A [concept](concepts.md) gives a name a meaning, a [named action](actions.md) gives a name to something the agent does, and a [variable](variables.md) holds a value while the program executes.

The lines indented under a [tag](tags.md) form the block of that tag. A block ends at the first line that has the indentation of its tag, or less.

A line that begins with `#` is a comment. The agent reads a comment and never executes it.

An [action](actions.md) is an instruction. A tag executes a keyword or a loaded name, and a line that begins with a dash is an instruction written out as text.

A [process](processes.md) is a named sequence of statements kept in its own file.

### See also

- [Language](../language.md)
