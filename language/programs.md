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

The agent that receives the program is its runtime. It executes the statements in sequence, from the first line to the last.

A program is handed to the agent by a trigger, such as a hook of the agent's tool. The trigger only hands over the text of the program and of the files that it loads.

When a statement cannot be executed, the program stops at that statement, and the agent reports the statement and the reason to whoever started the program.

### Example

```
<Hook Name>
  - check order
<hook description>
  - Runs before an order is sent to the kitchen
<load definitions from shared/definitions.md>
  - accept, reject
<if the order has no items>
  - reject
- accept
```

### See also

- [Processes](processes.md)
