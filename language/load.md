# load statement

Introduces concepts, named actions or a process that are declared in another file.

### Syntax

```
<load concepts from file>             (1)
  - name, name, name as new_name

<load actions from file>              (1)
  - name, name

<load process from folder>            (2)
  - name

<load kind name from file>            (3)
```

| | |
|---|---|
| file | the path of a file of [concepts](concepts.md) or of [named actions](actions.md) |
| folder | the path of a folder of [process](processes.md) files |
| name | a name declared in that file, or the name of a process |
| new_name | the name that the loaded concept or action has inside this program |
| kind | a loaded concept that says how a thing of that kind is used, for example `text_model` |

### Explanation

1) Introduces the listed concepts or named actions. Only the listed names are introduced.
2) Introduces the process that has that name.
3) Introduces one name as a thing of that kind. The concept of the name holds only what changes from one thing of the kind to another, such as a path or a command, and the concept of the kind says how it is used.

A load statement appears above the first line that uses one of its names.

### Keywords

[`load`](keywords.md), [`from`](keywords.md), [`as`](keywords.md)

### Example

```
<load concepts from shared/concepts.md>
  - order_arrived_after_closing_time as late_order
<load actions from shared/actions.md>
  - accept, reject
<load process from shared/processes>
  - check_stock
<load text_model menu_writer_v2 from shared/models.md>

- use model <menu_writer_v2> to write the menu of the day
```

### See also

- [Declarations](declarations.md)
