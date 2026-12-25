# Rules

A rule is a named set of instructions that an agent follows in every context, and it is kept in its own file. Only the rule itself says where it stops applying.

### Syntax

```
load-statements              the load of the rule definition, and of any other name the rule uses
<Rule Name>                  the name that agents and programs use for the rule
  name
<Rule Description>           what the rule ensures
  text
<rule>                       the instructions that are always followed
  - instruction
<exception>                  optional: the only cases in which an instruction of the rule is not mandatory
  - text
```

### Explanation

A rule is read, and it is never executed as a sequence. Every instruction under `<rule>` holds at the same time, from the moment the agent reads the rule until its work ends.

The meaning of `rule` is a global definition, kept in [definitions.md](../definitions.md) with the other names that mean the same in every system. A rule file introduces it with a [load](load.md) statement.

An instruction of a rule has no exception other than the ones the rule lists under `<exception>`. A program, a process or another rule can't add one.

A system builds its skills out of rules and [processes](processes.md): a rule says what holds at all times, and a process says which steps are executed, and in which order.

### Keywords

[`rule`](keywords.md), [`exception`](keywords.md)

### Example

```
<load definitions from llmtml/definitions.md>
  - rule
<Rule Name>
  Clean Hands
<Rule Description>
  Ensures that no dish is touched with dirty hands
<rule>
  - Wash your hands before you touch any ingredient of an order.
<exception>
  - Washing again is not necessary between two dishes of the same order.
```

### See also

- [Definitions](definitions.md)
- [Processes](processes.md)
