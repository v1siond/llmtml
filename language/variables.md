# Variables

A variable is a name that holds a value while the program executes.

### Syntax

```
name = value                (1)
name = <instruction>        (2)
name = defined_name         (3)
```

1) The variable holds value.
2) The variable holds the result of instruction.
3) The variable holds the result of the actions of a [named action](actions.md).

### Explanation

A variable is visible from its line down, in its own block and in the blocks nested in it.

A variable ends with the program. A value that must be available to a later execution is kept in a file, and both the statement that reads it and the statement that changes it name that file.

### Example

```
attempts = <load the attempts file of the order, create it with 0 if it doesn't exist>
<if attempts > 3>
  <run reject>
<increase attempts + 1>
```

### See also

- [Values](values.md)
- [Declarations](declarations.md)
