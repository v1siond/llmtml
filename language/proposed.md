# Proposed constructs

We propose the constructs on this page. No program uses them yet, and their syntax may change.

### Map

A map is a list where every item has a key.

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

Executes a block until a condition is true. We must write the highest number of rounds, so a program always ends.

```
<repeat until condition, at most N times>
  statements
<if the limit was reached>
  statements
```

### Process inputs and result

A [process](processes.md) states the values it takes and gives a value back. When a process returns a value, the program keeps running.

```
<takes>
  - name, name
<process>
  statements
  <return value>

result = <name with value, value>
```

### See also

- [Keywords](keywords.md)
