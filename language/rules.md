# Rules

A rule is a named set of instructions that an agent follows in every context, and we keep it in its own file. Only the rule itself says where it stops applying.

### Syntax

```
load-statements              the load of the rule concept, and of any other name the rule uses
<Rule Name>                  the name that agents and programs use for the rule
  - name
<Rule Description>           what the rule ensures
  - text
<rule>                       the instructions that are always followed
  - instruction
<exception>                  optional: the only cases in which an instruction of the rule is not mandatory
  - text
```

### Explanation

The agent reads a rule, and it never executes it as a sequence. Every instruction under `<rule>` holds at the same time, from the moment the agent reads the rule until its work ends.

`rule` is a [global concept](../concepts.md). We introduce it in a rule file with a [load](load.md) statement.

The only exceptions to an instruction of a rule are the ones we list in that rule under `<exception>`. A program, a process or another rule can't add one.

We build the skills of a system out of rules and [processes](processes.md): a rule says what holds at all times, and a process says which steps the agent executes and in which order.

### Keywords

[`rule`](keywords.md), [`exception`](keywords.md)

### Example

```
<load rule from llmtml/concepts.md>
<Rule Name>
  - Clean Hands
<Rule Description>
  - Ensures that no dish is touched with dirty hands
<rule>
  - Wash your hands before you touch any ingredient of an order.
<exception>
  - Washing again is not necessary between two dishes of the same order.
```

### See also

- [Concepts](concepts.md)
- [Processes](processes.md)
