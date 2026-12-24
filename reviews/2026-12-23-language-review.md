Our description is not ready for wider use yet, because it shows one working program and states almost no meaning for its constructs. Our hook works today because the program that runs it tells the reviewer in plain English what our language leaves out. That program gives the reviewer its role, the retry file, the list of skills, the way language is scored and the shape of the answer. Every line number I give below is in `framework.md`.

We define variables by example only, in three ways.
1. A name gets a text meaning with `<define name>` on lines 38 to 46.
2. A name gets a value with `=` on line 52.
3. A name gets a second name with `as` on line 106.

That leaves an agent four things to guess about our variables.
1. Nobody gives `<date>`, `<task>` and `<path>` on line 109 a value.
2. We load the count from a file on line 109 and increase it on line 134, and no line saves it back.
3. We set the count outside `<start reviewer agent>` and read it inside, so the agent has to guess whether the started agent sees it.
4. A name may be used before we load the file that defines it, as line 146 does with "report message".

We write conditionals in four shapes and explain none of them.
1. Line 51 has `<if "question" is true and ...>`.
2. Line 54 has `<is this retries > 3>`, with no "if".
3. Lines 58 to 62 have a question tag followed by `<if yes>` and `<if no>`.
4. Line 68 puts a condition and an action in one tag.

An agent has to guess three things about our conditionals.
1. When a condition is false and has no second branch, as on line 54, it has to guess where the run goes next.
2. Line 115 asks two questions and takes one yes or no, so one yes and one no has no stated branch.
3. Lines 120 and 125 may be either/or or may both run, and our description doesn't say which.

We have no loop in the description, though I found two hidden in our example. Checking `mandatory_skills` on line 115 is a pass over a list, and the retry is a loop across runs with its count in a file.

A loop in our language needs three things.
1. It needs a start that names the list it walks or the condition it waits for.
2. It needs an end, which is the list running out or the condition turning true.
3. It needs a highest number of rounds written in the loop itself, with a line for what happens when that number is reached.

A loop across runs also needs the file that holds its count, the line that saves it and the line that clears it. Line 111 allows four rejections before we call the manager, while your note on line 155 says three tries, so one of the two is off by one.

Arrays appear twice in our text, as names with commas on line 106 and as a definition in prose on lines 94 to 96. We have no way to write the members of a list, to ask whether something is in it, or to walk it. `mandatory_skills` names no members and no place to read them, so two reviewers check different skills.

We define nothing for maps. Our example needs one on line 120, because "the only skill that failed" asks for a result per skill. It uses a second one on line 109, where the retry file is a count per date and task, so an agent has to invent both shapes.

The nearest thing we have to a function is a process, which is a file with a `<process>` block on line 108, loaded on lines 143 and 144 and called by its name as a tag on line 147.

An agent has to guess three things about our processes.
1. The process takes no stated inputs, though it uses the report, the agent, the task and the path.
2. It gives nothing back and ends the hook itself on lines 114, 118, 124 and 134, so a skill can't reuse it.
3. `<start reviewer agent>` on line 110 doesn't say what the started agent receives, what it hands back, or which of the two carries out the lines under it.

In our syntax, indentation as blocks reads the same for every agent, and open tags cause no wrong run. The guesses come from four places.
1. Plain text under a tag is content on line 39 and an action on line 52.
2. Angle brackets are both tags and placeholders on line 112.
3. A `>` inside a tag is a comparison on line 111.
4. The word "you" doesn't say who acts.

I also found thirteen gaps in our examples.
1. On lines 146 and 148, the model that reads the program is the reviewer, so "you're not a reviewer" is false by the letter, and line 148 then accepts every message.
2. On lines 109 and 134 we never save the count, so line 111 can never turn true and the agent is rejected for good.
3. On line 109 the date has no source. If it means today, a task that crosses midnight starts again from 0.
4. Line 115 asks "did you follow", which puts the question to the reviewer about itself, while we mean it for the agent that wrote the report.
5. Line 93 calls for a score under 90 and we name no scale or check, so two reviewers score the same text differently.
6. Line 120 says "language", line 96 says "human language" and line 121 says "communication skill", and no line says that these are one skill.
7. Line 125 asks "why?" and names no place to read the reason from.
8. Line 104 promises a check of assigned skills and line 115 asks only about mandatory ones, so we accept an agent that skipped an assigned skill.
9. Lines 105 and 143 name paths that don't exist. Our files are `shared/definitions.llmtml` and a `processes` folder beside `shared`, so an agent that follows the load line stops there.
10. Line 124 ends with "send agent report", which is neither accept nor reject, and line 132 rejects and then runs two more lines.
11. In our first example a message that is no report reaches line 77 with no ending. Line 148 fixes that in the second example.
12. Lines 48 and 49 are an empty closed tag that reads as a call or as an empty definition.
13. Line 69 uses `good_reason` before any line defines it. Line 106 fixes that in the second example.

Your notes 2 and 3 on lines 155 and 156 no longer hold for our text as it stands, because line 114 now rejects and line 117 clears the count on an accept.

I propose ten rules for our language.
1. A program runs top to bottom, one action per line. A line indented under a tag belongs to it, and a block ends where the indentation returns.
2. The first word of a tag says what it is, from a short fixed list: define, load, set, if, else, for each, repeat, run, start, return, finish. Any other first word is an action in free words.
3. Names match without regard to capitals, spaces and underscores. One thing has one name, defined or loaded above its first use.
4. We write a value to fill in with braces, as in `{task}`, and the top of the program says where each one comes from. Angle brackets are only for tags, and we write a comparison inside a tag in words.
5. A list is names separated by commas or one per line under its tag, and a map is lines of `key: value`.
6. A value we keep between runs names its file, and every change to it says "save".
7. A condition is one `<if>` with one question that has a yes or no answer, followed by `<else>` where the other case matters. We write two cases meant as either/or as if and else if.
8. Every line names who acts and about whom: the hook, the reviewer, or the agent that wrote the message. We never use the word "you".
9. A loop is `<for each item in list>` or `<repeat at most N times until ...>`. It always carries its number and a line for what happens when the number is reached.
10. A process states what it takes and what it returns. Only a hook ends, and every path through it ends in exactly one of accept, reject or replace with the fixed text, and we define each of those once.

I think we can leave these things free: the wording inside an action, capitals, closing tags, spaces or underscores in names, yes and no or true and false, the order of the definitions among themselves, and the style a program borrows from another language.

I changed no file. I also read `/home/visiond/projects/claude/harness/hooks/report-review.py`, because I wanted to see how our program fills these gaps today.
