# Statements

Statements are the lines of an llmtml program that the agent executes in order. For example:

```
<load accept, reject from shared/actions.md>       # load statement
attempts = 0                                       # declaration
<if the order has no items>                        # if statement
  <reject>                                         # action
<accept>                                           # action
```

In llmtml we have these types of statements:

- [actions](actions.md)
- [if statements](if.md)
- [load statements](load.md)
- [declarations](declarations.md)
- [tags](tags.md) that hold content

### Blocks

We use a block to group a sequence of statements under a tag.

```
<tag>
  statement
  statement
```

We indent the statements of a block deeper than their tag. The block ends at the first line that has the same indentation as the tag, or less, so there is no closing tag.

### See also

- [Basic concepts](basic_concepts.md)
