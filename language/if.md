# if statement

Conditionally executes other statements.

### Syntax

```
<if condition>                       (1)
  statements

<instruction if condition>           (2)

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
2) One instruction, or a few short ones, with their condition in one tag.
3) The same as the second form, written as an [action](actions.md).
4) Executes the first block whose condition is true, and the `else` block when none is.

### Notes

A block that ends the program makes `else` unnecessary, because the lines after it are reached only when its condition was false.

### Example

```
<if attempts > 3>
  - reject
<accept if the order is complete>
- call the waiter if the table is waiting
```

### See also

- [Values](values.md)
- [Statements](statements.md)
