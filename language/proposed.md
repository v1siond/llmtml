# Proposed constructs

The constructs on this page are proposed. No program uses them yet, and their syntax may change.

### Map

A map is a list in which every item has a key.

```
name =
  key: value
  key: value

<if name of key is value>
```

### for each

Executes a block once for every item of a [list](lists.md).

```
<for each item in list>
  statements
```

### repeat

Executes a block until a condition is true. The highest number of rounds is required, so that a program always ends.

```
<repeat until condition, at most N times>
  statements
<if the limit was reached>
  statements
```

### Process inputs and result

A [process](processes.md) states the values it takes and gives a value back. A process that returns a value leaves the program running.

```
<takes>
  - name, name
<process>
  statements
  <return value>

result = <run name with value, value>
```

### See also

- [Keywords](keywords.md)
