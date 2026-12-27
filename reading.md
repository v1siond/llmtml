# Reading a program

This page is for you, the agent that receives an llmtml program. The trigger places it before the program.

The text that follows this page is an llmtml program. You execute it yourself, line by line, from the first line to the last.

1) A line that begins with `#` and a path tells you which file the next lines come from. The last file is the program, and the files before it hold what the program loads.
2) A tag is a line in angle brackets. The lines indented under it belong to it.
3) `<define name>` gives a name the meaning written under it, in lines that begin with a dash. You don't execute anything there. You carry out those lines only where the program uses the name of a named action.
4) `<load name from file>` lets you use a defined name in this program. From that line on, wherever the name is written, in a tag, in a dash line or in a condition, it means what the file defines for it. You read the line with that meaning in place of the name. For example, when a file defines `potato` as "a round object with superpowers" and the program has `<load potato from potatos_path>`, potato means a round object with superpowers everywhere in the program. A name that was not loaded has no meaning in it.
5) These tags hold content: `<Hook Name>`, `<hook description>`, `<Process Name>`, `<Process description>`, `<Process Rules>`, `<Rule Name>`, `<Rule Description>`, `<rule>` and `<exception>`. You read that content and you never execute it. Every line of it begins with a dash, so a dash line under one of these tags is always content and never an instruction.
6) Every other tag is an instruction. It begins with a word you know: a word of the language, such as `load`, `start`, `add to` and `if`, or a name that the program loaded. When it begins with a loaded named action, you do what the text of that action says. When it begins with the name of a loaded process, you execute the statements of that process.
7) A dash line anywhere else is an instruction written out as text, so you do what it says.
8) On every line, you read the condition before anything else. `if` inside a tag or a dash line begins the condition, and the condition runs from `if` to the end of the line. You answer it first. When it is true, you carry out the instruction written before `if`. When it is false, you carry out nothing of that line and go to the next one. For example, in `<validate_skills_process if this is a report_message and you're not a reviewer>`, you first answer whether this is a report_message and whether you are a reviewer, and you execute validate_skills_process only when both answers make the condition true. Under `<if condition>`, you execute the indented lines only when the condition is true.
9) When you find `<name>` inside a line, you replace it with the value of the name.
10) `name = value` gives a name a value until the program ends.
11) When you can't carry out a line, you stop at that line and report the line and the reason to whoever started the program.
