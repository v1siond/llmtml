# The llmtml compiler

The compiler reads a folder of llmtml and writes a folder of ordinary instruction files. Every name is replaced by what it means, so an agent can follow a file without knowing llmtml. When we run it again on the same folder, we get the same bytes.

Elixir is the reference. We decide every rule of the language there first. A compiler in another language lives in its own folder beside it, follows the same rules and passes the same cases.

## How to call it

You need Elixir 1.15 or later. Nothing else has to be installed. Go into `compiler/elixir` and give the command the folder that holds your programs and the folder it should write to:

```
mix llmtml.compile ../../programs ../../instructions
```

It prints how many files it wrote. The output has the folders and the file names of the source. We chose the extension `.md`, because our concepts and actions are already written that way.

Every `.llmtml` file gets a file. A `.md` file gets one when its first line is a definition or a load statement. Any other `.md` file is documentation, so the compiler leaves it out and prints its name.

When a program has a mistake, the compiler prints the file, the line and the reason. It writes nothing and ends with exit code 1.

We never delete a file. If you removed or renamed a program, start from an empty output folder.

### Folders that the trigger names

A path can begin with a name that the trigger gives, such as `shared_folder_path`. The compiler reads that one as the folder `shared`, and any other name that ends in `_folder_path` the same way. For the rest you say which folder it is:

```
mix llmtml.compile ../../programs ../../instructions --path common=shared
```

If a file isn't in that folder, the compiler looks for it from the source folder. That way `shared_folder_path/processes` finds `shared/processes` when it exists, and `processes` when it doesn't. A path can have `./` and `../` in it, but it can't leave the source folder.

## An example

The folder `compiler/cases/example` has a small example about a bookshop. It has what we write in `source` and what we get in `expected`. The one here is even shorter.

We have two files with definitions. This is `shared/concepts.md`:

```
<define late_order>
  - an order that arrived after closing time
```

And this is `shared/actions.md`:

```
<define reject>
  - the order goes back to the waiter. Tell the waiter the reason.
```

The program `hooks/check_order.llmtml` uses both:

```
<Hook Name>
  - Check Order
<hook description>
  - Runs before an order is sent to the kitchen
<load late_order from shared/concepts.md>
<load reject from shared/actions.md>
<reject if this is a late_order>
- send the order to the kitchen
```

The compiler writes `hooks/check_order.md`. After the title, the description and a sentence that says how to follow the steps, it holds this:

```
1. If this is an order that arrived after closing time: the order goes back to the waiter. Tell the waiter the reason.
2. Send the order to the kitchen.
```

## What each part becomes

| In llmtml | In the instruction file |
|---|---|
| the name of a hook, a process or a rule | the title |
| its description | the text under the title |
| `<Process Rules>` and `<rule>` | a list under Rules |
| `<exception>` | a list under Exceptions |
| the statements | numbered steps, in the same order |
| `if`, `else if` and `else` | "If ...:" and "Otherwise:" in front of what they decide |
| a named action | its text, as one step or more |
| a loaded process | one step that holds the rules and the steps of the process |
| `<define name>` inside a program | its text, in every place where the name is used |
| a file of definitions | one section for each name |
| `name = value` | a step that sets the value, and `<name>` becomes "the value of name" from there on |
| `{name}` | the same text, because the trigger fills it in |
| a comment | nothing |

When a name is loaded as a thing of a kind, the text of the kind goes under the line as a note. The file that holds the line decides first. When it defines the thing or loads it, the note is there only if it loads it with its kind. When it does neither, the file that uses the line decides in the same way, and so on up to the program. A program also uses the load statements of its processes in this way.

Some meanings are too long for the middle of a sentence. Then we put the first sentence in place of the name, and the rest goes under the line as a note. We repeat the note every time, because an earlier one can sit under a condition that was false.

We fit the articles to the sentence, so "every late_order" becomes "every order that arrived after closing time", and "the <chairs>" becomes "the value of chairs". The rest of the grammar comes from your definition. If you use a name as a noun, write its definition as a noun.

## Cases the language leaves open

The pages of the language don't say what happens in these cases, so we had to choose. If you want a different answer, we change it in Elixir first.

### Where a name holds

1. A program and its processes share their names. A process runs inside the program that loads it. It knows what the program loaded, and the program knows what the process loaded, from the line that loads the process. The example in `framework.md` needs both. If two programs give a process two meanings for the same name, using that name is an error. A process that a program loads knows its loaded names in all of its lines, also in the rules above its load statements. When no program loads it, it knows them only below those statements.
2. A definition inside a program holds in the whole file, also above its own line. `declarations.md` wants it above the first use, but the example in `actions.md` writes it below. A loaded name holds only from its load statement on, because `reading.md` says so.
3. A definition can use the names of its own file even when the program didn't load them. Otherwise a word would stay in the text and nobody would explain it.
4. A definition or a process can use its own name as an ordinary word. Inside the process `count_plates`, "count plates if one is missing" stays as it is. In a tag the name still means the process, so `<count_plates>` inside itself is an error. Two definitions that need each other are an error.
5. A name has one meaning in a file. If you load a second one, you get an error.
6. In a file of definitions, a name in brackets or with an underscore that the file doesn't have is looked up in the other files of definitions.
7. A value holds from its line on, for as long as the agent uses the program. `variables.md` says so, and it doesn't matter if the line is inside a block. For us a process or an action that the program carries out is part of the program, so the values it sets hold afterwards too. When we translate a process alone we can't see the order. So it knows every value of the programs that load it, and of the files those programs load from. A file of definitions knows every value of the folder, but only in brackets or with an underscore.
   When a value and a loaded name are the same word, the last line wins. After `soup = cold`, soup is the value, and after a later `<load soup from shared/food.md>` it has the meaning of the file again. It's the same when a process that we load brings the name. The value also counts inside the actions and processes that come after it, even when their own file defines that name. A file that is translated alone uses the definition, because it can't see which line comes last.

### What counts as a name

8. A placeholder is a name only in brackets or with an underscore. When `path` is defined as `{path}`, we replace `<path>` and leave the word "path" alone. Any other meaning is replaced wherever its name is written, and that includes lists and numbers. A definition of one line without a dash can be a command or a path when it isn't a list. So in its text we only replace a name in brackets, and we copy the rest letter by letter, with its dots, its commas and its small first letter. Two more things can change. When a definition with a dash begins with this name and opens a sentence, the first letter can get a capital. The marks at its end can also be left out, in two places. When the command closes a tag or a value that we explain, as in `<run_tool <clean>>`, we leave out a `;`, `:`, `,` or `!`, a full stop after a word and three dots after a word. When a definition with a dash ends in the command and more text follows that definition, we leave out the full stop or the three dots. When you write the name of the command itself in a line with a dash, all of them stay. In backticks they always stay. With a dash the definition is a sentence. It can get a capital, and the names in it are replaced, so write a command without a dash or in backticks. In a list we replace the names in every item, also without brackets, but not in the backticks of an item.
9. A name can't begin with a keyword and a space, so `if late = 3` is an error. `load_attempts` is one word, and `actions.md` uses it, so an underscore after the keyword is fine.
10. We only notice an unknown name when it looks like one. That is a word in brackets, a word with an underscore, a tag made of single words such as `<reject and close_order>`, or one word that is a whole condition, such as `if vegetarian`. `exist` and `exists` are allowed there, because `names.md` writes `if exist`. A tag with several plain words, such as `<ask the guest: why?>`, is an instruction, so a typing mistake inside it goes through. The same goes for a whole value in brackets. In `kept = <rejct>` we notice a wrong name only when it has an underscore.
11. A word in backticks or inside a path is a name only when it is in brackets. Only `/` makes a path here, and `accept/reject` is no path, because each side is a name. A name in brackets is replaced inside a path. Inside backticks it is replaced only in a command or a path that we define without a dash, on one line or more, and not in the items of a list. Everywhere else the text in backticks stays as it is.
12. `<load x from y>` is an instruction when y is a word of the program, for example a list of things to load. When y looks like a path, it has to exist.

### Conditions

13. An `if` in a value stays where it is. `tries = <load the file, create it with 0 if it doesn't exist>` always loads the file. That's what the example in `variables.md` means. When the instruction of a value begins with a name, we read it the same as a tag, and number 18 says how. When the value is only the name of a definition or a process, we write "Set kept to the result of this:" with the meaning under it. A meaning that begins with "a", "an" or "true when" is a concept for us, so there we write its text as the value. A path, a command or a number without a dash is the value too, and a list becomes "Make a list named kept with:" and its items. The name of a variable stays as it is, and in brackets it becomes "the value of attempts". A placeholder in brackets becomes its text, such as `{path}`.
14. An `if` inside straight double quotes or backticks begins no condition. Single quotes don't count, because an apostrophe looks the same. The same goes for an `if` in a rule or a description, because we read those and never carry them out. A comma before the `if` and a full stop after the condition are left out.
15. An action can have a condition and a block. When the condition is true, the agent does the action and then the block. When it is false, it does neither. If the action has no condition on its line, the block always happens, also when the last line of the action has a condition. An `else` needs its `if` in the same block, so it can't answer an `if` that is inside an action. We read `else` only at the beginning of a tag or of a line with a dash. Further in, it is an ordinary word, as in "ask somebody else". `keywords.md` lists it as a keyword in any place, and we differ from it here.
16. A name can be the whole condition. `if late_order` becomes "If this is an order that arrived after closing time". When the meaning begins with "true when", we use what comes after those words. "true if" counts the same as "true when" everywhere.
17. A meaning can have its own "and" or "or". Inside a condition we put brackets around it, because without them the condition could be read another way. When `busy` is "true when there are ten orders or the cook is alone", `if busy and waiting` becomes "If (there are ten orders or the cook is alone) and a guest is at the door". A word such as "no" or "every" in front of the name stays outside the brackets. When "not" comes before a name that is true or false and the condition goes on, the brackets go around that part: `if not waiting and busy` begins with "If (it is not true that a guest is at the door) and".

### Definitions and processes in a line

18. A tag can begin with a name and go on with other words. The words don't tell us if the name is a concept or an action, because "guests who come every week" and "send it back to the waiter" look the same to a program. So the sentence stays as you wrote it, and the meaning comes after it. `<reject the late order>` becomes "Reject the late order, where reject means: send it back to the waiter." When the meaning has several steps, they go under the line, and what you write under the tag comes after them. When every part of the tag begins with such a name, we explain each one. When a part begins with other words, we explain only the name that opens the tag, and the meaning of any other name goes in its place. A meaning that begins with "a", "an" or "true when" is a concept for us, so its text takes the place of the name. When `cook` is "a person who prepares orders", `<cook brings the plates>` becomes "A person who prepares orders brings the plates." A path, a command, a list or a number without a dash takes the place of the name too. A tag that holds only names, such as `<reject and close_shop>`, carries them out one after the other.
19. A definition with a tag, with a block under a condition or with a value has steps of its own, also when they are further in, under one of its lines. You use it in a tag that begins with its name, or as the whole value of a variable. In the middle of a sentence it is an error. `price = cost and tip` is a value only when the definition also has a line with a dash or a tag. If it's the only thing there, it is text.
20. A process is found by its file name, and by its `<Process Name>` when no file has that name. In `<check_stock for the bar>` the process is carried out and the words go with it. In the middle of a sentence we write its title and its file. A process writes its rules under `<Process Rules>`, so `<rule>` and `<exception>` are errors there. An `<exception>` belongs to the `<rule>` of its own file, so it is an error in a file without one. A rule file that doesn't load `rule` begins its rules with our own sentence.
21. A definition without a dash is a list when it is in square brackets, or when a space follows each of its commas. So `mint, sage` is a list and `report --columns=name,price` is a command. When a definition of one line has backticks in it, we read it as a command, also in square brackets. To define a list of commands, write one item on each line, between `[` and `]`.
22. A list that comes from a definition can't grow, because every program shares it. Write `mine = toppings` first, and add to `mine`. The copy reads its items with the names of the file that defines the list. When a value has more lines or a text over its list, those go under the step as notes.

### Lines with no place

23. Nothing can be written under a load statement or under a line that sets a value. A value can't be written under a line with a dash either, because it would become part of that sentence. Write it in the column of the dash. We notice it only when the name is one word. `my total = 3` under such a line becomes part of the sentence. Under a tag that holds text, such as a name or a rule, the first line begins with a dash. A list holds only plain lines, and so does a line that continues another one. A list needs an instruction in words above it. Under a condition or a name that is carried out, it is an error. We report anything else there too, because it would disappear.
24. A list can begin right under its line, without going further in. It belongs to the line with a dash that begins in the same column.
25. The proposed constructs are errors for now: `for each`, `repeat`, `return`, `takes` and the map. Their syntax can still change.

## Letters and spaces

All our compilers have to read a file the same way, so we fixed this too. For us a letter or a digit is what Unicode calls one, so `crème_brûlée` is a name. Capitals make no difference when each letter is the other's own pair, so `CRÈME` is the same name as `crème`. `STRASSE` isn't the same as `straße`, because the capital of ß is two letters, and İ has no pair either. Inside a line only the space separates words. A tab moves to the next fourth column. A line can end the Unix way or the Windows way.

A dot after a space, a slash of either kind or another dot belongs to a path or a command, as in `../..` and `git add .`. Two dots at the end do too, as in `git diff main..`. We never take them for the end of a sentence, and we write no full stop after them, and none after a path that ends in a slash. Three or more dots right after a word, as in `wait...`, end a sentence for us, and we leave them out when the sentence goes on. So write `git diff main...` in backticks. Without a dash it can still lose them, and number 8 says where. When a process has a description and the words of its tag end in one of these paths, the description goes under the line as a note. Any other dot at the end of a text is a full stop. We leave it out when the sentence goes on after it, also when the text is a command with a dash.

Each language brings its own list of the letters that exist. A letter that Unicode added in the last years can be new for one compiler and known for another. Then a name with that letter can come out different.

## How the Elixir compiler works

We split the work in three stages. Each one stops the run when it finds mistakes. First `Folder` and `Reader` read every file into lines and definitions. Then `Names` looks up every load statement. At the end `Translator` writes each file: it asks `Scope` what a name means in that line, `Wording` puts the meaning in the sentence and `Markdown` writes the lists.

The syntax highlight in `vscode/` reads one line at a time and doesn't know what a block or a name is, so we couldn't build on it. We kept its rule for `<` and `>`: with a space on both sides they compare two values.

## Tests

`RULES.md` lists every rule of the language with the case that shows it.

Our tests run the command on every folder in `compiler/cases`. From `compiler/elixir`:

```
mix test
```

This script runs the tests of every language that is in your checkout, and prints one line for each:

```
sh compiler/check.sh
```
