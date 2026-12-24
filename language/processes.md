# Processes

A process is a named sequence of statements that is kept in its own file, so that several programs can execute it.

### Syntax

```
<Process Name>               the name that programs use to load and run the process
  - name
<Process description>        what the process does
  - text
load-statements              any number of load statements
<Process Rules>              optional: which agent executes the statements
  - text
<process>                    the statements that are executed
  statements
```

### Explanation

A program introduces a process with a [load](load.md) statement and executes it with a `run` action.

```
- run name
```

The statements of the process are executed in sequence. Execution then continues after the `run` action, unless a statement of the process ended the program.

### Example

```
<load process from shared/processes>
  - check_stock
<if the order has items>
  - run check_stock
```

### See also

- [Programs](programs.md)
- [Proposed constructs](proposed.md)
