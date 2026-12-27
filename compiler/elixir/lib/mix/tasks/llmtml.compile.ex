defmodule Mix.Tasks.Llmtml.Compile do
  @shortdoc "Translates a folder of llmtml into a folder of instruction files"
  @moduledoc """
  Translates a folder of llmtml into a folder of instruction files.

      mix llmtml.compile <source folder> <output folder> [--path name=folder]
  """
  use Mix.Task

  @impl true
  def run(arguments), do: arguments |> Llmtml.Command.run() |> finish()

  defp finish({:ok, text}), do: IO.write(text)

  defp finish({:error, text}) do
    IO.write(:stderr, text)
    exit({:shutdown, 1})
  end
end
