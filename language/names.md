# Names

A name is a sequence of letters, digits, spaces, underscores and dashes that refers to a concept, a named action, a variable, a list or a process.

### Syntax

```
name            (1)
<name>          (2)
{name}          (3)
```

1) The name itself, as written in a declaration.
2) A use of the name inside a tag or a dash line. The agent replaces it with the value of the name.
3) A placeholder. The trigger that hands over the program fills it in before the agent receives the program.

### Explanation

The first character of a name must be a letter. Names are case-insensitive, and a space is equivalent to an underscore: `Process Rules` and `process_rules` are the same name. The name of a concept or of a named action is written with underscores, such as `report_message`, so that it reads as one name inside a sentence.

A name that also exists outside the program, such as the name of a skill, must be written exactly as it is written there.

Every name is introduced by a [declaration](declarations.md) above the first line that uses it.

### Example

```
retries = 0                                 # declares retries
- delete <date>-<task>-retry if exist       # uses date and task
```

### See also

- [Keywords](keywords.md)
