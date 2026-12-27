defmodule Llmtml.Node do
  @moduledoc """
  One line of a file, with the lines indented under it. `text` leaves out the brackets of a tag and the dash of
  a line of text.
  """
  defstruct [:path, :line, :type, :text, children: []]

  @content %{
    "hook_name" => :name,
    "process_name" => :name,
    "rule_name" => :name,
    "hook_description" => :description,
    "process_description" => :description,
    "rule_description" => :description,
    "process_rules" => :rules,
    "rule" => :rule,
    "exception" => :exception,
    "process" => :process
  }

  @doc "What a tag holds, when it is one of the tags that hold content."
  def content(%{type: :tag, text: text}), do: Map.get(@content, key(text))
  def content(_node), do: nil

  @doc "The first word of a tag."
  def keyword(%{type: :tag, text: text}), do: text |> String.split(" ", parts: 2) |> hd() |> String.downcase()
  def keyword(_node), do: nil

  @doc "Names ignore case, and a space is the same as an underscore."
  def key(name), do: name |> String.trim(" ") |> String.replace(~r/[ _]+/, "_") |> String.downcase()

  def walk(nodes), do: Enum.flat_map(nodes, &[&1 | walk(&1.children)])
end
