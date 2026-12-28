defmodule Llmtml.Names do
  @moduledoc """
  Resolves every load statement of the folder before anything is translated.

  `loads` holds the names each load line introduces, by file and line. `own` holds every name a file defines or
  loads, by file.
  """
  alias Llmtml.{Definition, Error, Folder, Node, Reader, Scope, Source}

  defstruct [:folder, loads: %{}, own: %{}]

  def resolve(folder) do
    found = Enum.map(folder.sources, &{&1.path, resolve_file(folder, &1)})
    result(for({_path, {:error, message}} <- found, do: message), folder, found)
  end

  defp result([], folder, found) do
    names = %__MODULE__{
      folder: folder,
      loads: Map.new(found, fn {path, {loads, _own}} -> {path, loads} end),
      own: Map.new(found, fn {path, {_loads, own}} -> {path, own} end)
    }

    {:ok, names}
  end

  defp result(errors, _folder, _found), do: {:error, errors}

  defp resolve_file(folder, source) do
    source.nodes
    |> Node.walk()
    |> Enum.reduce({%{}, defined(source)}, &resolve_line(folder, &1, &2))
  rescue
    error in Error -> {:error, error.message}
  end

  @doc "The names a file defines itself. They hold in the whole file."
  def defined(source), do: Map.new(source.definitions, &{Node.key(&1.name), &1})

  defp resolve_line(folder, node, {loads, own}), do: resolve_line(folder, node, Reader.load_parts(node), {loads, own})

  defp resolve_line(_folder, _node, nil, found), do: found

  defp resolve_line(folder, node, {items, path}, {loads, own}) do
    if path?(folder, path) do
      if node.children != [], do: raise(Error, {hd(node.children), "nothing can be written under a load statement"})
      target = Folder.find(folder, path) || raise Error, {node, "#{path} is not in the source folder"}
      {names, own} = Enum.map_reduce(items, own, &load_item(folder, node, target, &1, &2))
      {Map.put(loads, node.line, Map.new(names)), own}
    else
      {loads, own}
    end
  end

  # Anything else after `from` is a name of the program or plain words, so the line is an instruction.
  defp path?(folder, path) do
    exists = Folder.find(folder, path) != nil
    exists or (not String.contains?(path, " ") and (String.contains?(path, "/") or path =~ ~r/\.(md|llmtml)$/))
  end

  defp load_item(folder, node, target, {name, new_name}, own) do
    meaning = meaning(folder, node, target, name, own)
    known_as = new_name || loaded_name(meaning, name)
    Reader.check_name(known_as, node)
    key = Node.key(known_as)
    check_free(own[key], meaning, key, node)
    {{key, meaning}, Map.put(own, key, meaning)}
  end

  defp loaded_name(%Definition{name: name}, _written), do: name
  defp loaded_name(%Source{}, written), do: written

  defp check_free(nil, _meaning, _key, _node), do: :ok

  defp check_free(known, meaning, key, node) do
    unless Scope.same?(known, meaning) do
      raise Error, {node, "#{key} already has a meaning in this file, from #{Scope.place(known)}"}
    end
  end

  defp meaning(folder, node, target, name, own) do
    if Folder.folder?(folder, target),
      do: process(folder, node, target, name),
      else: folder |> Folder.source(target) |> defined() |> definition(node, target, name, own)
  end

  defp definition(defined, node, target, name, own) do
    [kind | thing] = String.split(name, " ", parts: 2)
    whole = defined[Node.key(name)]
    whole || thing_of_kind(defined[Node.key(List.first(thing, ""))], kind, own[Node.key(kind)], {node, target, name})
  end

  defp thing_of_kind(nil, _word, _kind, {node, target, name}),
    do: raise(Error, {node, "#{target} does not define #{name}"})

  defp thing_of_kind(thing, _word, %Definition{} = kind, _load), do: %{thing | kind: kind}

  defp thing_of_kind(_thing, word, _kind, {node, _target, _name}),
    do: raise(Error, {node, "#{word} was never loaded or defined above this line"})

  # The file with that name wins, then the file whose Process Name is that name.
  defp process(folder, node, target, name) do
    inside = Enum.filter(folder.sources, &(Path.dirname(&1.path) == target and Source.process?(&1)))
    by_file = Enum.find(inside, &(Node.key(Source.file_name(&1)) == Node.key(name)))
    by_title = Enum.find(inside, &(Node.key(Source.title(&1)) == Node.key(name)))
    by_file || by_title || raise Error, {node, "#{target} has no process named #{name}"}
  end

  @doc "The names a load line introduces, with the names its processes bring. Nil when the line loads nothing here."
  def loaded_at(names, node), do: loaded(names, names.loads[node.path][node.line])

  defp loaded(_names, nil), do: nil
  defp loaded(names, loads), do: {loads, brought(names, loads)}

  defp brought(names, loads) do
    processes = for {_key, %Source{path: path}} <- Enum.sort_by(loads, &elem(&1, 0)), do: names.own[path]
    Enum.reduce(processes, %{}, &Scope.merge(&2, &1))
  end

  @doc """
  The names a process has from the programs that load it. A process is carried out inside such a program, so it
  knows what the program knows.
  """
  def inherited(names, source), do: inherited(names, source, [])

  defp inherited(names, source, seen) do
    for program <- names.folder.sources, source.path not in seen, loads?(names, program, source), reduce: %{} do
      known ->
        own = names.own[program.path]
        around = names |> inherited(program, [source.path | seen]) |> Map.merge(brought(names, own))
        Scope.merge(known, around |> Map.merge(variables(names, program, source)) |> Map.merge(own))
    end
  end

  defp loads?(names, program, source),
    do: Enum.any?(names.own[program.path], &match?({_, %Source{path: path}} when path == source.path, &1))

  # What a program sets, itself or in the files it loads from. We can't know the order from here, so a process knows
  # all of it.
  defp variables(names, program, process) do
    paths = names |> reached([program.path], [process.path]) |> List.delete(program.path) |> Enum.sort()
    sources = Enum.map(paths, &Folder.source(names.folder, &1)) ++ [program]
    assigned_in(sources)
  end

  defp assigned_in(sources), do: Enum.reduce(sources, %{}, &Map.merge(&2, assigned(&1.nodes)))

  defp reached(_names, [], _seen), do: []

  defp reached(names, paths, seen) do
    seen = paths ++ seen

    next =
      for path <- paths,
          {_key, meaning} <- names.own[path] || %{},
          from = written_in(meaning),
          from not in seen,
          do: from

    paths ++ reached(names, Enum.uniq(next), seen)
  end

  defp written_in(%Source{path: path}), do: path
  defp written_in(%Definition{node: node}), do: node.path

  defp assigned(nodes) do
    for node <- Enum.flat_map(nodes, &carried_out/1), {name, _value} <- [Reader.assignment(node)], into: %{} do
      {Node.key(name), {:variable, name}}
    end
  end

  # A plain line under a dash or a definition is text, so it sets nothing.
  defp carried_out(%{type: type} = node) when type in [:plain, :set], do: [node]

  defp carried_out(node) do
    block =
      if node.type == :tag and Node.keyword(node) != "define",
        do: node.children,
        else: Enum.reject(node.children, &(&1.type == :plain))

    if Node.content(node) in [nil, :process], do: Enum.flat_map(block, &carried_out/1), else: []
  end

  @doc """
  Every value of the folder and every definition of the files that only define names, for a text that names what its
  program loads or sets.
  """
  def all(names) do
    definitions =
      names.folder.sources
      |> Enum.filter(&Source.definitions?/1)
      |> Enum.reduce(%{}, &Scope.merge(&2, defined(&1)))

    names.folder.sources |> assigned_in() |> Map.merge(definitions)
  end
end
