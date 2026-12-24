# Proposal: more language for llmtml

llmtml is a programming language approach to llm instructions. We manage complex logic with programming paradigms, so a long file of instructions becomes a small program. We write "load instruction from file", and the llm goes to the file, reads the instruction and executes it. It is what we would do in programming with syntax, done with human language optimized for llms.

Today the language has tags, definitions, loading from a file, one variable, conditionals and processes. This proposal adds what is missing to write bigger programs: a clear way to write variables, loops, arrays, maps and functions, and a few loose rules so every agent reads a program the same way.

Nothing here changes a program we already run. Each part shows how we write it today, when we do, and how we could write it.

## Variables

Today we have one, and it works:

```
retries = <load <date>-<task>-retry file inside <path>, create file if it doesn't exist with 0>
```

The rule: a name, `=`, then a value or a tag that gives the value. The name is used by itself after that.

```
limit = 3
report = <read the message that was blocked>
<retries > limit>
  <reject and finish hook>
```

A variable that must survive to the next run names its file, and the line that changes it says save:

```
<increase retries + 1 and save it to <date>-<task>-retry>
```

## Conditionals

Today we write them in more than one shape. The proposal keeps the shortest one: a tag with a question, the lines for yes indented under it, and `<else>` for no.

```
<retries > limit>
  <reject and finish hook>
<else>
  <ask agent: why?>
```

When there are more than two cases, each case is its own question and the last one is `<else>`:

```
<only language failed?>
  <instruct agent to reload communication skill>
<other mandatory_skills failed?>
  <ask agent: why?>
<else>
  <accept and finish hook>
```

A question that is false and has no `<else>` just goes on to the next line at its own level.

## Arrays

A list of things, written with commas on one line or one per line under its name.

```
<define reviewer_skills>
  human communication, in-your-words, review

skills_to_check =
  communication
  in-your-words
  autodevelopment
```

Asking about a list reads like a sentence:

```
<communication is in skills_to_check?>
<skills_to_check is empty?>
<add review to skills_to_check>
```

## Maps

A list where every item has a name and a value, one `name: value` per line.

```
results =
  communication: failed
  in-your-words: passed
  autodevelopment: passed
```

Reading one value and asking about all of them:

```
<results of communication is failed?>
<every value in results is passed?>
failed_skills = <names in results with value failed>
```

## Loops

Two kinds. One walks a list, the other repeats until something is true. Both are tags with their lines indented under them.

```
<for each skill in skills_to_check>
  <ask agent: did you load skill and follow its process strictly?>
  <set results of skill to the answer>
```

```
<repeat until report is human language, at most limit times>
  <instruct agent to fix report>
  <read report again>
<if the limit was reached>
  <reject and finish hook>
```

A repeat always says its highest number of rounds, and the line after it says what happens when that number is reached, so no program runs forever.

## Functions

Today a process is our function: a file with a `<process>` block, loaded with `<load process from ...>` and called by its name as a tag. The proposal adds what it takes and what it gives back.

```
<Process Name>
  check skills
<takes>
  agent, skills_to_check
<process>
  <for each skill in skills_to_check>
    <ask agent: did you load skill and follow its process strictly?>
    <set results of skill to the answer>
  <return results>
```

Calling it:

```
results = <check skills with agent, mandatory_skills>
```

A process that returns can be reused by any hook or skill, because it doesn't end the hook itself. The hook that called it decides to accept or reject.

## Loading

We already load definitions and processes from a file. The same line can load any instruction, which is what keeps programs short.

```
<load definitions from shared/definitions.md>
  accept, reject, finish hook
<load process from processes>
  check skills
<load instruction from skills/communication.md>
```

A name is loaded or defined above the first line that uses it.

## Who does each line

A program that starts another agent says who runs each line, once, at the top of the process. Our process already does it with `<process_rules>`. For one line that is different from the rule, the line starts with the name:

```
<reviewer: write results into the report file>
<agent: answer the reviewer's questions>
```

## Loose rules

These are the few rules that make every agent read a program the same way. Everything else stays free.

1. A program runs from top to bottom, one action per line.
2. A line indented under a tag belongs to that tag. The block ends where the indentation goes back.
3. One thing has one name. Capitals, spaces and underscores don't make a different name.
4. `name = value` makes a variable. `<define name>` gives a name a meaning in words.
5. A tag that ends in `?` or compares two things is a question. The lines under it run when the answer is yes, and `<else>` runs when it is no.
6. A value kept between runs names its file, and the line that changes it says save.
7. A loop says its list or its limit.
8. A process says what it takes and what it returns.
9. These first words of a tag belong to the language and mean the same in every program: define, load, if, else, for each, repeat, start, return, takes, set, run. A name of ours never starts with one of them.
10. A variable can be used from its line down, in its own block and in the blocks under it. A process sees only what it takes, and an agent started by the program sees only what the start line gives it.
11. A comparison inside a tag has a space on both sides, as in `<retries > limit>`. Angle brackets with no spaces are a tag or a name to fill in.
12. When a line can't be done, for example a file to load isn't there, the runner stops at that line and tells whoever started the program which line it was and why. It never skips the line and never guesses.
13. A line that starts with `#` is a note for the reader. The runner doesn't execute it.
14. A tag is structure or a condition, and a line that starts with `-` under it is an action.
15. A condition with one instruction, or a few small ones, can be written whole in one tag, with the instruction first and the condition after it, as in `<use autodevelopment if complex_review>`. With more instructions, each one goes on its own `-` line under the condition.
16. A value can be written in two ways, and both are accepted. In one line, with the instruction in a tag: `retries = <load <date>-<task>-retry file inside <path>, create file if it doesn't exist with 0>`. Or as a named block with one `-` line per instruction, called by its name, which is the one to use when several files share the same logic:

```
<define load_retries>
  - load <date>-<task>-retry file inside <path> if exist
  - create file if it doesn't exist with 0

retries = <load_retries>
```

What stays free: the words inside an action, closing tags, capitals, the order of definitions, and the style a program borrows from any other language.

## Checked against how programming languages are designed

We held this proposal against the usual good practices for a new language. This is where it stands.

What it already does:

1. One way to write each thing. Each part of the proposal picks one shape, so two programs that do the same read the same.
2. Every loop ends. A repeat carries its limit and the line for when the limit is reached.
3. Programs are split into files with one meaning per name, through load and define.
4. Functions have inputs and an output, so they can be reused and tested alone.
5. It stays small. Eleven words belong to the language and everything else is plain language.

What the check added, now rules 9 to 13: the list of words that belong to the language, where a variable can be used, how a comparison is told apart from a tag, what happens when a line fails, and notes.

What is still missing, and each one is its own piece of work:

1. Test programs. A language has small programs with a known result, run after every change to the language. We have none yet. Ours would be short llmtml files with the expected result written beside them, run by an agent.
2. A version. Programs don't say which version of the language they were written for, so a change to a rule can break an old program without anybody noticing.
3. The older programs. Our hook and process files were written before these rules and use more than one shape for a question. They keep working, and they should move to the one shape when we next touch them.
4. Kinds of value. Text, number, yes or no, list and map are never declared. For a runner that reads language this is fine today, and it is the first thing to tighten if two agents ever read the same value differently.

