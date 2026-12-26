# Tags

A tag holds content, states a condition or gives an instruction.

### Syntax

```
<text>                           (1)
<instruction>                    (2)
<text <name> text>               (3)
<instruction if condition>       (4)
```

1) A tag that holds content or a block. The lines indented under it are its content or its block.
2) An [action](actions.md). The agent carries out the instruction.
3) A tag that uses a [name](names.md). The agent replaces `<name>` with the value of the name.
4) An instruction and its condition in one tag. See [if](if.md).

### Explanation

A tag has no closing tag. Its block ends at the first line that has the indentation of the tag, or less.

A tag that holds content, such as the name or the rules of a process, is read and is never executed. Its content is the text indented under it. When the content has several items, each item is a line that begins with a dash.

A dash line is always an item of content. An instruction that the agent executes is always a tag.

`<` and `>` with a space on both sides are comparisons, and are never read as the brackets of a tag.

### Example

```
<Process Name>                 # holds content
  Check Stock
<Process Rules>                # holds content of several items
  - The cook executes every statement.
  - The waiter answers the questions of the cook.
<if stock < 3>                 # condition, with a comparison inside
  <order more from the supplier>
```

### See also

- [Actions](actions.md)
- [Statements](statements.md)
