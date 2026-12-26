# if statement

Conditionally executes other statements.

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

1) Executes statements when condition is true. When it is false, execution continues at the next line that has the indentation of the `if`.
2) A loaded named action or process, or a few of them, with their condition in one tag.
3) An instruction written out as text, with its condition.
4) Executes the first block whose condition is true, and the `else` block when none is.

### Notes

A condition is read before anything else on its line. In forms (2) and (3) the condition is everything from `if` to the end of the line, and the agent answers it first. The action or the text before `if` is carried out only when the answer is true, and no part of it when the answer is false.

```
<send_receipt and close_order if the order is paid and it has no open items>
```

The agent first answers whether the order is paid and has no open items. Only then does it execute `send_receipt` and `close_order`.

A block that ends the program makes `else` unnecessary, because the lines after it are reached only when its condition was false.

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
