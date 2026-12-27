defmodule Llmtml.Folder do
  @moduledoc "The files of the source folder. Every path in it is relative to that folder."
  alias Llmtml.{Error, Reader, Source}

  defstruct [:root, trigger_paths: %{}, sources: [], left_out: []]

  @doc "Reads every file, or gives what is wrong in the files that can't be read."
  def read(root, trigger_paths) do
    found = root |> files("") |> Enum.sort() |> Enum.map(&{&1, read_file(root, &1)})
    errors = for {_path, {:error, message}} <- found, do: message

    result(errors, %__MODULE__{
      root: root,
      trigger_paths: trigger_paths,
      sources: for({_path, {:ok, source}} <- found, do: source),
      left_out: for({path, :left_out} <- found, do: path)
    })
  end

  defp result([], folder), do: {:ok, folder}
  defp result(errors, _folder), do: {:error, errors}

  # A folder that is a link is not entered, because a link can lead back to a folder above it.
  defp files(root, inside) do
    for name <- root |> Path.join(inside) |> File.ls!(),
        not String.starts_with?(name, "."),
        path = Path.join(inside, name),
        file <- files(root, path, File.lstat!(Path.join(root, path)).type),
        do: file
  end

  defp files(root, path, :directory), do: files(root, path)

  defp files(root, path, _type) do
    Enum.filter([path], &(Path.extname(&1) in [".llmtml", ".md"] and File.regular?(Path.join(root, &1))))
  end

  defp read_file(root, path) do
    text = root |> Path.join(path) |> File.read!() |> String.replace_prefix("\uFEFF", "")
    read_text(path, text, String.valid?(text))
  rescue
    error in Error -> {:error, error.message}
  end

  defp read_text(path, _text, false), do: {:error, "#{path}: the file is not UTF-8 text"}

  defp read_text(path, text, true) do
    if Path.extname(path) == ".llmtml" or Reader.llmtml?(text), do: {:ok, Reader.read(path, text)}, else: :left_out
  end

  @doc "The source at a path. A page of documentation can be named in a load too, and it defines nothing."
  def source(folder, path), do: Enum.find(folder.sources, %Source{path: path}, &(&1.path == path))

  def folder?(folder, path), do: folder.root |> Path.join(path) |> File.dir?()

  @doc """
  Finds what the path of a load names. The first part may be a name that the trigger gives. Its folder comes from
  `--path`, and without one `<word>_folder_path` is the folder `<word>`. What isn't in that folder is looked up
  from the source folder.
  """
  def find(folder, path) do
    path = clean(path)
    [first | rest] = String.split(path, "/", parts: 2)
    rest = Enum.join(rest)
    named = folder.trigger_paths[first] || List.last(Regex.run(~r/^(.+)_folder_path$/u, first) || [])
    is_given = named != nil and not exists?(folder, first)
    choices = if is_given, do: [clean("#{named}/#{rest}"), rest], else: [path]
    Enum.find(choices, &(&1 != "" and exists?(folder, &1)))
  end

  # A path that leads out of the source folder names nothing in it.
  defp exists?(_folder, ".." <> _), do: false
  defp exists?(folder, path), do: folder.root |> Path.join(path) |> File.exists?()

  # The path without empty parts, `.` and `..`. We do it ourselves, because each language cleans a path in its own way.
  defp clean(path), do: path |> String.split("/") |> Enum.reduce([], &add_part/2) |> Enum.reverse() |> Enum.join("/")

  defp add_part(part, parts) when part in ["", "."], do: parts
  defp add_part("..", [last | parts]) when last != "..", do: parts
  defp add_part(part, parts), do: [part | parts]
end
