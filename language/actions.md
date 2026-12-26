# Actions

An action is an instruction that the agent carries out. It is written as a [tag](tags.md).

### Syntax

```
<text>                     (1)
<text if condition>        (2)
<start text>               (3)
<run name>                 (4)
```

1) The agent carries out text.
2) The agent carries out text only when condition is true.
3) Starts another agent, which carries out its own instructions.
4) Executes the [process](processes.md) or the named actions that have those names.

### Explanation

An action belongs to the tag it is indented under, and is executed when the block of that tag is executed. An action with no tag above it belongs to the program.

One instruction, or a few short ones separated by commas, may share one action. Several instructions are written as several actions.

A line that begins with a dash is never an action. It is an item of the content of a tag. See [tags](tags.md).

### Named actions

A named action is a declaration that gives a name to something the agent does.

```
<define name>           (1)
  text

<define name>           (2)
  <action>
  <action>
```

1) The name stands for what text tells the agent to do.
2) The name stands for a sequence of actions. They are executed where the name is used as a statement or as a value.

A named action executes nothing by itself. It is executed where a program uses its name. It is shorter than a [process](processes.md), which has several steps and rules of its own, and it differs from a [rule](rules.md), which the agent follows in any context.

Named actions that several programs share are kept in one file, and each program introduces the ones it uses with [load](load.md). The [global actions](../actions.md) of this reference can be loaded by every program.

### Keywords

[`start`](keywords.md), [`run`](keywords.md), [`if`](keywords.md), [`define`](keywords.md)

### Example

```
<if the order has no items>
  <delete the attempts file if it exists>
  <run reject, tell the waiter the reason>
<start a reviewer agent>
<run check_stock>

<define reject>
  the order is sent back to the waiter with the reason

<define load_attempts>
  <load the attempts file of the order if it exists>
  <create the file with 0 if it doesn't exist>

attempts = load_attempts       # executes the two actions
```

### See also

- [Concepts](concepts.md)
- [Tags](tags.md)
- [if](if.md)
