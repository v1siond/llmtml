# Concepts

A concept is a declaration where we give a name a meaning.

### Syntax

```
<define name>
  - text
```

The name means text, so wherever we use the name, the agent reads it with that meaning.

### Explanation

A concept doesn't execute anything. It says what a name means, and it takes effect only where a program uses the name.

We write the text of a concept for the place where we use the name. For example, in `- use model <menu_writer_v2> to write the menu` the agent reads the text of `menu_writer_v2` in place of the name, so that text holds only the path or the command of the model.

When the text of a name says what the agent does, as with `reject`, the name is a [named action](actions.md). We keep it apart from the concepts.

We keep the concepts that several programs share in one file. Each program introduces the ones it uses with [load](load.md). Every program can load the [global concepts](../concepts.md) of this reference.

### Keywords

[`define`](keywords.md)

### Example

```
<define late_order>
  - an order that arrived after closing time

<if the order is a late_order>
  <reject>
```

### See also

- [Actions](actions.md)
- [Declarations](declarations.md)
- [Variables](variables.md)
