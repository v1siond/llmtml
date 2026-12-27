defmodule Llmtml.Error do
  @moduledoc "A fault in a program. It stops the file it is in, and the command prints it with the file and the line."
  defexception [:message]

  @impl true
  def exception({%{path: path, line: line}, text}), do: %__MODULE__{message: "#{path}:#{line}: #{text}"}
end
