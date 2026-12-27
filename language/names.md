# Names

A name is a sequence of letters, digits, spaces, underscores and dashes that refers to a concept, a named action, a variable, a list or a process.

### Syntax

```
name            (1)
<name>          (2)
{name}          (3)
```

1) The name itself, as written in a declaration.
2) The name when we use it inside a tag or a dash line. The agent replaces it with the value of the name.
3) A placeholder. The trigger that hands over the program fills it in before the agent receives the program.

### Explanation

The first character of a name must be a letter. Names are case-insensitive, and a space is the same as an underscore: `Process Rules` and `process_rules` are the same name. We write the name of a concept or of a named action with underscores, such as `report_message`, so it reads as one name inside a sentence.

When a name also exists outside the program, such as the name of a skill, we must write it exactly as it is written there.

We introduce every name with a [declaration](declarations.md) above the first line that uses it.

### Example

```
retries = 0                                 # declares retries
- delete <date>-<task>-retry if exist       # uses date and task
```

### See also

- [Keywords](keywords.md)
