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

1) Text. When a value is none of the other kinds, it is text.
2) A whole number, such as `0` or `3`.
3) A truth value. It is the agent's answer to a question, or the meaning of a name that we defined as true or false.
4) A [list](lists.md).
5) The result of an instruction. The agent executes the instruction, and its result is the value.

### Operators

```
a > b      a < b      a >= b      a <= b      a == b
a + b      a - b
```

We write an operator with a space on both sides. With those spaces `<` and `>` are comparisons, so the agent never reads them as the brackets of a [tag](tags.md).

### Example

```
retries = 0                       # number
<if retries > 3>                  # comparison
<if agent has good_reason?>       # truth value, answered by the agent
```

### See also

- [Variables](variables.md)
- [if](if.md)
