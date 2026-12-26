# Actions

An action is an instruction that the agent carries out.

### Syntax

```
<named_action>                 (1)
<process_name>                 (2)
- text                         (3)
<start text>                   (4)
action if condition            (5)
```

1) Executes a named action that the program declared or loaded. Several of them may share one tag: `<reject and finish_hook>`.
2) Executes the [process](processes.md) that has that name and that the program loaded.
3) An instruction written out as text. The agent does what the line says.
4) Starts another agent, which carries out its own instructions.
5) Any of the forms above, executed only when condition is true: `<reject if the order has no items>`, `- call the waiter if the table is waiting`.

### Explanation

A tag is for what the program already knows: a [keyword](keywords.md) of the language, or a name that the program declared or loaded. An instruction that is only text is a line that begins with a dash.

A [load](load.md) statement makes a named action or a process a word of the program. From that line on, a tag that begins with the name executes it, and nothing is written in front of the name.

An action belongs to the tag it is indented under, and is executed when the block of that tag is executed. An action with no tag above it belongs to the program.

One instruction, or a few short ones separated by commas, may share one action. Several instructions are written as several actions.

A dash line under a tag that holds content, such as `<Process Rules>` or `<rule>`, is an item of that content and is never executed. See [tags](tags.md).

### Named actions

A named action is a declaration that gives a name to something the agent does.

```
<define name>           (1)
  - text

<define name>           (2)
  - action
  - action
```

1) The name stands for what text tells the agent to do.
2) The name stands for a sequence of actions. They are executed where the name begins a tag or is used as a value.

A named action executes nothing by itself. It is executed where a program uses its name. It is shorter than a [process](processes.md), which has several steps and rules of its own, and it differs from a [rule](rules.md), which the agent follows in any context.

Named actions that several programs share are kept in one file, and each program introduces the ones it uses with [load](load.md). The [global actions](../actions.md) of this reference can be loaded by every program.

### Keywords

[`start`](keywords.md), [`if`](keywords.md), [`define`](keywords.md)

### Example

```
<if the order has no items>
  - delete the attempts file if it exists
  <reject>
  - tell the waiter the reason
<start a reviewer agent>
<check_stock>

<define reject>
  - the order is sent back to the waiter with the reason

<define load_attempts>
  - load the attempts file of the order if it exists
  - create the file with 0 if it doesn't exist

attempts = load_attempts       # executes the two actions
```

### See also

- [Concepts](concepts.md)
- [Tags](tags.md)
- [if](if.md)
