defmodule Llmtml.Wording do
  @moduledoc """
  Puts the meaning of a name in place of the name, inside a sentence or a condition.

  Every function takes the notes of the line so far and gives them back. A note is what a meaning says beyond
  the sentence that fits in the line: its text, its list, and the place of the meaning it belongs to.
  """
  alias Llmtml.{Definition, Error, Node, Reader, Scope, Source}

  @determiners Node.any_case(
                 "a|an|the|every|each|any|no|this|that|these|those|another|some|my|your|his|her|its|our|their"
               )
  @article Node.any_case("an?|the")
  @true_when Node.any_case("true (?:when|if)")
  @not_word Node.any_case("not")
  @and_or Node.any_case("and|or")
  @this_is Node.any_case("this is")
  @a Node.any_case("an?")
  @vowel Node.any_case("a|e|i|o|u")
  @letter "\\p{L}\\p{N}_"
  @groups [0, "code", "determiner", "brackets", "name", "underscored"]
  # One word that follows `if` and is no name. The page on names writes `if exist`.
  @plain_conditions ["exist", "exists"]

  @doc """
  The text with every name replaced. With `ends: false` something follows the text, so a long meaning is cut to
  its first sentence. With `value: true` only a name in brackets is a name, because the text is a command or a path.
  """
  def phrase(text, node, scope, names, notes, options \\ []) do
    context = %{
      text: text,
      node: node,
      scope: scope,
      names: names,
      ends: Keyword.get(options, :ends, true),
      pattern: pattern(scope, Keyword.get(options, :value, false))
    }

    replace_from(0, "", notes, context)
  end

  defp pattern(_scope, true), do: ~r/<(?<brackets>\p{L}[^<>]*)>/u

  defp pattern(scope, false) do
    words =
      scope
      |> Scope.plain_names()
      |> Enum.map_join(
        "|",
        &(&1 |> String.split("_") |> Enum.map_join("[ _]+", fn word -> word |> Regex.escape() |> Node.any_case() end))
      )

    name = if words == "", do: "", else: "(?<name>(?<![#{@letter}-])(?:#{words})(?![#{@letter}-]|\\.[#{@letter}]))|"

    underscored =
      "(?<underscored>(?<![#{@letter}\\/.-])\\p{L}[#{@letter}-]*_[#{@letter}-]*(?![#{@letter}\\/-]|\\.[#{@letter}]))"

    Regex.compile!(
      "(?<code>`[^`]*`)|(?:(?<![#{@letter}-])(?<determiner>#{@determiners}) +)?(?:<(?<brackets>\\p{L}[^<>]*)>|#{name}#{underscored})",
      "u"
    )
  end

  defp replace_from(position, done, notes, context) do
    found = Regex.run(context.pattern, context.text, offset: position, return: :index, capture: @groups)
    replace_match(found, position, done, notes, context)
  end

  defp replace_match(nil, position, done, notes, context), do: {done <> from(context.text, position), notes}

  defp replace_match([{start, length} | _] = found, position, done, notes, context) do
    match = match_of(found, context.text)
    done = done <> binary_part(context.text, position, start - position)
    {text, notes} = if match.code, do: {match.whole, notes}, else: replacement(match, notes, context)
    skipped = repeated_noun(text, match) + extra_stop(text, match.after)
    replace_from(start + length + skipped, done <> fitted_in(text, match, context.scope), notes, context)
  end

  defp match_of([{start, length} | groups], text) do
    [code, determiner, brackets, name, underscored] = Enum.map(groups, &part(text, &1))

    %{
      whole: binary_part(text, start, length),
      code: code,
      determiner: determiner,
      brackets: brackets,
      word: brackets || name || underscored,
      before: binary_part(text, 0, start),
      after: from(text, start + length)
    }
  end

  # The meaning with the letter and the brackets it needs in its place. A value keeps its first letter.
  defp fitted_in(text, %{whole: text}, _scope), do: text

  defp fitted_in(text, match, scope) do
    is_value = is_nil(match.determiner) and value?(Scope.find(scope, match.word))
    text = if is_value, do: text, else: sentence_case(text, match.before)
    {word, meaning} = text |> String.split_at(kept_outside(match.determiner))
    word <> in_brackets(meaning, scope)
  end

  # In "no guest who eats and pays" the brackets begin after `no`. An article is a part of the meaning.
  defp kept_outside(nil), do: 0

  defp kept_outside(determiner),
    do: if(Node.small(determiner) in ["a", "an"], do: 0, else: String.length(determiner) + 1)

  defp from(text, position), do: binary_part(text, position, byte_size(text) - position)

  defp part(_text, {_start, length}) when length <= 0, do: nil
  defp part(text, {start, length}), do: binary_part(text, start, length)

  defp replacement(%{brackets: nil} = match, notes, context) do
    if in_path?(match, context.scope), do: {match.whole, notes}, else: replace_word(match, notes, context)
  end

  defp replacement(match, notes, context),
    do: replace_name(known(match.word, context.node, context.scope), match, notes, context)

  defp replace_word(match, notes, context) do
    meaning = known(match.word, context.node, context.scope)

    if plain_word?(meaning, match.word, context.scope),
      do: {match.whole, notes},
      else: replace_name(meaning, match, notes, context)
  end

  defp replace_name({:variable, name}, match, notes, _context),
    do: {after_determiner(match.determiner, apart(match, "the value of #{name}"), false), notes}

  defp replace_name(meaning, match, notes, context) do
    ends = context.ends and match.after =~ ~r/^[ .!?]*$/
    {text, notes} = meaning(meaning, context.node, context.scope, context.names, notes, ends)
    is_value = value?(meaning)
    text = if is_value or (match.after == "" and ends), do: text, else: Node.without_full_stop(text)
    {after_determiner(match.determiner, text, is_value), notes}
  end

  defp value?(%Definition{} = definition), do: Definition.value?(definition)
  defp value?(_process), do: false

  @doc "Says whether a line opens with a value, which can be a command or a path and keeps its small letter."
  def begins_with_value?(text, scope) do
    case Regex.run(pattern(scope, false), text, return: :index, capture: @groups) do
      [{0, _length} | _] = found -> found |> match_of(text) |> put_as_value?(scope)
      _ -> false
    end
  end

  defp put_as_value?(%{code: nil, determiner: nil} = match, scope) do
    meaning = Scope.find(scope, match.word)

    value?(meaning) and
      (match.brackets != nil or not (in_path?(match, scope) or plain_word?(meaning, match.word, scope)))
  end

  defp put_as_value?(_match, _scope), do: false

  # A condition reads another way when a meaning brings its own `and` or `or`, so that meaning stays together.
  defp in_brackets(text, %{in_condition: false}), do: text

  defp in_brackets(text, _scope) do
    open = Regex.replace(~r/\([^()]*\)/, Reader.mask_quoted(text), "")
    if open =~ ~r/(?<![#{@letter}-])(?:#{@and_or})(?![#{@letter}-])/u, do: "(#{text})", else: text
  end

  # A variable keeps its name, a placeholder is used in brackets or with its underscore, and a definition or
  # a process may use its own name as an ordinary word.
  defp plain_word?({:variable, _name}, _written, _scope), do: true

  defp plain_word?(%Definition{} = meaning, written, scope) do
    Scope.own?(scope, meaning) or (Definition.placeholder?(meaning) and not String.contains?(written, "_"))
  end

  defp plain_word?(meaning, _written, scope), do: Scope.own?(scope, meaning)

  # A word of a path is left alone. `accept/reject` is no path, because each side is a name.
  defp in_path?(match, scope) do
    first = (match.before <> match.whole) |> String.split(" ") |> List.last()
    last = match.after |> String.split(" ") |> hd()
    word = String.replace(first <> last, ~r/^[.,:;?!"'()]+|[.,:;?!"'()]+$/, "")
    String.contains?(word, "/") and not (word |> String.split("/") |> Enum.all?(&Scope.find(scope, &1)))
  end

  # Keeps a value apart from the letters it is written against, as in <attempts>-file.
  defp apart(match, text) do
    is_joined_before = is_nil(match.determiner) and match.before =~ ~r/[#{@letter}\/-]$/u
    if is_joined_before or match.after =~ ~r/^[#{@letter}\/-]/u, do: "(#{text})", else: text
  end

  @doc "The meaning as part of a sentence. What doesn't fit in the sentence goes to the notes."
  def meaning(%Source{} = process, _node, _scope, _names, notes, _ends),
    do: {"the process #{Source.title(process)} (#{Source.output_path(process.path)})", notes}

  def meaning(definition, node, scope, names, notes, ends),
    do: meaning(Definition.value?(definition), definition, node, scope, names, notes, ends)

  defp meaning(true, definition, node, scope, names, notes, _ends) do
    {parts, notes} = value(definition, node, scope, names, notes)
    {Enum.join(parts, ", "), notes}
  end

  defp meaning(false, definition, node, scope, names, notes, ends) do
    check_usable(definition, node, scope)
    inner = Scope.enter(scope, definition, names.own[definition.node.path])
    definition = %{definition | entries: Reader.lines_of_text(definition.entries)}
    [first | others] = definition.entries
    is_whole = ends and others == [] and first.items == []
    {text, notes} = fitted(if(is_whole, do: :whole, else: :first_sentence), definition, inner, names, notes)
    {text, note_kind(definition, Node.without_full_stop(text), scope, names, notes)}
  end

  defp check_usable(definition, node, scope) do
    if Scope.inside?(scope, definition), do: raise(Error, {node, "the definition of #{definition.name} uses itself"})

    if Definition.statements?(definition) do
      raise Error,
            {node, "#{definition.name} holds statements, so it is used only in a tag that begins with its name"}
    end
  end

  @doc "What a value holds: its items, or its text as the only one. Everything else written with it goes to the notes."
  def value(definition, node, scope, names, notes) do
    check_usable(definition, node, scope)
    inner = Scope.enter(scope, definition, names.own[definition.node.path])
    [first | others] = Reader.lines_of_text(definition.entries)
    items = Definition.list_items(definition)
    {parts, notes} = parts(items, first, inner, names, notes)
    kept = Enum.reject([beside(items, first) | others], &(&1.text == "" and &1.items == []))
    notes = if noted?(notes, definition), do: notes, else: note_lines(kept, definition, inner, names, notes)
    {parts, note_kind(definition, Enum.join(parts, ", "), scope, names, notes)}
  end

  defp parts([], first, inner, names, notes) do
    {text, notes} = phrase(first.text, first.node, inner, names, notes, value: true)
    {[text], notes}
  end

  defp parts(items, first, inner, names, notes),
    do: Enum.map_reduce(items, notes, &phrase(&1, first.node, inner, names, &2, ends: false))

  # What the first line has besides the value: the text over a list, or the list under a placeholder.
  defp beside([], first), do: %{first | text: ""}
  defp beside(_items, %{items: []} = first), do: %{first | text: ""}
  defp beside(_items, first), do: %{before_list(first) | items: []}

  defp fitted(:whole, %{entries: [entry]}, inner, names, notes), do: phrase(entry.text, entry.node, inner, names, notes)

  defp fitted(:first_sentence, %{entries: [first | _]} = definition, inner, names, notes) do
    {sentence, rest} = first_sentence(first.text)
    {text, notes} = sentence |> before_list(first.items) |> phrase(first.node, inner, names, notes, ends: false)
    {text, note_rest(noted?(notes, definition), definition, rest, inner, names, notes)}
  end

  # The list goes to a note, so the colon that opened it goes too.
  defp before_list(%{text: text} = entry), do: %{entry | text: String.trim_trailing(text, ":")}

  defp before_list(sentence, []), do: sentence
  defp before_list(sentence, _items), do: String.trim_trailing(sentence, ":")

  defp note_rest(true, _definition, _rest, _inner, _names, notes), do: notes

  defp note_rest(false, %{entries: [first | others]} = definition, rest, inner, names, notes) do
    lines = if rest == "" and first.items == [], do: others, else: [%{first | text: rest} | others]
    note_lines(lines, definition, inner, names, notes)
  end

  defp note_lines(lines, definition, inner, names, notes) do
    inner = %{inner | in_condition: false}

    Enum.reduce(lines, notes, fn entry, notes ->
      {text, notes} = phrase(entry.text, entry.node, inner, names, notes)
      {items, notes} = items(entry, inner, names, notes)
      text = if text == "", do: "this list goes with it:", else: text
      notes ++ [%{text: "Note: #{text}", items: items, place: Scope.place(definition)}]
    end)
  end

  @doc "The notes with what the kind of a definition says about it. One line says it once for each thing."
  def note_kind(%{kind: nil}, _text, _scope, _names, notes), do: notes

  def note_kind(%{kind: kind} = definition, text, scope, names, notes) do
    place = "#{Scope.place(definition)} is #{Scope.place(kind)}"
    inner = %{Scope.enter(scope, kind, names.own[kind.node.path]) | in_condition: false}
    if Enum.any?(notes, &(&1[:place] == place)), do: notes, else: add_kind(kind, text, place, inner, names, notes)
  end

  defp add_kind(kind, text, place, inner, names, notes) do
    entries = Reader.lines_of_text(kind.entries)
    {texts, notes} = Enum.map_reduce(entries, notes, &phrase(&1.text, &1.node, inner, names, &2))
    {items, notes} = Enum.map_reduce(entries, notes, &items(&1, inner, names, &2))
    notes ++ [%{text: "Note: #{text} is #{Enum.join(texts, " ")}", items: Enum.concat(items), place: place}]
  end

  defp noted?(notes, definition), do: Enum.any?(notes, &(&1[:place] == Scope.place(definition)))

  @doc "The items of the list under a line, with their names replaced."
  def items(entry, scope, names, notes),
    do: Enum.map_reduce(entry.items, notes, &phrase(&1, entry.node, scope, names, &2))

  @doc """
  The words of a condition. A name that is a whole condition, or a whole side of `and` and `or`, becomes a
  statement, such as "this is an order that arrived after closing time".
  """
  def condition(text, node, scope, names, notes) do
    scope = %{scope | in_condition: true}
    check_single_word(Regex.run(~r/^(?:#{@not_word} +)?(\p{L}[\p{L}\p{N}_-]*)$/u, text), node, scope)

    parts =
      Regex.split(~r/ *, *(?:(?:#{@and_or}) +)?| +(?:#{@and_or}) +/, Reader.mask_quoted(text), include_captures: true)

    {words, {notes, _before, _position}} =
      parts
      |> Enum.with_index()
      |> Enum.map_reduce({notes, :other, 0}, fn {part, index}, {notes, before, position} ->
        written = binary_part(text, position, byte_size(part))
        place = %{leans: before == :ends_with_name, goes_on: index < length(parts) - 1}
        {words, notes, before} = side(rem(index, 2), written, before, place, node, scope, names, notes)
        {words, {notes, before, position + byte_size(part)}}
      end)

    {Enum.join(words), notes}
  end

  defp check_single_word([_, word], node, scope) do
    if Node.small(word) not in @plain_conditions, do: known(word, node, scope)
  end

  defp check_single_word(nil, _node, _scope), do: :ok

  defp side(1, operator, before, _place, _node, _scope, _names, notes), do: {operator, notes, before}

  # "you're a cook or waiter": the side after `or` leans on the words before it, so it is a statement only when its
  # meaning is one that can be true.
  defp side(0, part, before, place, node, scope, names, notes) do
    case stated(part, place, node, scope, names, notes) do
      nil -> worded(part, node, scope, names, notes)
      {words, notes} -> {words, notes, before}
    end
  end

  defp worded(part, node, scope, names, notes) do
    {words, notes} = phrase(part, node, scope, names, notes, ends: false)
    {words, notes, if(ends_with_name?(part, scope), do: :ends_with_name, else: :other)}
  end

  defp stated(part, place, node, scope, names, notes) do
    truth = Regex.run(~r/^ *#{@this_is} +(#{@not_word} +)?#{@a} +(\p{L}[\p{L}\p{N}_ -]*)$/u, part)
    bare = Regex.run(~r/^ *(#{@not_word} +)?<?(\p{L}[\p{L}\p{N}_ -]*?)>? *$/u, part)
    [_, no, name] = truth || bare || [nil, "", ""]
    no = if no == "", do: "", else: "not "
    stated(Scope.find(scope, name), place.leans or truth != nil, {no, place.goes_on}, {node, scope, names, notes})
  end

  defp stated({:variable, name}, false, {no, _goes_on}, {_node, _scope, _names, notes}),
    do: {"#{name} is #{no}true", notes}

  defp stated(%Definition{entries: [first | _]} = definition, is_truth, no, {node, scope, names, notes}) do
    if not Scope.own?(scope, definition) and not Definition.value?(definition) and (not is_truth or truth?(first.text)) do
      {text, notes} = meaning(definition, node, scope, names, notes, false)
      {statement(Node.without_full_stop(text), no, scope), notes}
    end
  end

  defp stated(_meaning, _is_truth, _no, _context), do: nil

  defp statement(text, {no, goes_on}, scope) do
    cond do
      truth?(text) ->
        said = in_brackets(Regex.replace(~r/^#{@true_when} +/, text, ""), scope)
        denied(no != "", goes_on, said)

      article?(text) ->
        "this is #{no}#{text |> first_letter(&String.downcase/1) |> in_brackets(scope)}"

      true ->
        no <> in_brackets(text, scope)
    end
  end

  # What comes after "it is not true that" belongs to it, so another side of the condition stays outside.
  defp denied(false, _goes_on, said), do: said
  defp denied(true, false, said), do: "it is not true that #{said}"
  defp denied(true, true, said), do: "(it is not true that #{said})"

  defp ends_with_name?(part, scope) do
    words = part |> String.trim(" ") |> String.split(" ")
    Enum.any?(1..3, &match?(%Definition{}, Scope.find(scope, words |> Enum.take(-&1) |> Enum.join(" "))))
  end

  @doc "The meaning of a name, or an error when it has none or more than one."
  def known(name, node, scope), do: checked(Scope.find(scope, name), name, node)

  defp checked(nil, name, node), do: raise(Error, {node, "#{name} was never loaded or defined above this line"})

  defp checked({:conflict, places}, name, node),
    do: raise(Error, {node, "#{name} has more than one meaning here, load it in this file: #{Enum.join(places, ", ")}"})

  defp checked(meaning, _name, _node), do: meaning

  @doc "Says whether a definition is a concept that a value can hold: a thing, or something that is true or false."
  def concept?(%Definition{entries: [first | _]} = definition),
    do: not Definition.statements?(definition) and (first.text =~ ~r/^#{@a} +/ or truth?(first.text))

  @doc "What a value holds when it is a concept."
  def concept(definition, node, scope, names) do
    {text, notes} = meaning(definition, node, scope, names, [], false)
    text = text |> Node.without_full_stop() |> first_letter(&String.downcase/1)
    {if(truth?(text), do: text <> ", and to false when it isn't", else: text), notes}
  end

  defp article?(text), do: text =~ ~r/^(?:#{@article}) +/
  defp truth?(text), do: text =~ ~r/^#{@true_when} +/
  defp without_article(text), do: Regex.replace(~r/^(?:#{@article}) +/, text, "")

  defp after_determiner(nil, text, _is_value), do: text
  defp after_determiner(determiner, text, true), do: "#{determiner} #{text}"
  defp after_determiner(determiner, text, false), do: after_article(Node.small(determiner), determiner, text)

  defp after_article(article, determiner, text) when article in ["a", "an"] do
    text = if article?(text) or truth?(text), do: text, else: "#{fitting_article(text)} #{text}"
    first_letter(text, if(determiner =~ ~r/^A/, do: &String.upcase/1, else: &String.downcase/1))
  end

  defp after_article(_other, determiner, text), do: "#{determiner} #{without_article(text)}"

  defp fitting_article(text), do: if(text =~ ~r/^(?:#{@vowel})/, do: "an", else: "a")

  # A sentence opens with a capital. An article that opened a definition loses its own in the middle of one.
  defp sentence_case(text, before) do
    before = String.trim(before, " ")

    cond do
      before == "" -> text
      before =~ ~r/#{Node.sentence_end()}$/ -> first_letter(text, &String.upcase/1)
      article?(text) -> first_letter(text, &String.downcase/1)
      true -> text
    end
  end

  @doc "The text with its first letter changed."
  def first_letter("", _change), do: ""
  def first_letter(<<first::utf8, rest::binary>>, change), do: change.(<<first::utf8>>) <> rest

  # A path that ends in dots or a slash needs no full stop after it, because one more dot would make another path.
  defp extra_stop(text, rest) do
    if Node.path_at_end?(text) and rest =~ ~r/^\.(?![#{@letter}.])/u, do: 1, else: 0
  end

  # `cook helper`, with cook as "a helper that ...", says helper once.
  defp repeated_noun(text, %{whole: text}), do: 0

  defp repeated_noun(text, match) do
    with [_, noun] <- Regex.run(~r/^[#{@letter}]+ +([#{@letter}]+) +that(?![#{@letter}])/u, text),
         [again] <- Regex.run(~r/^ +#{Node.any_case(noun)}(?![#{@letter}-])/u, match.after) do
      byte_size(again)
    else
      nil -> 0
    end
  end

  # A sentence ends before a capital letter, and a title such as "Mr." ends none.
  defp first_sentence(text) do
    end_of_first =
      ~r/#{Node.sentence_end()}( +)/
      |> Regex.scan(text, return: :index)
      |> Enum.find(fn [_match, {ends, spaces}] ->
        capital?(from(text, ends + spaces)) and
          not (binary_part(text, 0, ends) =~ ~r/(?<!\p{L})(?:Mr|Mrs|Ms|Dr|St)\.$/u)
      end)

    cut(end_of_first, text)
  end

  defp cut(nil, text), do: {text, ""}
  defp cut([_match, {ends, spaces}], text), do: {binary_part(text, 0, ends), from(text, ends + spaces)}

  defp capital?(<<first::utf8, _::binary>>), do: String.downcase(<<first::utf8>>) != <<first::utf8>>
  defp capital?(""), do: false
end
