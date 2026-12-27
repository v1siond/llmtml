# frozen_string_literal: true

# The data the compiler works on: lines, definitions, files and the meanings a name can have.
module Llmtml
  # One line of a file, with the lines indented under it. `text` leaves out the brackets of a tag and the dash of a
  # line of text.
  Node = Struct.new(:path, :line, :type, :text, :children) do
    # What a tag holds, when it is one of the tags that hold content.
    def content = tag? ? CONTENT[Llmtml.key(text)] : nil

    # The first word of a tag.
    def keyword = tag? ? text.split(/ /, 2).first.to_s.downcase : nil

    def tag? = type == :tag
    def dash? = type == :dash
    def plain? = type == :plain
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
    def place = "the variable #{name}"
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
  def self.key(name) = trim(name).gsub(/[ _]+/, "_").downcase

  # Inside a line the only white space is the space.
  def self.trim(text) = text.gsub(/\A +| +\z/, "")

  def self.walk(nodes) = nodes.flat_map { |node| [node, *walk(node.children)] }

  def self.output_path(path) = "#{path.delete_suffix(File.extname(path))}.md"
end
