defmodule Llmtml.Reader do
  @moduledoc """
  Reads the text of a file into lines with their blocks, and into the names it defines.

  A line ends with a line feed, a carriage return or both. A tab goes to the next fourth column, so inside a
  line the only white space is the space.
  """
  alias Llmtml.{Definition, Error, Node, Source}

  @reserved Node.any_case("add to|define|else|if|load|start|for each|repeat|return|takes")
  @define_or_load Node.any_case("define|load")
  @if_word Node.any_case("if")
  @load Node.any_case("load")
  @from Node.any_case("from")
  @as Node.any_case("as")

  def read(path, text) do
    nodes = text |> lines() |> Enum.flat_map(&node(path, &1)) |> tree() |> Enum.map(&with_values/1)
    Enum.each(nodes, &check_content(Node.content(&1), &1))
    %Source{path: path, nodes: nodes, definitions: definitions(nodes)}
  end

  @doc "A Markdown file belongs to llmtml when its first line, comments aside, is a definition or a load."
  def llmtml?(text) do
    text
    |> lines()
    |> Enum.map(fn {line, _number} -> String.trim(line, " ") end)
    |> Enum.find("", &(&1 != "" and not String.starts_with?(&1, "#")))
    |> String.match?(~r/^<(#{@define_or_load}) [^<>]+>/)
  end

  defp check_content(nil, _node), do: :ok
  defp check_content(:process, %{children: [_ | _]}), do: :ok
  defp check_content(:process, node), do: raise(Error, {node, "<#{node.text}> has nothing written under it"})
  defp check_content(_kind, node), do: content_lines(node)

  defp lines(text) do
    text |> String.replace(["\r\n", "\r"], "\n") |> String.split("\n") |> Enum.map(&expand_tabs/1) |> Enum.with_index(1)
  end

  defp expand_tabs(line) do
    {before, [last]} = line |> String.split("\t") |> Enum.split(-1)
    Enum.map_join(before, &(&1 <> String.duplicate(" ", 4 - rem(length(String.codepoints(&1)), 4)))) <> last
  end

  defp node(path, {raw, number}) do
    line = raw |> String.trim_trailing(" ") |> String.replace(~r/(  +|(?<=>) +)# .*$/u, "")
    text = String.trim(line, " ")
    indent = byte_size(line) - byte_size(String.trim_leading(line, " "))
    typed(text, %Node{path: path, line: number}, indent)
  end

  defp typed("", _node, _indent), do: []
  defp typed("#" <> _, _node, _indent), do: []
  defp typed("- " <> text, node, indent), do: [{indent, %{node | type: :dash, text: String.trim(text, " ")}}]

  defp typed("</" <> _, node, _indent),
    do: raise(Error, {node, "a tag has no closing tag, its block ends with its indentation"})

  defp typed("<" <> _ = text, node, indent) do
    check_brackets(text, node)
    [{indent, %{node | type: :tag, text: text |> binary_part(1, byte_size(text) - 2) |> String.trim(" ")}}]
  end

  defp typed(text, node, indent), do: [{indent, %{node | type: :plain, text: text}}]

  # With a space on both sides `<` and `>` are comparisons, the same rule as the syntax highlight in vscode/.
  defp check_brackets(text, node) do
    marks = text |> String.replace(~r/(?<= )[<>]=?(?= )/, ".") |> String.codepoints()
    depths = Enum.scan(marks, 0, fn mark, depth -> depth + depth_change(mark) end)
    closed_at = Enum.find_index(depths, &(&1 == 0))
    check_closed(closed_at, length(marks) - 1, node)
  end

  defp depth_change("<"), do: 1
  defp depth_change(">"), do: -1
  defp depth_change(_mark), do: 0

  defp check_closed(last, last, _node), do: :ok
  defp check_closed(nil, _last, node), do: raise(Error, {node, "a tag is not closed on its line"})

  defp check_closed(_closed_at, _last, node),
    do: raise(Error, {node, "there is text after the tag, write the instruction as a line that begins with a dash"})

  # A list can also begin right under its line, without going further in.
  defp tree(lines), do: lines |> blocks() |> with_lists()

  defp with_lists([%{type: :dash} = node, %{type: :plain, text: "["} | _] = [_ | rest]) do
    {list, others} = Enum.split_while(rest, &(&1.type == :plain and &1.text != "]"))
    joined(node, list, others)
  end

  defp with_lists([node | rest]), do: [node | with_lists(rest)]
  defp with_lists([]), do: []

  defp joined(node, list, [%{type: :plain} = last | others]),
    do: with_lists([%{node | children: node.children ++ list ++ [last]} | others])

  defp joined(node, list, others), do: [node | list] ++ with_lists(others)

  defp blocks([]), do: []

  defp blocks([{indent, node} | rest]) do
    {block, others} = Enum.split_while(rest, fn {deeper, _node} -> deeper > indent end)
    [%{node | children: tree(block)} | blocks(others)]
  end

  # Finds the lines that set a value inside an action. An action is a definition with a dash or a tag, and in any other
  # definition such a line is text.
  defp with_values(node) do
    if Node.content(node) in [nil, :process],
      do: %{node | children: node |> values() |> Enum.map(&with_values/1)},
      else: node
  end

  defp values(%{type: :dash} = node) do
    [_ | under] = with_plain_lines(node)
    Enum.reduce(under, false, &check_value/2)
    node.children
  end

  defp values(node) do
    if Node.keyword(node) == "define" and Enum.any?(node.children, &(&1.type != :plain)),
      do: Enum.map(node.children, &if(assignment(&1), do: %{&1 | type: :set}, else: &1)),
      else: node.children
  end

  defp check_value(%{text: "["}, _in_list), do: true
  defp check_value(%{text: "]"}, _in_list), do: false

  defp check_value(node, in_list) do
    if not in_list and node.text =~ ~r/^\p{L}[\p{L}\p{N}_-]* *=(?!=)/u,
      do:
        raise(Error, {node, "name = value sets nothing under a line with a dash, write it in the column of that dash"}),
      else: in_list
  end

  defp definitions(nodes) do
    found = nodes |> Node.walk() |> Enum.filter(&(Node.keyword(&1) == "define")) |> Enum.map(&definition/1)
    Enum.reduce(found, %{}, &check_repeated/2)
    found
  end

  defp definition(node) do
    name = node.text |> binary_part(6, byte_size(node.text) - 6) |> String.trim(" ")
    check_name(name, node)
    %Definition{name: name, node: node, entries: entries(node)}
  end

  @doc "Stops at a name that the language doesn't allow, wherever a line introduces it."
  def check_name(name, node) do
    unless name =~ ~r/^\p{L}[\p{L}\p{N}_ -]*$/u do
      raise Error, {node, "'#{name}' can't be a name, a name begins with a letter and holds letters, digits, _ and -"}
    end

    if name =~ ~r/^(#{@reserved})(?![\p{L}\p{N}_-])/u do
      raise Error, {node, "'#{name}' begins with a keyword of the language, so it can't be a name"}
    end
  end

  defp check_repeated(definition, seen) do
    key = Node.key(definition.name)

    if seen[key] do
      raise Error, {definition.node, "#{definition.name} is already defined at line #{seen[key].node.line}"}
    end

    Map.put(seen, key, definition)
  end

  @doc """
  The lines written under a tag. A line with no dash continues the line above it, and [ ] holds a list.
  An entry is a map with the node, its text, the items of its list and the block under it.
  """
  def entries(node) do
    {entries, _in_list} = node.children |> Enum.flat_map(&with_plain_lines/1) |> Enum.reduce({[], false}, &add_line/2)
    entries = Enum.reverse(entries)

    if entries == [] or (hd(entries).text == "" and hd(entries).items == []) do
      raise Error, {node, "<#{node.text}> has nothing written under it"}
    end

    entries
  end

  @doc "The entries of a text that is read, where a line under another line is one more line of the text."
  def lines_of_text(entries),
    do: Enum.flat_map(entries, &[%{&1 | children: []} | lines_of_text(statements(&1.children))])

  @doc "The lines under a tag that holds text, such as a description or a rule. Each one begins with a dash."
  def content_lines(node) do
    lines = node |> entries() |> lines_of_text()
    other = Enum.find(lines, &(&1.node.type != :dash))
    if other, do: raise(Error, {other.node, "<#{node.text}> holds text, and every line of it begins with a dash"})
    lines
  end

  @doc "The lines of a block that is carried out."
  def statements(nodes), do: Enum.map(nodes, &statement/1)

  defp statement(%{type: :dash} = node), do: %{node | children: [node]} |> entries() |> hd()
  defp statement(node), do: entry(node)

  defp with_plain_lines(%{type: :tag} = node), do: [node]

  defp with_plain_lines(node),
    do: [node | node.children |> Enum.filter(&(&1.type == :plain)) |> Enum.flat_map(&with_plain_lines/1)]

  defp add_line(%{type: :plain, text: text} = node, {[], in_list}) when text != "[",
    do: add_line(%{node | children: []}, {[%{entry(node) | text: ""}], in_list})

  defp add_line(%{type: :plain} = node, {[%{node: %{type: type}} | _], _in_list}) when type in [:tag, :set] do
    reasons = %{
      set: "nothing can be written under a line that sets a value",
      tag: "an instruction written out as text begins with a dash, and a line that continues it goes further in"
    }

    raise Error, {node, reasons[type]}
  end

  defp add_line(%{type: :plain} = node, {entries, in_list}) do
    lost = Enum.find(node.children, &(&1.type != :plain))

    if lost do
      raise Error, {lost, "only plain lines can be written in a list or under a line that continues another one"}
    end

    entries = if entries == [], do: [%{entry(node) | text: ""}], else: entries
    add_text(node.text, {entries, in_list})
  end

  defp add_line(node, {entries, in_list}), do: {[entry(node) | entries], in_list}
  defp add_text("[", {entries, _in_list}), do: {entries, true}
  defp add_text("]", {entries, _in_list}), do: {entries, false}

  defp add_text(text, {[entry | rest], true}) do
    item = text |> String.trim_trailing(",") |> String.trim(" ")
    {[%{entry | items: entry.items ++ [item]} | rest], true}
  end

  defp add_text(text, {[entry | rest], false}),
    do: {[%{entry | text: String.trim("#{entry.text} #{text}", " ")} | rest], false}

  defp entry(%{type: :tag} = node), do: %{node: node, text: node.text, items: [], children: node.children}

  defp entry(node),
    do: %{node: node, text: node.text, items: [], children: Enum.reject(node.children, &(&1.type == :plain))}

  @doc """
  What comes before `if`, and the condition, which runs to the end of the line. An `if` inside quotes or
  backticks begins no condition.
  """
  def split_condition(text) do
    split_at(Regex.run(~r/(?<![\p{L}\p{N}_-])#{@if_word}(?![\p{L}\p{N}_-])/u, mask_quoted(text), return: :index), text)
  end

  defp split_at(nil, text), do: {String.trim(text, " "), ""}

  defp split_at([{start, length}], text) do
    condition = binary_part(text, start + length, byte_size(text) - start - length)

    {text |> binary_part(0, start) |> String.trim(" ") |> String.replace(~r/[ ,]+$/, ""),
     condition |> String.trim(" ") |> String.replace(~r/[ ?:]+$/, "") |> without_stop()}
  end

  @doc "The text without the mark that ends a sentence. The dots of a path stay."
  def without_stop(text), do: String.replace(text, ~r/(?<=[\p{L}\p{N}_)"'`>])[.!]+$/u, "")

  @doc "The text with everything in quotes or backticks covered, at the same positions."
  def mask_quoted(text), do: Regex.replace(~r/"[^"]*"|`[^`]*`/, text, &String.duplicate(".", byte_size(&1)))

  @doc "The names and the path of a load tag, or nil when the tag holds none."
  def load_parts(node), do: load_parts(node, Node.keyword(node))

  defp load_parts(node, "load") do
    with [_, names, path] <- Regex.run(~r/^#{@load} +(.+) +#{@from} +(.+)$/, node.text) do
      {names |> String.split(",") |> Enum.map(&load_item/1), path}
    end
  end

  defp load_parts(_node, _keyword), do: nil

  defp load_item(text) do
    [name | new_name] = text |> String.trim(" ") |> String.split(~r/ +#{@as} +/, parts: 2)
    {name, List.first(new_name)}
  end

  @doc "The name and the value of `name = value`, or nil."
  def assignment(%{type: type, text: text}) when type in [:plain, :set] do
    with [_, name, value] <- Regex.run(~r/^(\p{L}[\p{L}\p{N}_ -]*?) *=(?!=) *(.*)$/u, text), do: {name, value}
  end

  def assignment(_node), do: nil
end
