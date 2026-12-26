# Tags

A tag holds content, states a condition or executes something the program knows.

### Syntax

```
<text>                           (1)
<name>                           (2)
<text <name> text>               (3)
<name if condition>              (4)
```

1) A tag that holds content or a block. The lines indented under it are its content or its block.
2) An [action](actions.md): a tag that begins with a keyword, a loaded named action or a loaded process.
3) A tag that uses a [name](names.md). The agent replaces `<name>` with the value of the name.
4) An action and its condition in one tag. See [if](if.md).

### Explanation

A tag has no closing tag. Its block ends at the first line that has the indentation of the tag, or less.

A tag that holds content, such as the name or the rules of a process, is read and is never executed. Its content is the text indented under it, and every line of that text begins with a dash, also when the content is one line, such as a name or a description.

Under a tag that holds content, and under `<define name>`, a dash line is a line of that content or of that definition. Anywhere else, a dash line is an instruction written out as text, which the agent carries out. See [actions](actions.md).

`<` and `>` with a space on both sides are comparisons, and are never read as the brackets of a tag.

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
