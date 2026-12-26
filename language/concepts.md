# Concepts

A concept is a declaration that gives a name a meaning.

### Syntax

```
<define name>
  text
```

The name means text. Wherever the name is used, the agent reads it with that meaning.

### Explanation

A concept executes nothing. It says what a name means, and it takes effect only where a program uses the name.

The text of a concept is written for the place where the name is used. In `<use model <menu_writer_v2> to write the menu>` the agent reads the text of `menu_writer_v2` in place of the name, so that text holds only the path or the command of the model.

A name whose text says what the agent does, such as `reject`, is a [named action](actions.md) and is kept apart from the concepts.

Concepts that several programs share are kept in one file, and each program introduces the ones it uses with [load](load.md). The [global concepts](../concepts.md) of this reference can be loaded by every program.

### Keywords

[`define`](keywords.md)

### Example

```
<define late_order>
  an order that arrived after closing time

<if the order is a late_order>
  <run reject>
```

### See also

- [Actions](actions.md)
- [Declarations](declarations.md)
- [Variables](variables.md)
