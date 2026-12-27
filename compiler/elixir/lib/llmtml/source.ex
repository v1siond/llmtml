defmodule Llmtml.Source do
  @moduledoc "One file of the source folder, read into lines and definitions."
  alias Llmtml.{Node, Reader}

  defstruct [:path, nodes: [], definitions: []]

  def content(source, kind), do: Enum.filter(source.nodes, &(Node.content(&1) == kind))

  def process?(source), do: content(source, :process) != []

  @doc "The name the file gives itself, or its file name."
  def title(source) do
    names =
      for node <- content(source, :name), entry <- Reader.entries(node), do: Enum.join([entry.text | entry.items], " ")

    if names == [], do: file_name(source), else: names |> Enum.join(" ") |> String.trim(" ")
  end

  def file_name(source), do: source.path |> Path.basename() |> Path.rootname()

  @doc "Says whether the file only defines names for other files."
  def definitions?(source), do: Enum.all?(source.nodes, &(Node.keyword(&1) in ["define", "load"]))

  def output_path(path), do: Path.rootname(path) <> ".md"
end
