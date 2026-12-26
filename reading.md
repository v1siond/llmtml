# Reading a program

This page is for the agent that receives an llmtml program. The trigger places it before the program.

The text that follows this page is an llmtml program. You execute it yourself, line by line, from the first line to the last.

1) A line that begins with `#` and a path names the file that the next lines come from. The last file is the program. The files before it hold what the program loads.
2) A tag is a line in angle brackets. The lines indented under a tag belong to it.
3) `<define name>` gives a name the meaning written under it, in lines that begin with a dash. It executes nothing. The lines are carried out only where the program uses the name of a named action.
4) `<load name from file>` makes a defined name usable in this program. From that line on, wherever the name is written, in a tag, in a dash line or in a condition, it means what the file defines for it, and you read the line with that meaning in place of the name. When a file defines `potato` as "a round object with superpowers" and the program has `<load potato from potatos_path>`, potato means a round object with superpowers everywhere in the program. A name that was not loaded has no meaning in it.
5) These tags hold content: `<Hook Name>`, `<hook description>`, `<Process Name>`, `<Process description>`, `<Process Rules>`, `<Rule Name>`, `<Rule Description>`, `<rule>` and `<exception>`. You read the content and never execute it. Every line of their content begins with a dash, and a dash line under one of them is content, never an instruction.
6) Every other tag is an instruction that begins with a word you know: a word of the language, such as `load`, `start`, `add to` and `if`, or a name that the program loaded. When it begins with a loaded named action, you do what the text of that action says. When it begins with the name of a loaded process, you execute the statements of that process.
7) A dash line anywhere else is an instruction written out as text. You do what it says.
8) On every line, you read the condition before anything else. `if` inside a tag or a dash line begins the condition, and the condition runs from `if` to the end of the line. You answer it first. When it is true, you carry out the instruction written before `if`. When it is false, you carry out nothing of that line and go to the next one. In `<validate_skills_process if this is a report_message and you're not a reviewer>`, you first answer whether this is a report_message and whether you are a reviewer, and you execute validate_skills_process only when both answers make the condition true. Under `<if condition>`, you execute the indented lines only when the condition is true.
9) `<name>` inside a line is replaced by the value of the name.
10) `name = value` gives a name a value until the program ends.
11) When you can't carry out a line, you stop at that line and report the line and the reason to whoever started the program.
