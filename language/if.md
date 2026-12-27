# if statement

With an if statement, the agent executes other statements depending on a condition.

### Syntax

```
<if condition>                       (1)
  statements

<name if condition>                  (2)

- text if condition                  (3)

<if condition>                       (4)
  statements
<else if condition>
  statements
<else>
  statements
```

### Condition

```
a > b                      a comparison of two values
the order has no items?    a question that the agent answers with yes or no
name                       a name that is defined as true or false
```

### Explanation

1) Executes statements when condition is true. When it is false, the agent continues at the next line that has the same indentation as the `if`.
2) A loaded named action or process, or a few of them, that we write in one tag with their condition.
3) An instruction that we write out as text, with its condition.
4) Executes the first block whose condition is true, and the `else` block when no condition is true.

### Notes

The agent reads the condition before anything else on its line. In forms (2) and (3) the condition is everything from `if` to the end of the line, and the agent answers it first. It carries out the action or the text before `if` only when the answer is true. When the answer is false, it carries out no part of it.

```
<send_receipt and close_order if the order is paid and it has no open items>
```

In this example, the agent first answers whether the order is paid and has no open items. It executes `send_receipt` and `close_order` only when the answer is true.

When a block ends the program we don't need `else`, because the agent reaches the lines after the block only when its condition was false.

### Example

```
<if attempts > 3>
  <reject>
<accept if the order is complete>
- call the waiter if the table is waiting
```

### See also

- [Values](values.md)
- [Statements](statements.md)
