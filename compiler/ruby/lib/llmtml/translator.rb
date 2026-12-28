# frozen_string_literal: true

module Llmtml
  # Translates one file into the text of an instruction file.
  class Translator
    STEPS_OPENING = "Carry out these steps in order. Read the condition of a step first: when it is false, skip the " \
                    "step and everything under it. When you can't carry out a step, stop there and report the step and " \
                    "the reason to whoever gave you these instructions."
    EXCEPTIONS_OPENING = "These are the only cases in which a rule above is not mandatory."
    PROPOSED = /\A(?:#{Llmtml.any_case("for each|repeat|return|takes")})(?![\p{L}\p{N}_-])/
    ELSE = /\A#{Llmtml.any_case("else")}(?![\p{L}\p{N}_-]) *(.*)\z/
    ADD_TO = /\A#{Llmtml.any_case("add to")} +(\p{L}[\p{L}\p{N}_ -]*?) *: *(.+)\z/
    NAME_END = %r{(?<=[\p{L}\p{N}_-])(?![\p{L}\p{N}_/-]|\.[\p{L}\p{N}_])}
    AND = / *, *(?:#{Llmtml.any_case("and")} +)?| +#{Llmtml.any_case("and")} +/

    def initialize(names)
      @names = names
      @wording = Wording.new(names.own)
    end

    def translate(source)
      blocks = source.only_defines? ? definitions(source) : program(source)
      "#{["# #{source.title}", *blocks].join("\n\n")}\n"
    end

    private

    # a file of definitions

    # The text of a definition may name what its program loads, so a name the file lacks is looked up in the others.
    def definitions(source)
      others = Scope.new(@names.all, only_as_written: true)
      source.definitions.flat_map do |one|
        scope = others.enter(one, @names.own[source.path])
        ["## #{one.name}", one.statements? ? Markdown.steps(steps(one.lines, scope)) : definition_text(one, scope)]
      end
    end

    # A value of one line can be a command or a path, so only a name in brackets counts in it.
    def definition_text(one, scope)
      first, *others = Reader.lines_of_text(one.lines)
      is_text = one.value? && one.list_items.empty?
      Markdown.text(text_lines([first], scope, value: is_text) + text_lines(others, scope))
    end

    # Each line with its names replaced, followed by its notes.
    def text_lines(lines, scope, value: false)
      lines.flat_map do |line|
        written, notes = text_line(line, scope, value: value)
        [written, *notes]
      end
    end

    def text_line(line, scope, value: false)
      notes = []
      text = @wording.phrase(line.text, line.node, scope, notes, value: value)
      [Line.new(text, @wording.items(line, scope, notes)), notes]
    end

    # a program

    def program(source)
      scope = Scope.new(Names.defined(source), outer: Scope.new(@names.inherited_names(source)), inside: [source])
      groups = source.nodes.slice_when { |one, other| one.content || other.content }
      groups.flat_map { |nodes| section(nodes, source, scope) }
    end

    def section(nodes, source, scope)
      kind = nodes.first.content
      return steps_section(nodes.first.children, scope) if kind == :process
      if %i[rule exception].include?(kind) && source.process?
        raise Error.new(nodes.first, "<#{nodes.first.text}> belongs to a rule, and a process writes its rules under <Process Rules>")
      end
      if kind == :exception && source.content(:rule).none?
        raise Error.new(nodes.first, "<#{nodes.first.text}> belongs to a rule, and this file has no <rule>")
      end
      return content(kind, nodes.first, scope) if kind

      check_outside_process(source, nodes)
      steps_section(nodes, scope)
    end

    def content(kind, node, scope)
      lines = Reader.content_lines(node)
      return [] if kind == :name
      return [Markdown.text(text_lines(lines, scope))] if kind == :description

      openings = { rules: -> { ["## Rules"] }, exception: -> { ["## Exceptions", EXCEPTIONS_OPENING] },
                   rule: -> { ["## Rules", *rule_opening(node, scope)] } }
      [*openings.fetch(kind).call, Markdown.list_with_notes(lines.map { |line| text_line(line, scope) })]
    end

    def rule_opening(node, scope)
      return ["Follow every rule below at all times."] unless scope.find("rule")

      notes = []
      text = Markdown.ended(@wording.phrase("Each of these is <rule>", node, scope, notes))
      notes.empty? ? [text] : [text, Markdown.list(notes)]
    end

    def steps_section(nodes, scope)
      steps = steps(Reader.statements(nodes), scope)
      steps.empty? ? [] : ["## Steps", STEPS_OPENING, Markdown.steps(steps)]
    end

    # statements

    # The steps of a block. A line can add names to the scope for the lines after it.
    def steps(lines, scope)
      after_if = false
      lines.reject { |line| line.node.keyword == "define" }.flat_map do |line|
        names = line.node.keyword == "load" ? @names.loaded_at(line.node) : nil
        if names
          scope.load(*names)
          next []
        end
        other = line.node.value? ? nil : line.text.match(ELSE)
        raise Error.new(line.node, "else has no if above it") if other && !after_if

        found = statement(line, other && other[1], scope)
        condition = Reader.split_condition(other ? other[1] : line.text).last
        after_if = !line.node.value? && condition != ""
        found
      end
    end

    def statement(line, otherwise, scope)
      node = line.node
      return [assignment(node, scope)] if node.value?

      check_statement(node)
      head, condition = Reader.split_condition(otherwise || line.text)
      check_no_list(line) if head == ""
      notes = []
      words = "if #{@wording.condition(condition, node, scope, notes)}" unless condition == ""
      opening = [("otherwise" if otherwise), words].compact.join(", ")
      steps = head == "" ? [] : head(head, line, scope)
      block = steps(Reader.statements(line.children), scope)
      if steps.empty? && (block.empty? || opening == "")
        raise Error.new(node, "nothing is carried out here, write the instruction before if or under the tag")
      end
      return [Step.new(opening, notes, steps + block, true)] unless opening == ""

      # An action can end in a condition of its own, and that one doesn't decide about the block. A step that explains its
      # names has their meaning under it, so the block comes after it.
      return steps + block if steps.last.condition || steps.last.explains

      steps.last.steps += block
      steps
    end

    # Names that are carried out and a condition have no place for a list, so it would be lost.
    def check_no_list(line)
      raise Error.new(line.node, "a list goes with an instruction in words, and this line has none") if line.items.any?
    end

    def check_statement(node)
      raise Error.new(node, "<#{node.text}> holds content and can't be written among statements") if node.content

      proposed = node.tag? && node.text[PROPOSED]
      return unless proposed

      raise Error.new(node, "'#{proposed}' is only proposed in the language, so it has no translation yet")
    end

    # The part of a line before its condition: a list that grows, loaded names, or an instruction in words.
    def head(head, line, scope)
      node = line.node
      add = node.tag? && head.match(ADD_TO)
      return [add_to(add[1], add[2], node, scope)] if add

      said = Reader.without_stop(head)
      parts = said.split(AND, -1)
      meanings = parts.map { |part| scope.find(part) }
      if meanings.all? { |one| one && !one.is_a?(Variable) && (node.tag? || !scope.own?(one)) }
        check_no_list(line)
        found = parts.map { |part| Wording.known(part, node, scope) }
        return found.flat_map { |meaning| carry_out(meaning, node, scope) }
      end

      check_names(head, parts, node, scope) if node.tag?
      leading = node.tag? ? leading_names(said, scope) : []
      return run_each(leading, node, scope) || [sentence("", leading, said, node, scope)] if leading.any?

      [in_words(head, line, scope)]
    end

    # A tag that holds only single words is made of names.
    def check_names(head, parts, node, scope)
      return unless parts.all? { |part| part.match?(/\A[\p{L}\p{N}_-]+\z/) }

      parts.each { |part| Wording.known(part, node, scope) }
      raise Error.new(node, "#{head} holds a variable, and a variable can't be carried out")
    end

    # The names a line begins with, each with its meaning and the words after it.
    #
    # `<reject and close_shop before noon>` has a name in front of each part. In `<reject and call the cook>` only the whole
    # line begins with one.
    def leading_names(head, scope)
      each = head.split(AND, -1).map { |part| leading_name(part, scope) }
      each.all? ? each : [leading_name(head, scope)].compact
    end

    # The longest name that a text begins with, its meaning and the rest, when the name is something to carry out.
    # A name ends where its letters end.
    def leading_name(text, scope)
      ends = text.enum_for(:scan, NAME_END).map { Regexp.last_match.begin(0) }
      size = ends.reverse.find { |count| scope.find(text[0, count]) }
      meaning = size && scope.find(text[0, size])
      [meaning, text[0, size], text[size..]] if carried_out?(meaning)
    end

    def carried_out?(meaning)
      meaning.is_a?(Source) || (meaning.is_a?(Definition) && !meaning.value? && !Wording.concept?(meaning))
    end

    def bare?(words) = words.match?(/\A\.*[ ,:;!?]*\z/)

    # The steps of names that are carried out one by one: processes with their words, as in `<check_stock for the bar>`, and
    # names with nothing but a stop after them. There are none for any other tag.
    def run_each(leading, node, scope)
      return unless leading.all? { |one| one.first.is_a?(Source) } || leading.all? { |one| bare?(one.last) }

      leading.flat_map do |meaning, _name, words|
        next carry_out(meaning, node, scope) unless meaning.is_a?(Source)

        notes = []
        text = bare?(words) ? "" : @wording.phrase(words, node, scope, notes, ends: false)
        [process_with_words(carry_out(meaning, node, scope).first, "carry out #{meaning.title}", text, notes)]
      end
    end

    # The step of a process with the words of its tag after its name, and its description after that. After a path that
    # ends in dots or a slash the description is a note, because one more dot would make another path.
    def process_with_words(step, opening, words, notes)
      description = step.text.delete_prefix(opening)
      if description != "" && Llmtml.path_at_end?(words)
        note = Line.new("Note: #{description[2..]}", [])
        return Step.new(opening + words, [*notes, note, *step.notes], step.steps)
      end
      Step.new(opening + words + description, notes + step.notes, step.steps)
    end

    # `<reject the late order>` keeps its sentence, and what its names mean comes after it. Nothing in the words says if a
    # name is an action or a thing, and this way it reads right for both.
    def sentence(opening, leading, head, node, scope)
      joints = leading.size > 1 ? head.scan(AND) : []
      notes = []
      clauses = {}.compare_by_identity
      words = leading.each_with_index.map do |(meaning, name, rest), index|
        spaced = name.tr("_", " ")
        said = @wording.phrase(rest, node, scope, notes, ends: false)
        clauses[meaning] ||= clause(spaced, carry_out(meaning, node, scope))
        "#{spaced}#{said}#{joints[index]}"
      end
      explained(Reader.without_stop("#{opening}#{words.join}".sub(/[ ,:;]+\z/, "")), notes, clauses.values)
    end

    # What a name means goes in the same line when it is one instruction, and under the line when it has more.
    def clause(name, steps)
      only = steps.first
      is_long = steps.size > 1 || only.condition || only.steps.any? || only.text.end_with?(":")
      return Step.new("#{name} means this:", [], steps) if is_long

      Step.new("#{name} means: #{only.text}", only.notes, [])
    end

    def explained(text, notes, clauses)
      only = clauses.first
      if clauses.size == 1
        return Step.new("#{text}, where #{only.text}", notes + only.notes, only.steps, false, false, true)
      end
      if clauses.any? { |one| one.steps.any? || one.text.match?(/#{SENTENCE_END} /) }
        return Step.new("#{text}, where:", notes, clauses, false, false, true)
      end

      *first, last = clauses.map { |one| Llmtml.without_full_stop(one.text) }
      Step.new("#{text}, where #{first.join(", ")}, and #{last}", notes + clauses.flat_map(&:notes), [], false, false, true)
    end

    def in_words(head, line, scope)
      notes = []
      text = @wording.phrase(head, line.node, scope, notes)
      items = @wording.items(line, scope, notes).map { |item| Line.new(item, []) }
      Step.new(text, items + notes, [], false, @wording.begins_with_value?(head, scope))
    end

    def add_to(name, item, node, scope)
      target = Wording.known(name, node, scope)
      unless target.is_a?(Variable)
        raise Error.new(node, "#{name} is a definition and can't grow, copy it into a list of the program first: " \
                              "my_list = #{name}")
      end

      notes = []
      Step.new("add #{@wording.phrase(item, node, scope, notes, ends: false)} to #{target.name}", notes, [])
    end

    # What a name says when a line carries it out.
    def carry_out(meaning, node, scope)
      raise Error.new(node, "#{node.text} carries itself out without end") if scope.inside?(meaning)
      return [process_step(meaning, scope)] if meaning.is_a?(Source)
      return action_steps(meaning, scope) unless meaning.value?

      notes = []
      [Step.new(@wording.meaning(meaning, node, scope, notes, ends: true), notes, [], false, true)]
    end

    def action_steps(action, scope)
      inner = scope.enter(action, @names.own[action.node.path])
      steps(action.lines, inner).tap do |found|
        note_kind(action, found, scope)
        scope.leave(inner)
      end
    end

    # The kind of an action goes under its first step. An action of one sentence is named by its text.
    def note_kind(action, steps, scope)
      first = steps.first
      return unless first

      is_sentence = steps.size == 1 && first.steps.empty? && !first.text.match?(/\. |:\z/)
      words = is_sentence ? Llmtml.without_full_stop(first.text) : action.name.tr("_", " ")
      @wording.note_kind(action, words, scope, first.notes)
    end

    # One step that holds the description, the rules and the steps of the process.
    def process_step(process, scope)
      inner = scope.enter(process, Names.defined(process))
      step = Step.new("carry out #{process.title}", [], [])
      process.nodes.each { |node| add_part(node, process, step, inner) }
      scope.leave(inner)
      step
    end

    def add_part(node, process, step, scope)
      parts = { nil => -> { add_names(node, process, scope) },
                process: -> { step.steps += steps(Reader.statements(node.children), scope) },
                description: -> { add_description(node, step, scope) },
                rules: -> { add_rules(node, step, scope) } }
      parts[node.content]&.call
    end

    def add_names(node, process, scope)
      check_outside_process(process, [node])
      steps(Reader.statements([node]), scope)
    end

    def add_description(node, step, scope)
      Reader.content_lines(node).each do |written|
        line, notes = text_line(written, scope)
        step.text = "#{Markdown.ended(step.text)} #{Markdown.ended(line.text)}"
        step.notes += line.items.map { |item| Line.new(item, []) } + notes
      end
    end

    def add_rules(node, step, scope)
      Reader.content_lines(node).each do |written|
        line, notes = text_line(written, scope)
        step.notes += [Line.new("Rule: #{line.text}", line.items), *notes]
      end
    end

    # values

    def assignment(node, scope)
      name, value = Reader.assignment(node)
      unless name
        raise Error.new(node, "an instruction written out as text begins with a dash, and a line that continues it " \
                              "goes further in")
      end
      Reader.check_name(name, node) unless value == ""
      raise Error.new(node, "a map is only proposed in the language, so it has no translation yet") if value == ""
      if node.children.any?
        raise Error.new(node.children.first, "nothing can be written under a line that sets a value")
      end

      step = value(name, value, node, scope)
      scope.set(name)
      step
    end

    def value(name, value, node, scope)
      in_brackets = value[/\A<(.*)>\z/, 1]
      text = Llmtml.trim(in_brackets || value)
      meaning = scope.find(text)
      meaning = nil if !in_brackets && scope.own?(meaning)
      notes = []
      items = value_items(meaning, value, node, scope, notes)
      return list_step(name, items, notes) if items

      if meaning.is_a?(Definition) && !meaning.value? && Wording.concept?(meaning)
        return Step.new("set #{name} to #{@wording.concept(meaning, node, scope, notes)}", notes, [])
      end
      if meaning.is_a?(Source) || (meaning.is_a?(Definition) && !meaning.value?)
        return Step.new("set #{name} to the result of this:", [], carry_out(meaning, node, scope))
      end

      # An instruction that begins with a name is read the same as a tag.
      said = Reader.without_stop(text)
      leading = in_brackets && !meaning ? leading_names(said, scope) : []
      if leading.any?
        steps = run_each(leading, node, scope)
        return Step.new("set #{name} to the result of this:", [], steps) if steps

        return sentence("set #{name} to the result of this: ", leading, said, node, scope)
      end

      opening = in_brackets && !meaning ? "set #{name} to the result of this: " : "set #{name} to "
      text = "<#{text}>" if in_brackets && meaning
      Step.new(opening + @wording.phrase(text, node, scope, notes), notes, [])
    end

    # The items of a list that is written here or copied from a definition, or nothing for any other value. A copied list
    # is read with the names of its own file.
    def value_items(meaning, value, node, scope, notes)
      return @wording.value(meaning, node, scope, notes) if meaning.is_a?(Definition) && meaning.list_items.any?

      written = value[/\A\[(.*)\]\z/, 1]&.split(",")&.map { |item| Llmtml.trim(item) }&.reject(&:empty?)
      written&.map { |item| @wording.phrase(item, node, scope, notes, ends: false) }
    end

    def list_step(name, items, notes)
      text = items.empty? ? "make an empty list named #{name}" : "make a list named #{name} with: #{items.join(", ")}"
      Step.new(text, notes, [])
    end

    # checks

    def check_outside_process(source, nodes)
      outside = nodes.find { |node| source.process? && !%w[define load].include?(node.keyword) }
      raise Error.new(outside, "in a process file every statement is written under <process>") if outside
    end
  end
end
