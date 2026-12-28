# frozen_string_literal: true

# The data the compiler works on: lines, definitions, files and the meanings a name can have.
module Llmtml
  # One line of a file, with the lines indented under it. `text` leaves out the brackets of a tag and the dash of a
  # line of text.
  Node = Struct.new(:path, :line, :type, :text, :children) do
    # What a tag holds, when it is one of the tags that hold content.
    def content = tag? ? CONTENT[Llmtml.key(text)] : nil

    # The first word of a tag.
    def keyword = tag? ? Llmtml.small(text.split(/ /, 2).first.to_s) : nil

    def tag? = type == :tag
    def dash? = type == :dash
    def plain? = type == :plain

    # Says whether it can be `name = value`. A `:set` line sets a value inside an action.
    def value? = %i[plain set].include?(type)
  end

  CONTENT = {
    "hook_name" => :name, "process_name" => :name, "rule_name" => :name,
    "hook_description" => :description, "process_description" => :description, "rule_description" => :description,
    "process_rules" => :rules, "rule" => :rule, "exception" => :exception, "process" => :process
  }.freeze

  # A line written under a tag, with its list and the block under it.
  Entry = Struct.new(:node, :text, :items, :children)

  # A name that is set while the program runs.
  Variable = Struct.new(:name) do
    def place = "the variable #{Llmtml.key(name)}"
  end

  # A name that two programs give different meanings, so a file they share can't pick one.
  Conflict = Struct.new(:places) do
    def place = places.join(", ")
  end

  # A fault in a program. It stops the file it is in, and the command prints it with the file and the line.
  class Error < StandardError
    def initialize(node, text) = super("#{node.path}:#{node.line}: #{text}")
  end

  # Names ignore case, and a space is the same as an underscore.
  def self.key(name) = small(trim(name).gsub(/[ _]+/, "_"))

  # The text in small letters. We don't leave this to the language, because each one ignores case in its own way. For us
  # two letters are the same one only when each is the capital or the small letter of the other, so İ, ß and ς are the
  # same as no other letter.
  def self.small(text) = text.chars.map { |letter| small_letter(letter) }.join

  # A dot after a space, a slash or another dot belongs to a path, as in `../..` and `git add .`,
  # and so do two dots, as in `git diff main..`.
  FULL_STOP = %r{(?<=[^ /\\.])(?:\.(?!\.)|\.{3,})}
  SENTENCE_END = /(?:#{FULL_STOP}|[!?])/

  def self.without_full_stop(words) = words.sub(/#{FULL_STOP}\z/, "")

  # True when the text ends in a path that ends in a slash or in dots. A full stop after it would make another path.
  def self.path_at_end?(words) = words.end_with?(".", "/", "\\")

  # A pattern that finds the words in small letters and in capitals.
  def self.any_case(words)
    words.chars.map { |letter| [small_letter(letter), capital(letter)].uniq }
         .map { |cases| cases.one? ? cases.first : "[#{cases.join}]" }.join
  end

  def self.small_letter(letter) = letter.downcase.upcase == letter ? letter.downcase : letter

  def self.capital(letter) = letter.upcase.downcase == letter ? letter.upcase : letter

  # Inside a line the only white space is the space.
  def self.trim(text) = text.gsub(/\A +| +\z/, "")

  def self.walk(nodes) = nodes.flat_map { |node| [node, *walk(node.children)] }

  def self.output_path(path) = "#{path.delete_suffix(File.extname(path))}.md"
end
