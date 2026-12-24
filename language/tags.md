# Tags

A tag marks structure or a condition.

### Syntax

```
<text>                           (1)
<text <name> text>               (2)
<instruction if condition>       (3)
```

1) A plain tag. The lines indented under it are its block.
2) A tag that uses a [name](names.md). The agent replaces `<name>` with the value of the name.
3) An instruction and its condition in one tag. See [if](if.md).

### Explanation

A tag has no closing tag. Its block ends at the first line that has the indentation of the tag, or less.

A tag that holds content, such as the name or the rules of a process, is read and is never executed. The dash lines under it are the items of that content.

`<` and `>` with a space on both sides are comparisons, and are never read as the brackets of a tag.

### Example

```
<Process Name>                 # holds content
  - Check Stock
<if stock < 3>                 # condition, with a comparison inside
  - order more from the supplier
```

### See also

- [Actions](actions.md)
- [Statements](statements.md)
