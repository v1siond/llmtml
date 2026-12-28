defmodule Llmtml.Scope do
  @moduledoc """
  The names a line can use. A meaning is a definition, a process (its source), a variable, or a conflict: a name
  that two programs give different meanings, so a file they share can't pick one.

  `names` holds what the file defines and loads, `brought` what a loaded process brings, and `variables` what
  has been set so far. `inside` lists the definitions and processes the text is written in, the closest one first.
  In a scope with `only_as_written`, a name is found only in brackets or with an underscore. `in_condition` says that
  the text is part of a condition.
  """
  alias Llmtml.{Definition, Node, Source}

  defstruct names: %{},
            brought: %{},
            variables: %{},
            inside: [],
            outer: nil,
            only_as_written: false,
            in_condition: false

  @doc "The scope of a text that is written in another place and used here. The values set so far hold in it too."
  def enter(scope, meaning, names),
    do: %__MODULE__{
      names: names,
      variables: scope.variables,
      inside: [meaning | scope.inside],
      outer: scope,
      in_condition: scope.in_condition
    }

  @doc """
  Back from a text that was carried out. Its variables hold for as long as the program is used, so they stay.
  """
  def leave(scope, inner), do: %{scope | variables: Map.merge(scope.variables, inner.variables)}

  @doc "The names of a load statement hold from its line on, also when the name had a value before."
  def load(scope, names, brought) do
    variables = Map.drop(scope.variables, Map.keys(names) ++ Map.keys(brought))
    %{scope | names: Map.merge(scope.names, names), brought: merge(scope.brought, brought), variables: variables}
  end

  def set(scope, name), do: put_in(scope.variables[Node.key(name)], {:variable, name})

  def find(nil, _name), do: nil

  def find(scope, name) do
    key = Node.key(name)
    scope.variables[key] || scope.names[key] || scope.brought[key] || find(scope.outer, name)
  end

  @doc "The names that count wherever they are written, the longest first."
  def plain_names(scope), do: scope |> all_names() |> Enum.uniq() |> Enum.sort_by(&{-length(String.codepoints(&1)), &1})

  defp all_names(nil), do: []
  defp all_names(%{only_as_written: true}), do: []

  defp all_names(scope),
    do: Enum.flat_map([scope.names, scope.brought, scope.variables], &Map.keys/1) ++ all_names(scope.outer)

  @doc "Both sets of names. A name with a different meaning in each one becomes a conflict."
  def merge(names, more) do
    Map.merge(names, more, fn _name, one, other -> if same?(one, other), do: other, else: conflict(one, other) end)
  end

  defp conflict({:conflict, places}, other), do: {:conflict, Enum.uniq(places ++ [place(other)])}
  defp conflict(one, other), do: {:conflict, [place(one), place(other)]}

  def same?(one, other), do: place(one) == place(other)

  @doc "Says whether a text uses the name it is the meaning of, which is then an ordinary word."
  def own?(_scope, nil), do: false
  def own?(scope, meaning), do: scope.inside |> Enum.take(1) |> Enum.any?(&same?(&1, meaning))

  def inside?(scope, meaning), do: Enum.any?(scope.inside, &same?(&1, meaning))

  @doc "Where a meaning is written, which is also what makes two meanings the same one."
  def place(%Definition{node: node}), do: "#{node.path}:#{node.line}"
  def place(%Source{path: path}), do: path
  def place({:variable, name}), do: "the variable #{Node.key(name)}"
  def place({:conflict, places}), do: Enum.join(places, ", ")
end
