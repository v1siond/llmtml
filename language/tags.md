# Tags

A tag holds content, states a condition or executes something the program knows.

### Syntax

```
<text>                           (1)
<name>                           (2)
<text <name> text>               (3)
<name if condition>              (4)
```

1) A tag that holds content or a block. The lines we indent under it are its content or its block.
2) An [action](actions.md): a tag that begins with a keyword, a loaded named action or a loaded process.
3) A tag that uses a [name](names.md). The agent replaces `<name>` with the value of the name.
4) An action and its condition in one tag. See [if](if.md).

### Explanation

We don't write a closing tag. The block of a tag ends at the first line that has the same indentation as the tag, or less.

When a tag holds content, such as the name or the rules of a process, the agent reads it and never executes it. Its content is the text we indent under it, and we begin every line of that text with a dash. We do that also when the content is one line, such as a name or a description.

Under a tag that holds content, and under `<define name>`, a dash line is a line of that content or of that definition. Anywhere else, a dash line is an instruction written out as text, and the agent carries it out. See [actions](actions.md).

When we write `<` and `>` with a space on both sides they are comparisons, so the agent never reads them as the brackets of a tag.

### Example

```
<Process Name>                 # holds content
  - Check Stock
<Process Rules>                # holds content of several items
  - The cook executes every statement.
  - The waiter answers the questions of the cook.
<if stock < 3>                 # condition, with a comparison inside
  - order more from the supplier
```

### See also

- [Actions](actions.md)
- [Statements](statements.md)
