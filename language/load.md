# load statement

Introduces definitions or a process that are declared in another file.

### Syntax

```
<load definitions from file>          (1)
  - name, name, name as new_name

<load process from folder>            (2)
  - name
```

| | |
|---|---|
| file | the path of a file of [definitions](definitions.md) |
| folder | the path of a folder of [process](processes.md) files |
| name | a name declared in that file, or the name of a process |
| new_name | the name that the loaded definition has inside this program |

### Explanation

1) Introduces the listed definitions. Only the listed names are introduced.
2) Introduces the process that has that name.

A load statement appears above the first line that uses one of its names.

### Keywords

[`load`](keywords.md), [`from`](keywords.md), [`as`](keywords.md)

### Example

```
<load definitions from shared/definitions.md>
  - accept, reject, order_arrived_after_closing_time as late_order
<load process from shared/processes>
  - check_stock
```

### See also

- [Declarations](declarations.md)
