# frozen_string_literal: true

module Llmtml
  # What `<define name>` says. `lines` are the lines written under it.
  Definition = Struct.new(:name, :node, :lines, :kind) do
    def place = "#{node.path}:#{node.line}"

    # A value is written without a dash. A placeholder is a value however it is written.
    def value? = lines.first.node.plain? || placeholder?

    def placeholder? = lines.first.text.match?(/\A\{[^{}]*\}\z/)

    # The items of a value that is a list. A list of one line is written in square brackets or with a space after each
    # comma, so the commas of a command make no list. A placeholder is never a list.
    def list_items
      first = lines.first
      return [] if !value? || placeholder?
      return first.items if first.items.any?

      inside = first.text[/\A\[(.*)\]\z/, 1]
      return [] if first.text.include?("`") || !(inside || first.text.match?(/\A[^,]+(?:, [^,]*)+,?\z/))

      (inside || first.text).split(",", -1).map { |item| Llmtml.trim(item) }.reject(&:empty?)
    end

    # Says whether it holds statements of its own: a tag, a value, or a condition with a block under it, also when they are
    # under one of its lines. They don't fit inside a sentence, so such a definition is only carried out.
    def statements? = lines.any? { |line| statement?(line) }

    private

    def statement?(line)
      return true if %i[tag set].include?(line.node.type)
      return false if line.children.empty?

      Reader.split_condition(line.text).last != "" || Reader.statements(line.children).any? { |one| statement?(one) }
    end
  end

  # One file of the source folder, read into lines and definitions.
  Source = Struct.new(:path, :nodes, :definitions) do
    def place = path

    def content(kind) = nodes.select { |node| node.content == kind }

    def process? = content(:process).any?

    # The name the file gives itself, or its file name.
    def title
      names = content(:name).flat_map { |node| Reader.entries(node) }.flat_map { |line| [line.text, *line.items] }
      names.empty? ? file_name : Llmtml.trim(names.join(" "))
    end

    def file_name = File.basename(path, ".*")

    # Says whether the file only defines names for other files.
    def only_defines? = nodes.all? { |node| %w[define load].include?(node.keyword) }
  end

  # Reads the text of a file into lines with their blocks, and into the names it defines.
  #
  # A line ends with a line feed, a carriage return or both. A tab goes to the next fourth column, so inside a line the
  # only white space is the space.
  module Reader
    KEYWORDS = Llmtml.any_case("add to|define|else|if|load|start|for each|repeat|return|takes").freeze
    RESERVED = /\A(?:#{KEYWORDS})(?![\p{L}\p{N}_-])/
    IF = /(?<![\p{L}\p{N}_-])#{Llmtml.any_case("if")}(?![\p{L}\p{N}_-])/
    OPENING = /\A<(?:#{Llmtml.any_case("define|load")}) [^<>]+>/
    LOAD = /\A#{Llmtml.any_case("load")} +(.+) +#{Llmtml.any_case("from")} +(.+)\z/
    LOST = "only plain lines can be written in a list or under a line that continues another one"
    NOT_CONTINUED = {
      set: "nothing can be written under a line that sets a value",
      tag: "an instruction written out as text begins with a dash, and a line that continues it goes further in"
    }.freeze
    AS = / +#{Llmtml.any_case("as")} +/

    module_function

    def read(path, text)
      nodes = tree(lines(text).each_with_index.filter_map { |line, index| node(path, index + 1, line) })
      nodes.each { |node| find_values(node) }
      nodes.each { |node| check_content(node) }
      Source.new(path, nodes, definitions(nodes))
    end

    def check_content(node)
      return if node.content.nil?
      return content_lines(node) unless node.content == :process

      raise Error.new(node, "<#{node.text}> has nothing written under it") if node.children.empty?
    end

    # A Markdown file belongs to llmtml when its first line, comments aside, is a definition or a load.
    def llmtml?(text)
      first = lines(text).map { |line| Llmtml.trim(line) }.find { |line| line != "" && !line.start_with?("#") }
      first.to_s.match?(OPENING)
    end

    def lines(text) = text.split(/\r\n|\r|\n/, -1).map { |line| expand_tabs(line) }

    def expand_tabs(line)
      *before, last = line.split("\t", -1)
      before.map { |part| part + (" " * (4 - (part.length % 4))) }.join + last.to_s
    end

    # The line with its indentation, or nothing for an empty line and a comment.
    def node(path, number, raw)
      line = raw.sub(/ +\z/, "").sub(/( {2,}|(?<=>) +)# .*\z/, "")
      text = Llmtml.trim(line)
      return if text == "" || text.start_with?("#")

      [line[/\A */].length, typed(path, number, text)]
    end

    def typed(path, number, text)
      return Node.new(path, number, :dash, Llmtml.trim(text[2..]), []) if text.start_with?("- ")
      return Node.new(path, number, :plain, text, []) unless text.start_with?("<")

      node = Node.new(path, number, :tag, Llmtml.trim(text[1...-1].to_s), [])
      check_brackets(text, node)
      node
    end

    def check_brackets(text, node)
      raise Error.new(node, "a tag has no closing tag, its block ends with its indentation") if text.start_with?("</")

      # With a space on both sides `<` and `>` are comparisons, the same rule as the syntax highlight in vscode/.
      marks = text.gsub(/(?<= )[<>]=?(?= )/, ".").chars
      depth = 0
      closed_at = marks.index { |mark| (depth += { "<" => 1, ">" => -1 }.fetch(mark, 0)).zero? }
      raise Error.new(node, "a tag is not closed on its line") unless closed_at
      return if closed_at == marks.size - 1

      raise Error.new(node, "there is text after the tag, write the instruction as a line that begins with a dash")
    end

    def tree(indented)
      roots = []
      blocks = [[-1, roots]]
      indented.each do |indent, node|
        blocks.pop while blocks.last.first >= indent
        blocks.last.last << node
        blocks << [indent, node.children]
      end
      with_lists(roots)
    end

    # A list can also begin right under its line, without going further in.
    def with_lists(nodes)
      found = []
      rest = nodes.dup
      while (node = rest.shift)
        node.children.replace(with_lists(node.children))
        node.children.concat(rest.shift(list_length(rest))) while node.dash? && list_length(rest).positive?
        found << node
      end
      found
    end

    # How many lines a list takes from its [ to its ], or 0 when none begins here.
    def list_length(nodes)
      return 0 unless nodes.first&.plain? && nodes.first.text == "["

      last = nodes.index { |node| !node.plain? || node.text == "]" }
      last && nodes[last].plain? ? last + 1 : 0
    end

    # Finds the lines that set a value inside an action. An action is a definition with a dash or a tag, and in any other
    # definition such a line is text.
    def find_values(node)
      return unless [nil, :process].include?(node.content)

      check_values(node) if node.dash?
      is_action = node.keyword == "define" && !node.children.all?(&:plain?)
      node.children.each do |child|
        child.type = :set if is_action && assignment(child)
        find_values(child)
      end
    end

    def check_values(node)
      in_list = false
      with_plain_lines(node).drop(1).each do |line|
        in_list = line.text == "[" if ["[", "]"].include?(line.text)
        next if in_list || !line.text.match?(/\A\p{L}[\p{L}\p{N}_-]* *=(?!=)/)

        raise Error.new(line, "name = value sets nothing under a line with a dash, write it in the column of that dash")
      end
    end

    def definitions(nodes)
      found = Llmtml.walk(nodes).select { |node| node.keyword == "define" }.map { |node| definition(node) }
      found.each_with_object({}) do |one, seen|
        first = seen[Llmtml.key(one.name)]
        raise Error.new(one.node, "#{one.name} is already defined at line #{first.node.line}") if first

        seen[Llmtml.key(one.name)] = one
      end
      found
    end

    def definition(node)
      name = Llmtml.trim(node.text.delete_prefix(node.text[0, "define".length]))
      check_name(name, node)
      Definition.new(name, node, entries(node))
    end

    # Stops at a name that the language doesn't allow, wherever a line introduces it.
    def check_name(name, node)
      unless name.match?(/\A\p{L}[\p{L}\p{N}_ -]*\z/)
        raise Error.new(node, "'#{name}' can't be a name, a name begins with a letter and holds letters, digits, " \
                              "_ and -")
      end
      return unless name.match?(RESERVED)

      raise Error.new(node, "'#{name}' begins with a keyword of the language, so it can't be a name")
    end

    # The lines written under a tag. A line with no dash continues the line above it, and [ ] holds a list.
    def entries(node)
      found = []
      in_list = false
      node.children.flat_map { |child| with_plain_lines(child) }.each do |child|
        next found << entry(child) unless child.plain?

        reason = NOT_CONTINUED[found.last&.node&.type]
        raise Error.new(child, reason) if reason

        block = child.children.find { |one| !one.plain? }
        raise Error.new(block, LOST) if block && (found.any? || child.text == "[")

        found << entry(child).tap { |line| line.text = "" } if found.empty?
        next in_list = child.text == "[" if ["[", "]"].include?(child.text)
        next found.last.items << Llmtml.trim(child.text.sub(/,+\z/, "")) if in_list

        found.last.text = Llmtml.trim("#{found.last.text} #{child.text}")
      end
      return found unless found.empty? || (found.first.text == "" && found.first.items.empty?)

      raise Error.new(node, "<#{node.text}> has nothing written under it")
    end

    def with_plain_lines(node)
      return [node] if node.tag?

      [node, *node.children.select(&:plain?).flat_map { |child| with_plain_lines(child) }]
    end

    def entry(node) = Entry.new(node, node.text, [], node.children.reject { |child| !node.tag? && child.plain? })

    # The entries of a text that is read, where a line under another line is one more line of the text.
    def lines_of_text(found)
      found.flat_map do |line|
        [Entry.new(line.node, line.text, line.items, []), *lines_of_text(statements(line.children))]
      end
    end

    # The lines under a tag that holds text, such as a description or a rule. Each one begins with a dash.
    def content_lines(node)
      found = lines_of_text(entries(node))
      other = found.find { |line| line.node.type != :dash }
      raise Error.new(other.node, "<#{node.text}> holds text, and every line of it begins with a dash") if other

      found
    end

    # The lines of a block that is carried out.
    def statements(nodes)
      nodes.map do |node|
        node.dash? ? entries(Node.new(node.path, node.line, node.type, node.text, [node])).first : entry(node)
      end
    end

    # What comes before `if`, and the condition, which runs to the end of the line. An `if` inside quotes or backticks
    # begins no condition.
    def split_condition(text)
      start = mask_quoted(text).index(IF)
      return [Llmtml.trim(text), ""] unless start

      [Llmtml.trim(text[0...start]).sub(/[ ,]+\z/, ""),
       without_stop(Llmtml.trim(text[(start + 2)..]).sub(/[ ?:]+\z/, ""))]
    end

    # The text without the mark that ends a sentence. The dots of a path stay.
    def without_stop(text) = text.sub(/(?<=[\p{L}\p{N}_)"'`>])[.!]+\z/, "")

    # The text with everything in quotes or backticks covered, at the same positions.
    def mask_quoted(text) = text.gsub(/"[^"]*"|`[^`]*`/) { |quoted| "." * quoted.length }

    # The names and the path of a load tag, or nothing when the tag holds none.
    def load_parts(node)
      parts = node.keyword == "load" ? node.text.match(LOAD) : nil
      parts && [parts[1].split(",", -1).map { |name| load_item(name) }, parts[2]]
    end

    def load_item(text)
      name, new_name = Llmtml.trim(text).split(AS, 2)
      [name.to_s, new_name]
    end

    # The name and the value of `name = value`.
    def assignment(node)
      parts = node.value? ? node.text.match(/\A(\p{L}[\p{L}\p{N}_ -]*?) *=(?!=) *(.*)\z/) : nil
      parts && [parts[1], parts[2]]
    end
  end
end
