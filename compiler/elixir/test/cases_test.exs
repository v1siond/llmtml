defmodule Llmtml.CasesTest do
  @moduledoc """
  Runs the command on every case in compiler/cases and compares what it writes and prints, byte for byte.
  The README of that folder says what a case holds.
  """
  use ExUnit.Case

  @cases Path.expand("../../cases", __DIR__)
  @moduletag timeout: 300_000

  # A test that is stopped halfway stays in the folder of its case, and the next one would write its files there.
  setup do
    folder = File.cwd!()
    on_exit(fn -> File.cd!(folder) end)
  end

  for name <- @cases |> File.ls!() |> Enum.sort(), File.dir?(Path.join(@cases, name)) do
    @tag :tmp_dir
    test name, %{tmp_dir: folder} do
      case_folder = Path.join(@cases, unquote(name))
      output = Path.join(folder, "output")
      expected = {File.read!(Path.join(case_folder, "printed.txt")), files(Path.join(case_folder, "expected"))}

      # The second run writes over the first one and must change nothing.
      for _run <- 1..2 do
        {_result, printed} = File.cd!(case_folder, fn -> case_folder |> arguments(output) |> Llmtml.Command.run() end)
        assert {printed, files(output)} == expected
      end
    end
  end

  defp arguments(case_folder, output) do
    path = Path.join(case_folder, "arguments.txt")
    text = if File.exists?(path), do: File.read!(path), else: "source\n{output}\n"
    text |> String.replace("{output}", output) |> String.split("\n", trim: true)
  end

  defp files(folder) do
    for path <- Path.wildcard(Path.join(folder, "**")), File.regular?(path), into: %{} do
      {Path.relative_to(path, folder), File.read!(path)}
    end
  end
end
