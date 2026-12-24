# Declarations

Declarations are how names are introduced into an llmtml program.

A declaration is one of the following:

- a [definition](definitions.md), which gives a name a meaning
- a [variable](variables.md) declaration, which gives a name a value
- a [load](load.md) statement, which introduces names that are declared in another file

### Explanation

A name must be declared above the first line that uses it.

A definition and a loaded name are visible from their line to the end of the file. A variable is visible from its line down, in its own block and in the blocks nested in it.

An agent that a program starts sees none of the variables of that program.

### Example

```
<load definitions from shared/definitions.md>     # introduces accept and reject
  - accept, reject
<define late_order>                                # introduces late_order
  the order arrived after closing time
attempts = 0                                       # introduces attempts
```

### See also

- [Names](names.md)
