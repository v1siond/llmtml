# Declarations

Declarations are how names are introduced into an llmtml program.

A declaration is one of the following:

- a [concept](concepts.md), which gives a name a meaning
- a [named action](actions.md), which gives a name to something the agent does
- a [variable](variables.md) declaration, which gives a name a value
- a [load](load.md) statement, which introduces names that are declared in another file

### Explanation

A name must be declared above the first line that uses it.

A concept, a named action and a loaded name are visible from their line to the end of the file. A variable holds its value from its line down, for as long as the agent is using the program or the skill.

An agent that a program starts sees none of the variables of that program.

### Example

```
<load accept, reject from shared/actions.md>       # introduces accept and reject
<define late_order>                                # introduces late_order
  - the order arrived after closing time
attempts = 0                                       # introduces attempts
```

### See also

- [Names](names.md)
