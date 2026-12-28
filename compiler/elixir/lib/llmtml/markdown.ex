defmodule Llmtml.Markdown do
  @moduledoc "Writes lines, lists and numbered steps."
  alias Llmtml.Wording

  @indent "    "

  @doc "One line is written as a paragraph with its list under it, and several lines as a list."
  def text([%{text: text, items: items}]) do
    list = Enum.map_join(items, "\n", &"- #{&1}")
    [text, list] |> Enum.reject(&(&1 == "")) |> Enum.join("\n\n")
  end

  def text(lines), do: list(lines)

  def list(lines), do: lines |> bullets("") |> Enum.join("\n")

  @doc "A list in which every line is followed by its notes, one level deeper."
  def list_with_notes(lines) do
    lines |> Enum.flat_map(fn {line, notes} -> bullets([line], "") ++ bullets(notes, @indent) end) |> Enum.join("\n")
  end

  def steps(steps), do: steps |> numbered("") |> Enum.join("\n")

  @doc "The text with a period, unless it already ends or ends in a slash, which belongs to a path."
  def ended(text), do: if(text =~ ~r/[.!?:\/\\]$/, do: text, else: text <> ".")

  defp bullets(lines, indent) do
    Enum.flat_map(lines, fn line ->
      ["#{indent}- #{line.text}" | Enum.map(line.items, &"#{indent}#{@indent}- #{&1}")]
    end)
  end

  defp numbered(steps, indent) do
    steps
    |> Enum.map(&on_one_line/1)
    |> Enum.with_index(1)
    |> Enum.flat_map(fn {step, number} ->
      text =
        if step.as_written, do: ended(step.text), else: step.text |> ended() |> Wording.first_letter(&String.upcase/1)

      deeper = indent <> @indent
      ["#{indent}#{number}. #{text}" | bullets(step.notes, deeper)] ++ numbered(step.steps, deeper)
    end)
  end

  # A condition with one instruction reads as one sentence.
  defp on_one_line(%{condition: true, steps: [%{condition: false} = only]} = step),
    do: %{only | text: "#{step.text}: #{only.text}", notes: step.notes ++ only.notes, as_written: false}

  defp on_one_line(%{condition: true} = step), do: %{step | text: "#{step.text}:"}
  defp on_one_line(step), do: step
end
