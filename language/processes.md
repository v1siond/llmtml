# Processes

A process is a named sequence of statements. We keep it in its own file, so several programs can execute it.

### Syntax

```
<Process Name>               the name that programs use to load and execute the process
  - name
<Process description>        what the process does
  - text
<Process Rules>              optional: which agent executes the statements
  - text
load-statements              any number of load statements
<process>                    the statements that are executed
  statements
```

### Explanation

We introduce a process in a program with a [load](load.md) statement. Then we write a tag that begins with its name, and the agent executes the process there.

```
<name>
```

The agent executes the statements of the process in order. Then it continues after that tag, unless a statement of the process ended the program.

### Example

```
<load check_stock from shared/processes>
<if the order has items>
  <check_stock>
```

### See also

- [Programs](programs.md)
- [Proposed constructs](proposed.md)
