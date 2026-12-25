# load statement

Introduces definitions or a process that are declared in another file.

### Syntax

```
<load definitions from file>          (1)
  - name, name, name as new_name

<load process from folder>            (2)
  - name

<load kind name from file>            (3)
```

| | |
|---|---|
| file | the path of a file of [definitions](definitions.md) |
| folder | the path of a folder of [process](processes.md) files |
| name | a name declared in that file, or the name of a process |
| new_name | the name that the loaded definition has inside this program |
| kind | a loaded definition that says how a thing of that kind is used, for example `text_model` |

### Explanation

1) Introduces the listed definitions. Only the listed names are introduced.
2) Introduces the process that has that name.
3) Introduces one name as a thing of that kind. The definition of the name holds only what changes from one thing of the kind to another, such as a path or a command, and the definition of the kind says how it is used.

A load statement appears above the first line that uses one of its names.

### Keywords

[`load`](keywords.md), [`from`](keywords.md), [`as`](keywords.md)

### Example

```
<load definitions from shared/definitions.md>
  - accept, reject, order_arrived_after_closing_time as late_order
<load process from shared/processes>
  - check_stock
<load text_model menu_writer_v2 from shared/models.md>

- use model <menu_writer_v2> to write the menu of the day
```

### See also

- [Declarations](declarations.md)
