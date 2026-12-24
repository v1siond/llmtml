# Values

A value is what a name holds and what a condition compares.

### Kinds of values

```
text                       (1)
number                     (2)
true | false               (3)
[item,item,item]           (4)
<instruction>              (5)
```

1) Text. Everything that is no other kind of value is text.
2) A whole number, such as `0` or `3`.
3) A truth value. It is the answer of the agent to a question, or the meaning of a name that is defined as true or false.
4) A [list](lists.md).
5) The result of an instruction. The agent executes the instruction, and its result is the value.

### Operators

```
a > b      a < b      a >= b      a <= b      a == b
a + b      a - b
```

An operator has a space on both sides. `<` and `>` with a space on both sides are comparisons, and are never read as the brackets of a [tag](tags.md).

### Example

```
retries = 0                       # number
<if retries > 3>                  # comparison
<if agent has good_reason?>       # truth value, answered by the agent
```

### See also

- [Variables](variables.md)
- [if](if.md)
