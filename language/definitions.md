# Definitions

A definition is a declaration that gives a name a meaning.

### Syntax

```
<define name>           (1)
  text

<define name>           (2)
  - action
  - action
```

1) The name means text. Wherever the name is used, the agent reads it with that meaning.
2) The name is a sequence of [actions](actions.md). The actions are executed where the name is used as a statement or as a value.

### Explanation

A definition executes nothing by itself. It takes effect only where a program uses its name.

Definitions that several programs share are kept in one file, and each program introduces the ones it uses with [load](load.md). The definitions that every system shares are kept in the [global definitions](../definitions.md) of this reference.

### Keywords

[`define`](keywords.md)

### Example

```
<define reject>
  the order is sent back to the waiter with the reason

<define load_attempts>
  - load the attempts file of the order if it exists
  - create the file with 0 if it doesn't exist

attempts = load_attempts       # executes the two actions
```

### See also

- [Declarations](declarations.md)
- [Variables](variables.md)
