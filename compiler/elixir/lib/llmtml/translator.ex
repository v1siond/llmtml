defmodule Llmtml.Translator do
  @moduledoc """
  Translates one file into the text of an instruction file.

  A step is a map with its text, the notes under it, the steps under it, whether it is a condition and whether its
  text keeps a small letter at the beginning. A function that reads statements gives back the scope too, because a line can add names for the lines after it.
  """
  alias Llmtml.{Definition, Error, Markdown, Names, Node, Reader, Scope, Source, Wording}

  @else_word Node.any_case("else")
  @and_word Node.any_case("and")
  @add_to Node.any_case("add to")
  @proposed Node.any_case("for each|repeat|return|takes")
  @steps_opening "Carry out these steps in order. Read the condition of a step first: when it is false, skip the step " <>
                   "and everything under it. When you can't carry out a step, stop there and report the step and the " <>
                   "reason to whoever gave you these instructions."
  @exceptions_opening "These are the only cases in which a rule above is not mandatory."

  def translate(source, names) do
    blocks = if Source.definitions?(source), do: definitions(source, names), else: program(source, names)
    Enum.join(["# #{Source.title(source)}" | blocks], "\n\n") <> "\n"
  end

  # a file of definitions

  # The text of a definition may name what its program loads, so a name the file lacks is looked up in the others.
  defp definitions(source, names) do
    others = %Scope{names: Names.all(names), only_as_written: true}

    Enum.flat_map(source.definitions, fn definition ->
      scope = Scope.enter(others, definition, names.own[source.path])
      ["## #{definition.name}", definition_text(Definition.statements?(definition), definition, scope, names)]
    end)
  end

  defp definition_text(true, definition, scope, names) do
    {steps, _scope} = steps(definition.entries, scope, names)
    Markdown.steps(steps)
  end

  defp definition_text(false, definition, scope, names),
    do:
      definition.entries
      |> Reader.lines_of_text()
      |> definition_lines(definition, scope, names)
      |> Markdown.text()

  # A value of one line can be a command or a path, so only a name in brackets counts in it.
  defp definition_lines([first | others], definition, scope, names) do
    is_text = Definition.value?(definition) and Definition.list_items(definition) == []
    text_lines([first], scope, names, value: is_text) ++ text_lines(others, scope, names)
  end

  # Each entry with its names replaced, followed by its notes.
  defp text_lines(entries, scope, names, options \\ []) do
    Enum.flat_map(entries, fn entry ->
      {line, notes} = text_line(entry, scope, names, options)
      [line | notes]
    end)
  end

  defp text_line(entry, scope, names, options \\ []) do
    {text, notes} = Wording.phrase(entry.text, entry.node, scope, names, [], options)
    {items, notes} = Wording.items(entry, scope, names, notes)
    {%{text: text, items: items}, notes}
  end

  # a program

  defp program(source, names) do
    scope = %Scope{names: Names.defined(source), inside: [source], outer: %Scope{names: Names.inherited(names, source)}}

    {blocks, _scope} =
      source.nodes
      |> Enum.chunk_by(&(Node.content(&1) && &1.line))
      |> Enum.flat_map_reduce(scope, fn [first | _] = nodes, scope ->
        section(Node.content(first), nodes, source, scope, names)
      end)

    blocks
  end

  defp section(nil, nodes, source, scope, names) do
    check_outside_process(source, nodes)
    steps_section(nodes, scope, names)
  end

  defp section(:process, [node], _source, scope, names), do: steps_section(node.children, scope, names)

  defp section(kind, [node], source, scope, names) do
    if kind in [:rule, :exception] and Source.process?(source),
      do: raise(Error, {node, "<#{node.text}> belongs to a rule, and a process writes its rules under <Process Rules>"})

    if kind == :exception and Source.content(source, :rule) == [],
      do: raise(Error, {node, "<#{node.text}> belongs to a rule, and this file has no <rule>"})

    {content(kind, Reader.content_lines(node), node, scope, names), scope}
  end

  defp check_outside_process(source, nodes) do
    outside = Enum.find(nodes, &(Source.process?(source) and Node.keyword(&1) not in ["define", "load"]))
    if outside, do: raise(Error, {outside, "in a process file every statement is written under <process>"})
  end

  defp content(:name, _entries, _node, _scope, _names), do: []

  defp content(:description, entries, _node, scope, names),
    do: [entries |> text_lines(scope, names) |> Markdown.text()]

  defp content(:rules, entries, _node, scope, names), do: ["## Rules", rule_list(entries, scope, names)]

  defp content(:exception, entries, _node, scope, names),
    do: ["## Exceptions", @exceptions_opening, rule_list(entries, scope, names)]

  defp content(:rule, entries, node, scope, names) do
    opening = rule_opening(Scope.find(scope, "rule"), node, scope, names)
    ["## Rules" | opening] ++ [rule_list(entries, scope, names)]
  end

  defp rule_opening(nil, _node, _scope, _names), do: ["Follow every rule below at all times."]

  defp rule_opening(_meaning, node, scope, names) do
    {text, notes} = Wording.phrase("Each of these is <rule>", node, scope, names, [])
    if notes == [], do: [Markdown.ended(text)], else: [Markdown.ended(text), Markdown.list(notes)]
  end

  defp rule_list(entries, scope, names) do
    entries |> Enum.map(&text_line(&1, scope, names)) |> Markdown.list_with_notes()
  end

  defp steps_section(nodes, scope, names) do
    {steps, scope} = nodes |> Reader.statements() |> steps(scope, names)
    {if(steps == [], do: [], else: ["## Steps", @steps_opening, Markdown.steps(steps)]), scope}
  end

  # statements

  defp steps(entries, scope, names) do
    {steps, {scope, _after_if}} =
      Enum.flat_map_reduce(entries, {scope, false}, fn entry, {scope, after_if} ->
        line(Node.keyword(entry.node), entry, scope, after_if, names)
      end)

    {steps, scope}
  end

  defp line("define", _entry, scope, after_if, _names), do: {[], {scope, after_if}}

  defp line("load", entry, scope, after_if, names) do
    case Names.loaded_at(names, entry.node) do
      nil -> statement_line(nil, entry, scope, names)
      {loads, brought} -> {[], {Scope.load(scope, loads, brought), after_if}}
    end
  end

  defp line(_keyword, entry, scope, after_if, names) do
    other = Regex.run(~r/^#{@else_word}(?![\p{L}\p{N}_-]) *(.*)$/u, entry.text, capture: :all_but_first)

    if other && entry.node.type not in [:plain, :set] && not after_if,
      do: raise(Error, {entry.node, "else has no if above it"})

    statement_line(other && entry.node.type not in [:plain, :set] && hd(other), entry, scope, names)
  end

  defp statement_line(otherwise, entry, scope, names) do
    {steps, scope} = statement(entry, otherwise || nil, scope, names)
    {_head, condition} = Reader.split_condition(otherwise || entry.text)
    {steps, {scope, entry.node.type not in [:plain, :set] and condition != ""}}
  end

  defp statement(%{node: %{type: type} = node}, _otherwise, scope, names) when type in [:plain, :set],
    do: assignment(Reader.assignment(node), node, scope, names)

  defp statement(%{node: node} = entry, otherwise, scope, names) do
    check_statement(node)
    {head, condition} = Reader.split_condition(otherwise || entry.text)
    if head == "", do: check_no_list(entry)
    {opening, notes} = opening(condition, otherwise != nil, node, scope, names)
    {steps, scope} = if head == "", do: {[], scope}, else: head(head, entry, scope, names)
    {block, scope} = entry.children |> Reader.statements() |> steps(scope, names)

    if steps == [] and (block == [] or opening == "") do
      raise Error, {node, "nothing is carried out here, write the instruction before if or under the tag"}
    end

    {with_opening(opening, notes, steps, block), scope}
  end

  # Names that are carried out and a condition have no place for a list, so it would be lost.
  defp check_no_list(entry) do
    if entry.items != [],
      do: raise(Error, {entry.node, "a list goes with an instruction in words, and this line has none"})
  end

  defp check_statement(node) do
    if Node.content(node),
      do: raise(Error, {node, "<#{node.text}> holds content and can't be written among statements"})

    proposed = node.type == :tag && Regex.run(~r/^(?:#{@proposed})(?![\p{L}\p{N}_-])/u, node.text)

    if proposed do
      raise Error, {node, "'#{hd(proposed)}' is only proposed in the language, so it has no translation yet"}
    end
  end

  defp opening("", is_else, _node, _scope, _names), do: {if(is_else, do: "otherwise", else: ""), []}

  defp opening(condition, is_else, node, scope, names) do
    {words, notes} = Wording.condition(condition, node, scope, names, [])
    {if(is_else, do: "otherwise, if #{words}", else: "if #{words}"), notes}
  end

  # An action can end in a condition of its own, and that one doesn't decide about the block. A step that explains its
  # names has their meaning under it, so the block comes after it.
  defp with_opening("", _notes, steps, block) do
    if List.last(steps).condition or List.last(steps).explains,
      do: steps ++ block,
      else: List.update_at(steps, -1, &%{&1 | steps: &1.steps ++ block})
  end

  defp with_opening(opening, notes, steps, block),
    do: [%{step(opening, notes, steps ++ block) | condition: true}]

  defp step(text, notes \\ [], steps \\ []),
    do: %{text: text, notes: notes, steps: steps, condition: false, as_written: false, explains: false}

  # The part of a line before its condition: a list that grows, loaded names, or an instruction in words.
  defp head(head, %{node: node} = entry, scope, names) do
    add = node.type == :tag && Regex.run(~r/^#{@add_to} +(\p{L}[\p{L}\p{N}_ -]*?) *: *(.+)$/u, head)
    said = Reader.without_stop(head)
    parts = parts(said)
    meanings = Enum.map(parts, &Scope.find(scope, &1))
    head_form(add || nil, node.type, parts, meanings, {head, said, entry, scope, names})
  end

  defp between_parts, do: ~r/ *, *(?:#{@and_word} +)?| +#{@and_word} +/

  defp parts(head), do: String.split(head, between_parts())

  defp head_form([_, list, item], _type, _parts, _meanings, {_head, _said, entry, scope, names}),
    do: {[add_to(Wording.known(list, entry.node, scope), list, item, entry.node, scope, names)], scope}

  defp head_form(nil, type, parts, meanings, {head, said, entry, scope, names} = context) do
    is_word = &(match?({:variable, _}, &1) or (type == :dash and Scope.own?(scope, &1)))
    can_run = Enum.all?(meanings, &(&1 != nil and not is_word.(&1)))
    if can_run, do: check_no_list(entry)
    only_words = Enum.all?(parts, &(&1 =~ ~r/^[\p{L}\p{N}_-]+$/u))

    cond do
      can_run -> carry_out_all(parts, entry.node, scope, names)
      type == :tag and only_words -> refuse(parts, context)
      type == :tag -> begins_with_names(leading_names(parts, said, scope), context)
      true -> {[in_words(head, entry, scope, names)], scope}
    end
  end

  defp begins_with_names([], {head, _said, entry, scope, names}), do: {[in_words(head, entry, scope, names)], scope}

  defp begins_with_names(leading, {_head, said, entry, scope, names}) do
    if one_by_one?(leading),
      do: Enum.flat_map_reduce(leading, scope, &run_alone(&1, entry.node, &2, names)),
      else: sentence("", leading, said, entry.node, scope, names)
  end

  # `<reject and close_shop before noon>` has a name in front of each part. In `<reject and call the cook>` only the
  # whole line begins with one.
  defp leading_names(parts, head, scope) do
    each = Enum.map(parts, &leading_name(&1, scope))
    if Enum.all?(each), do: each, else: head |> leading_name(scope) |> List.wrap()
  end

  # The longest name that a text begins with, its meaning and the rest of the text, when the name is something to carry
  # out. A name ends where its letters end.
  defp leading_name(text, scope) do
    name =
      ~r/(?<=[\p{L}\p{N}_-])(?![\p{L}\p{N}_\/-]|\.[\p{L}\p{N}_])/u
      |> Regex.scan(text, return: :index)
      |> Enum.reverse()
      |> Enum.map(fn [{length, 0}] -> binary_part(text, 0, length) end)
      |> Enum.find(&Scope.find(scope, &1))

    meaning = name && Scope.find(scope, name)
    if carried_out?(meaning), do: {meaning, name, String.replace_prefix(text, name, "")}
  end

  defp carried_out?(%Source{}), do: true

  defp carried_out?(%Definition{} = definition),
    do: not Definition.value?(definition) and not Wording.concept?(definition)

  defp carried_out?(_meaning), do: false

  # Processes with their words, as in `<check_stock for the bar>`, and names with nothing but a stop after them.
  defp one_by_one?(leading),
    do: Enum.all?(leading, &match?({%Source{}, _, _}, &1)) or Enum.all?(leading, &bare?(elem(&1, 2)))

  defp bare?(words), do: words =~ ~r/^\.*[ ,:;!?]*$/

  defp run_alone({%Source{} = process, _name, words}, node, scope, names) do
    {text, notes} = if bare?(words), do: {"", []}, else: Wording.phrase(words, node, scope, names, [], ends: false)
    {[step], scope} = carry_out(process, node, scope, names)
    title = "carry out #{Source.title(process)}"
    {text, more} = with_description(title <> text, String.replace_prefix(step.text, title, ""))
    {[%{step | text: text, notes: notes ++ more ++ step.notes}], scope}
  end

  defp run_alone({definition, _name, _words}, node, scope, names), do: carry_out(definition, node, scope, names)

  # The description of a process follows its name as a sentence. After a path that ends in dots or a slash it is a
  # note, because one more dot would make another path.
  defp with_description(opening, ". " <> description = rest) do
    if Node.path_at_end?(opening),
      do: {opening, [%{text: "Note: #{description}", items: []}]},
      else: {opening <> rest, []}
  end

  defp with_description(opening, ""), do: {opening, []}

  # `<reject the late order>` keeps its sentence, and what its names mean comes after it. Nothing in the words says if a
  # name is an action or a thing, and this way it reads right for both.
  defp sentence(opening, leading, head, node, scope, names) do
    joints = if length(leading) > 1, do: between_parts() |> Regex.scan(head) |> List.flatten(), else: []

    {text, notes, meanings, scope} =
      leading
      |> Enum.zip(joints ++ [""])
      |> Enum.reduce({opening, [], [], scope}, fn {{_meaning, name, words} = one, joint},
                                                  {text, notes, meanings, scope} ->
        {said, notes} = Wording.phrase(words, node, scope, names, notes, ends: false)
        is_known = List.keymember?(meanings, elem(one, 0), 0)
        {meanings, scope} = if is_known, do: {meanings, scope}, else: add_meaning(meanings, one, node, scope, names)
        {text <> spaced(name) <> said <> joint, notes, meanings, scope}
      end)

    clauses = Enum.map(meanings, fn {_meaning, name, steps} -> clause(spaced(name), steps) end)
    text = text |> String.replace(~r/[ ,:;]+$/, "") |> Reader.without_stop()
    {[%{explained(text, notes, clauses, together?(clauses)) | explains: true}], scope}
  end

  defp add_meaning(meanings, {meaning, name, _words}, node, scope, names) do
    {steps, scope} = carry_out(meaning, node, scope, names)
    {meanings ++ [{meaning, name, steps}], scope}
  end

  defp spaced(name), do: String.replace(name, "_", " ")

  # What a name means goes in the same line when it is one instruction, and under the line when it has more.
  defp clause(name, [%{condition: false, steps: []} = only] = steps) do
    if String.ends_with?(only.text, ":"),
      do: step("#{name} means this:", [], steps),
      else: step("#{name} means: #{only.text}", only.notes)
  end

  defp clause(name, steps), do: step("#{name} means this:", [], steps)

  defp together?(clauses), do: Enum.all?(clauses, &(&1.steps == [] and not (&1.text =~ ~r/#{Node.sentence_end()} /)))

  defp explained(text, notes, [only], _together),
    do: step("#{text}, where #{only.text}", notes ++ only.notes, only.steps)

  defp explained(text, notes, clauses, true) do
    {first, [last]} = clauses |> Enum.map(&Node.without_full_stop(&1.text)) |> Enum.split(-1)
    step("#{text}, where #{Enum.join(first, ", ")}, and #{last}", notes ++ Enum.flat_map(clauses, & &1.notes))
  end

  defp explained(text, notes, clauses, false), do: step("#{text}, where:", notes, clauses)

  defp refuse(parts, {head, _said, entry, scope, _names}) do
    Enum.each(parts, &Wording.known(&1, entry.node, scope))
    raise Error, {entry.node, "#{head} holds a variable, and a variable can't be carried out"}
  end

  defp in_words(head, entry, scope, names) do
    {text, notes} = Wording.phrase(head, entry.node, scope, names, [])
    {items, notes} = Wording.items(entry, scope, names, notes)
    step = step(text, Enum.map(items, &%{text: &1, items: []}) ++ notes)
    %{step | as_written: Wording.begins_with_value?(head, scope)}
  end

  defp add_to({:variable, name}, _written, item, node, scope, names) do
    {text, notes} = Wording.phrase(item, node, scope, names, [], ends: false)
    step("add #{text} to #{name}", notes)
  end

  defp add_to(_definition, written, _item, node, _scope, _names) do
    raise Error,
          {node,
           "#{written} is a definition and can't grow, copy it into a list of the program first: my_list = #{written}"}
  end

  defp carry_out_all(parts, node, scope, names) do
    parts
    |> Enum.map(&Wording.known(&1, node, scope))
    |> Enum.flat_map_reduce(scope, &carry_out(&1, node, &2, names))
  end

  # What a name says when a line carries it out, and the scope with the values it sets.
  defp carry_out(meaning, node, scope, names) do
    if Scope.inside?(scope, meaning), do: raise(Error, {node, "#{node.text} carries itself out without end"})
    run(meaning, node, scope, names)
  end

  defp run(%Source{} = process, _node, scope, names), do: process_step(process, scope, names)

  defp run(definition, node, scope, names) do
    if Definition.value?(definition),
      do: {value_step(definition, node, scope, names), scope},
      else: action_steps(definition, scope, names)
  end

  defp action_steps(definition, scope, names) do
    {steps, inner} = steps(definition.entries, Scope.enter(scope, definition, names.own[definition.node.path]), names)
    {note_kind(steps, definition, scope, names), Scope.leave(scope, inner)}
  end

  # The kind of an action goes under its first step. An action of one sentence is named by its text.
  defp note_kind([], _definition, _scope, _names), do: []

  defp note_kind([first | others], definition, scope, names) do
    is_sentence = others == [] and first.steps == [] and not (first.text =~ ~r/\. |:$/)
    text = if is_sentence, do: Node.without_full_stop(first.text), else: spaced(definition.name)
    [%{first | notes: Wording.note_kind(definition, text, scope, names, first.notes)} | others]
  end

  defp value_step(definition, node, scope, names) do
    {text, notes} = Wording.meaning(definition, node, scope, names, [], true)
    [%{step(text, notes) | as_written: true}]
  end

  # One step that holds the description, the rules and the steps of the process.
  defp process_step(process, scope, names) do
    inner = Scope.enter(scope, process, Names.defined(process))

    {step, inner} =
      Enum.reduce(process.nodes, {step("carry out #{Source.title(process)}"), inner}, fn node, {step, scope} ->
        add_part(Node.content(node), node, process, step, scope, names)
      end)

    {[step], Scope.leave(scope, inner)}
  end

  defp add_part(nil, node, process, step, scope, names) do
    check_outside_process(process, [node])
    {_steps, scope} = [node] |> Reader.statements() |> steps(scope, names)
    {step, scope}
  end

  defp add_part(:process, node, _process, step, scope, names) do
    {steps, scope} = node.children |> Reader.statements() |> steps(scope, names)
    {%{step | steps: step.steps ++ steps}, scope}
  end

  defp add_part(:description, node, _process, step, scope, names) do
    lines = Enum.map(Reader.content_lines(node), &text_line(&1, scope, names))
    text = Enum.map_join([%{text: step.text} | Enum.map(lines, &elem(&1, 0))], " ", &Markdown.ended(&1.text))
    notes = Enum.flat_map(lines, fn {line, notes} -> Enum.map(line.items, &%{text: &1, items: []}) ++ notes end)
    {%{step | text: text, notes: step.notes ++ notes}, scope}
  end

  defp add_part(:rules, node, _process, step, scope, names) do
    rules =
      Enum.flat_map(Reader.content_lines(node), fn entry ->
        {line, notes} = text_line(entry, scope, names)
        [%{line | text: "Rule: #{line.text}"} | notes]
      end)

    {%{step | notes: step.notes ++ rules}, scope}
  end

  defp add_part(_name, _node, _process, step, scope, _names), do: {step, scope}

  # values

  defp assignment(nil, node, _scope, _names),
    do:
      raise(
        Error,
        {node, "an instruction written out as text begins with a dash, and a line that continues it goes further in"}
      )

  defp assignment({_name, ""}, node, _scope, _names),
    do: raise(Error, {node, "a map is only proposed in the language, so it has no translation yet"})

  defp assignment({name, _value}, %{children: [under | _]} = node, _scope, _names) do
    Reader.check_name(name, node)
    raise Error, {under, "nothing can be written under a line that sets a value"}
  end

  defp assignment({name, value}, node, scope, names) do
    Reader.check_name(name, node)
    [_, instruction] = Regex.run(~r/^<(.*)>$/, value) || [nil, nil]
    found = Scope.find(scope, String.trim(instruction || value, " "))
    meaning = if instruction || not Scope.own?(scope, found), do: found
    items = value_items(meaning, value)
    form = value_form(items, meaning, instruction)

    {steps, scope} = set(form, name, items || String.trim(instruction || value, " "), meaning, {node, scope, names})
    {steps, Scope.set(scope, name)}
  end

  defp value_items(%Definition{} = definition, _value) do
    items = Definition.list_items(definition)
    if items != [], do: items
  end

  defp value_items(_meaning, value) do
    with [_, items] <- Regex.run(~r/^\[(.*)\]$/, value) do
      items |> String.split(",") |> Enum.map(&String.trim(&1, " ")) |> Enum.reject(&(&1 == ""))
    end
  end

  defp value_form([], _meaning, _instruction), do: :empty_list
  defp value_form([_ | _], _meaning, _instruction), do: :list
  defp value_form(nil, %Source{}, _instruction), do: :result

  defp value_form(nil, %Definition{} = definition, instruction),
    do: definition_form(Definition.value?(definition), Wording.concept?(definition), instruction)

  defp value_form(nil, nil, instruction) when instruction != nil, do: :instruction
  defp value_form(nil, _meaning, nil), do: :plain
  defp value_form(nil, _meaning, _instruction), do: :name

  defp definition_form(true, _is_concept, instruction), do: value_form(nil, :value, instruction)
  defp definition_form(false, true, _instruction), do: :concept
  defp definition_form(false, false, _instruction), do: :result

  defp set(:concept, name, _value, definition, {node, scope, names}) do
    {text, notes} = Wording.concept(definition, node, scope, names)
    {[step("set #{name} to #{text}", notes)], scope}
  end

  defp set(:result, name, _value, meaning, {node, scope, names}) do
    {steps, scope} = carry_out(meaning, node, scope, names)
    {[result_step(name, steps)], scope}
  end

  # An instruction that begins with a name is read the same as a tag.
  defp set(:instruction, name, text, _meaning, {_node, scope, _names} = context) do
    said = Reader.without_stop(text)

    case said |> parts() |> leading_names(said, scope) do
      [] ->
        {[set_to("set #{name} to the result of this: ", text, context)], scope}

      leading ->
        named_value(one_by_one?(leading), name, leading, said, context)
    end
  end

  # A copied list is read with the names of its own file.
  defp set(:list, name, _items, %Definition{} = definition, {node, scope, names}) do
    {items, notes} = Wording.value(definition, node, scope, names, [])
    {[list_step(name, items, notes)], scope}
  end

  defp set(form, name, value, _meaning, {_node, scope, _names} = context),
    do: {[set(form, name, value, context)], scope}

  defp set(:empty_list, name, _items, _context), do: step("make an empty list named #{name}")

  defp set(:list, name, items, {node, scope, names}) do
    {items, notes} = Enum.map_reduce(items, [], &Wording.phrase(&1, node, scope, names, &2, ends: false))
    list_step(name, items, notes)
  end

  defp set(:plain, name, text, context), do: set_to("set #{name} to ", text, context)
  defp set(:name, name, text, context), do: set_to("set #{name} to ", "<#{text}>", context)

  defp named_value(true, name, leading, _said, {node, scope, names}) do
    {steps, scope} = Enum.flat_map_reduce(leading, scope, &run_alone(&1, node, &2, names))
    {[result_step(name, steps)], scope}
  end

  defp named_value(false, name, leading, said, {node, scope, names}),
    do: sentence("set #{name} to the result of this: ", leading, said, node, scope, names)

  defp result_step(name, steps), do: step("set #{name} to the result of this:", [], steps)

  defp list_step(name, items, notes) do
    step("make a list named #{name} with: #{Enum.join(items, ", ")}", notes)
  end

  defp set_to(opening, text, {node, scope, names}) do
    {text, notes} = Wording.phrase(text, node, scope, names, [])
    step(opening <> text, notes)
  end
end
