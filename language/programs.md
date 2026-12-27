# Programs

A program is a text file with the extension `.llmtml` that an agent executes.

### Syntax

```
<Hook Name>
  - name
<hook description>
  - text
load-statements
statements
```

| | |
|---|---|
| name | the name of the program |
| text | what the program does and when it executes |
| load-statements | any number of [load](load.md) statements |
| statements | the [statements](statements.md) that the agent executes |

### Explanation

The agent that receives the program is its runtime, so it executes the statements in order, from the first line to the last.

We hand a program to the agent with a trigger, such as a hook of the agent's tool. The trigger only hands over the text of the program and of the files that the program loads.

When the agent can't execute a statement, the program stops at that statement, and the agent reports the statement and the reason to whoever started the program.

### Example

```
<Hook Name>
  - check order
<hook description>
  - Runs before an order is sent to the kitchen
<load accept, reject from shared/actions.md>
<if the order has no items>
  <reject>
<accept>
```

### See also

- [Processes](processes.md)
