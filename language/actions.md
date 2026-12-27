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

1) Executes a named action that the program declared or loaded. We can put several of them in one tag: `<reject and finish_hook>`.
2) Executes the loaded [process](processes.md) that has that name.
3) An instruction written out as text, so the agent does what the line says.
4) Starts another agent, which carries out its own instructions.
5) Any of the forms above, executed only when condition is true: `<reject if the order has no items>`, `- call the waiter if the table is waiting`.

### Explanation

We use a tag for what the program already knows: a [keyword](keywords.md) of the language, or a name that the program declared or loaded. When an instruction is only text, we write it on a line that begins with a dash.

When we introduce a named action or a process with a [load](load.md) statement, it becomes a word of the program. From that line on, the agent executes it when a tag begins with its name, and we write nothing in front of the name.

An action belongs to the tag we indent it under, so the agent executes it when it executes the block of that tag. When an action has no tag above it, it belongs to the program.

We can write one instruction in an action, or a few short ones separated by commas. When we have several instructions, we write several actions.

A dash line under a tag that holds content, such as `<Process Rules>` or `<rule>`, is an item of that content, so the agent never executes it. See [tags](tags.md).

### Named actions

A named action is a declaration where we give a name to something the agent does.

```
<define name>           (1)
  - text

<define name>           (2)
  - action
  - action
```

1) The name stands for what text tells the agent to do.
2) The name stands for a sequence of actions. The agent executes them where the name begins a tag or where we use it as a value.

A named action doesn't execute anything by itself. The agent executes it where a program uses its name. It is shorter than a [process](processes.md), which has several steps and its own rules. It is also different from a [rule](rules.md), because the agent follows a rule in any context.

We keep the named actions that several programs share in one file. Each program introduces the ones it uses with [load](load.md). Every program can load the [global actions](../actions.md) of this reference.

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
