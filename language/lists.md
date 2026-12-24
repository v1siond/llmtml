# Lists

A list is an ordered sequence of values.

### Syntax

```
name = [item,item,item]               (1)

<define name>                         (2)
  item, item, item

<add to name: item>                   (3)
<add to name: item if condition>      (4)
```

1) Declares a [variable](variables.md) that holds a list.
2) Declares a [definition](definitions.md) whose meaning is a list.
3) Appends item to the list.
4) Appends item to the list only when condition is true.

### Explanation

Items keep the order in which they were written or appended. A statement that names the list applies to every item of it.

### Keywords

[`add to`](keywords.md)

### Example

```
toppings = [cheese,tomato]
<add to toppings: basil if the order is vegetarian>
<prepare toppings if not prepared yet>     # applies to every item
```

### See also

- [Values](values.md)
