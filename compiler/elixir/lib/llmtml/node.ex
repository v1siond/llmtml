defmodule Llmtml.Node do
  @moduledoc """
  One line of a file, with the lines indented under it. `text` leaves out the brackets of a tag and the dash of
  a line of text. A `:set` line sets a value inside an action.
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
  def keyword(%{type: :tag, text: text}), do: text |> String.split(" ", parts: 2) |> hd() |> small()
  def keyword(_node), do: nil

  @doc "Names ignore case, and a space is the same as an underscore."
  def key(name), do: name |> String.trim(" ") |> String.replace(~r/[ _]+/, "_") |> small()

  @doc """
  The text in small letters. We don't leave this to the language, because each one ignores case in its own way. For
  us two letters are the same one only when each is the capital or the small letter of the other, so İ, ß and ς
  are the same as no other letter.
  """
  def small(text), do: for(<<letter::utf8 <- text>>, into: "", do: small_letter(<<letter::utf8>>))

  @doc """
  A pattern that finds a full stop. A dot after a space, a slash or another dot belongs to a path, as in `../..` and `git add .`,
  and so do two dots, as in `git diff main..`.
  """
  def full_stop, do: ~S"(?<=[^ /\\.])(?:\.(?!\.)|\.{3,})"

  @doc "A pattern that finds the end of a sentence."
  def sentence_end, do: "(?:#{full_stop()}|[!?])"

  def without_full_stop(text), do: String.replace(text, ~r/#{full_stop()}$/u, "")

  @doc "True when the text ends in a path that ends in a slash or in dots. A full stop after it would make another path."
  def path_at_end?(text), do: text =~ ~r/[.\/\\]$/

  @doc "A pattern that finds the words in small letters and in capitals."
  def any_case(words), do: for(<<letter::utf8 <- words>>, into: "", do: both_cases(<<letter::utf8>>))

  defp both_cases(letter) do
    case Enum.uniq([small_letter(letter), capital(letter)]) do
      [only] -> only
      [small, capital] -> "[#{small}#{capital}]"
    end
  end

  defp small_letter(letter), do: paired(letter, String.downcase(letter), &String.upcase/1)
  defp capital(letter), do: paired(letter, String.upcase(letter), &String.downcase/1)

  defp paired(letter, other, back), do: if(back.(other) == letter, do: other, else: letter)

  def walk(nodes), do: Enum.flat_map(nodes, &[&1 | walk(&1.children)])
end
