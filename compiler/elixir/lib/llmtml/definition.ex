defmodule Llmtml.Definition do
  @moduledoc "What `<define name>` says. `entries` are the lines written under it."
  alias Llmtml.Reader

  defstruct [:name, :node, :entries, kind: nil]

  @doc "A value is written without a dash. A placeholder is a value however it is written."
  def value?(%{entries: [first | _]} = definition), do: first.node.type == :plain or placeholder?(definition)

  def placeholder?(%{entries: [first | _]}), do: first.text =~ ~r/^\{[^{}]*\}$/

  @doc "The items of a value that is a list, however the list is written. A placeholder is never a list."
  def list_items(%{entries: [first | _]} = definition),
    do: list_items(first, value?(definition) and not placeholder?(definition))

  defp list_items(_entry, false), do: []
  defp list_items(%{items: [_ | _] = items}, true), do: items

  defp list_items(%{text: text}, true) do
    items = text |> String.trim_leading("[") |> String.trim_trailing("]") |> String.split(",") |> Enum.map(&trim/1)
    is_list = not String.contains?(text, "`") and (length(items) > 1 or String.starts_with?(text, "["))
    Enum.filter(items, fn item -> is_list and item != "" end)
  end

  @doc """
  Says whether it holds statements of its own: a tag, a value, or a condition with a block under it, also when they are
  under one of its lines. They don't fit inside a sentence, so such a definition is only carried out.
  """
  def statements?(%{entries: entries}), do: Enum.any?(entries, &statement?/1)

  defp statement?(%{node: %{type: type}}) when type in [:tag, :set], do: true
  defp statement?(%{children: []}), do: false

  defp statement?(entry) do
    {_head, condition} = Reader.split_condition(entry.text)
    condition != "" or Enum.any?(Reader.statements(entry.children), &statement?/1)
  end

  defp trim(text), do: String.trim(text, " ")
end
