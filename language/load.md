# load statement

With a load statement we introduce concepts, named actions or a process that we declared in another file.

### Syntax

```
<load name, name as new_name from file>     (1)

<load name from folder>                     (2)

<load kind name from file>                  (3)
```

| | |
|---|---|
| file | the path of a file of [concepts](concepts.md) or of [named actions](actions.md) |
| folder | the path of a folder of [process](processes.md) files |
| name | a name declared in that file, or the name of a process |
| new_name | the name that the loaded concept or action has inside this program |
| kind | a loaded concept that says how a thing of that kind is used, for example `text_model` |

### Explanation

1) Introduces the concepts or named actions that we list, and only those.
2) Introduces the process that has that name.
3) Introduces one name as a thing of that kind. The concept of the name holds only what changes from one thing of the kind to another, such as a path or a command. The concept of the kind says how the agent uses it.

We write a load statement above the first line that uses one of its names.

### Meaning of a loaded name

The agent replaces a loaded name with what its file defines. From the load statement on, wherever we write the name, in a tag, in a dash line or in a condition, the agent reads the line with the definition in place of the name.

```
# potatos_path
<define potato>
  - a round object with superpowers

# the program
<load potato from potatos_path>
- peel every potato
```

In the program, potato means a round object with superpowers, so the agent peels every round object with superpowers.

### Paths

A path begins at the folder that holds our programs. We usually place this reference in that folder as `llmtml`, so `llmtml/concepts.md` is the file of [global concepts](../concepts.md).

The first part of a path may be a name, such as `shared_folder_path`. The trigger that hands over the program gives that name its value.

### Keywords

[`load`](keywords.md), [`from`](keywords.md), [`as`](keywords.md)

### Example

```
<load order_arrived_after_closing_time as late_order from shared/concepts.md>
<load accept, reject from shared/actions.md>
<load check_stock from shared/processes>
<load text_model menu_writer_v2 from shared/models.md>
<load rule from llmtml/concepts.md>                      # a global concept
<load opening_hours from shared_folder_path/concepts.md> # the trigger names the folder

- use model <menu_writer_v2> to write the menu of the day
```

### See also

- [Declarations](declarations.md)
