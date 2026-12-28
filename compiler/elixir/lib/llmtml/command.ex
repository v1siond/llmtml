defmodule Llmtml.Command do
  @moduledoc "The command. It reads the source folder, translates every file and writes the output folder."
  alias Llmtml.{Error, Folder, Names, Source, Translator}

  @usage "Usage: <source folder> <output folder> [--path name=folder]"

  @doc "Runs the command and gives `{:ok, text}` or `{:error, text}`, the text to print."
  def run(arguments) do
    with {:ok, source, output, trigger_paths} <- arguments(arguments, [], %{}),
         :ok <- check_folders(source, output),
         {:ok, folder} <- Folder.read(source, trigger_paths),
         :ok <- check_targets(folder),
         {:ok, names} <- Names.resolve(folder),
         {:ok, files} <- translate(folder, names),
         :ok <- write_all(files, output) do
      {:ok, printed(length(files), folder.left_out)}
    else
      {:error, messages} -> {:error, messages |> List.wrap() |> Enum.uniq() |> Enum.map_join(&"#{&1}\n")}
    end
  end

  defp arguments(["--path", text | rest], folders, paths) do
    case String.split(text, "=", parts: 2) do
      [name, folder] when name != "" and folder != "" ->
        arguments(rest, folders, Map.put(paths, name, String.trim(folder, "/")))

      _other ->
        {:error, @usage}
    end
  end

  defp arguments(["--" <> _ | _], _folders, _paths), do: {:error, @usage}
  defp arguments([folder | rest], folders, paths), do: arguments(rest, [folder | folders], paths)
  defp arguments([], [output, source], paths), do: {:ok, source, output, paths}
  defp arguments([], _folders, _paths), do: {:error, @usage}

  defp check_folders(source, output) do
    [inside, outside] = Enum.map([source, output], &(String.trim_trailing(Path.expand(&1), "/") <> "/"))

    cond do
      not File.dir?(source) ->
        {:error, "#{source} is not a folder"}

      String.starts_with?(inside, outside) or String.starts_with?(outside, inside) ->
        {:error, "the output folder can't hold the source folder or be inside it"}

      not File.dir?(existing(Path.expand(output))) ->
        {:error, "#{output} can't be a folder, because there is a file in its place"}

      true ->
        :ok
    end
  end

  defp existing(path), do: if(File.exists?(path), do: path, else: path |> Path.dirname() |> existing())

  defp check_targets(folder) do
    errors =
      folder.sources
      |> Enum.group_by(&Source.output_path(&1.path), & &1.path)
      |> Enum.sort()
      |> Enum.flat_map(fn {target, [first | others]} ->
        Enum.map(others, &"#{&1}: #{first} is also written to #{target}, rename one of them")
      end)

    if errors == [], do: :ok, else: {:error, errors}
  end

  defp translate(folder, names) do
    found = Enum.map(folder.sources, &translate_file(&1, names))
    errors = for {:error, message} <- found, do: message
    if errors == [], do: {:ok, found}, else: {:error, errors}
  end

  defp translate_file(source, names) do
    {Source.output_path(source.path), Translator.translate(source, names)}
  rescue
    error in Error -> {:error, error.message}
  end

  # Stops at the first file that can't be written.
  defp write_all(files, output), do: Enum.find_value(files, :ok, &write(&1, output))

  defp write({path, text}, output) do
    target = Path.join(output, path)
    File.mkdir_p!(Path.dirname(target))
    File.write!(target, text)
    nil
  rescue
    File.Error -> {:error, "#{path} can't be written in #{output}"}
  end

  defp printed(count, left_out) do
    files = if count == 1, do: "1 file written\n", else: "#{count} files written\n"
    names = Enum.map_join(left_out, &"  #{&1}\n")
    if left_out == [], do: files, else: files <> "Left out, because they hold no llmtml:\n" <> names
  end
end
