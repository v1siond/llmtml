# Actions

An action is an instruction that the agent carries out. It is a line that begins with a dash.

### Syntax

```
- text                     (1)
- text if condition        (2)
- start text               (3)
- run name                 (4)
```

1) The agent carries out text.
2) The agent carries out text only when condition is true.
3) Starts another agent, which carries out its own instructions.
4) Executes the [process](processes.md) or the [definition](definitions.md) that has that name.

### Explanation

An action belongs to the tag it is indented under, and is executed when the block of that tag is executed. An action with no tag above it belongs to the program.

One instruction, or a few short ones separated by commas, may share one action. Several instructions are written as several actions.

### Keywords

[`start`](keywords.md), [`run`](keywords.md), [`if`](keywords.md)

### Example

```
<if the order has no items>
  - delete the attempts file if it exists
  - reject, tell the waiter the reason
- start a reviewer agent
- run check_stock
```

### See also

- [Tags](tags.md)
- [if](if.md)
