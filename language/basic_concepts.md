# Basic concepts

On this page we define the terms and the concepts we use to describe the llmtml language.

An llmtml [program](programs.md) is a text file where we write [statements](statements.md) and [declarations](declarations.md). The agent that receives the program executes its lines in order, from the first line to the last.

Some words have a special meaning in a program. We call them [keywords](keywords.md). We can use other words as [names](names.md).

With declarations we introduce names and give them a meaning or a [value](values.md). A [concept](concepts.md) gives a name a meaning, a [named action](actions.md) gives a name to something the agent does, and a [variable](variables.md) holds a value while the program executes.

The lines we indent under a [tag](tags.md) form the block of that tag. The block ends at the first line that has the same indentation as its tag, or less.

A line that begins with `#` is a comment, so the agent reads it and never executes it.

An [action](actions.md) is an instruction. When we write a tag, the agent executes a keyword or a loaded name. When we write a line that begins with a dash, it is an instruction written out as text.

A [process](processes.md) is a named sequence of statements that we keep in its own file.

### See also

- [Language](../language.md)
