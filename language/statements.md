# Statements

Statements are the lines of an llmtml program that are executed in sequence. For example:

```
<load actions from shared/actions.md>             # load statement
  - accept, reject
attempts = 0                                       # declaration
<if the order has no items>                        # if statement
  - reject                                         # action
- accept                                           # action
```

llmtml includes the following types of statements:

- [actions](actions.md)
- [if statements](if.md)
- [load statements](load.md)
- [declarations](declarations.md)
- [tags](tags.md) that hold content

### Blocks

A block groups a sequence of statements under a tag.

```
<tag>
  statement
  statement
```

The statements of a block are indented deeper than their tag. The block ends at the first line that has the indentation of the tag, or less. There is no closing tag.

### See also

- [Basic concepts](basic_concepts.md)
