# frozen_string_literal: true

module Llmtml
  # A line of the output with its list. A note also holds the place of the meaning it belongs to.
  Line = Struct.new(:text, :items, :place)

  # With `as_written` the text keeps a small letter at the beginning.
  Step = Struct.new(:text, :notes, :steps, :condition, :as_written, :explains)

  # Writes lines, lists and numbered steps.
  module Markdown
    INDENT = " " * 4

    module_function

    # One line is written as a paragraph with its list under it, and several lines as a list.
    def text(lines)
      return list(lines) if lines.size > 1

      [lines.first.text, lines.first.items.map { |item| "- #{item}" }.join("\n")].reject(&:empty?).join("\n\n")
    end

    def list(lines) = bullets(lines, "").join("\n")

    # A list in which every line is followed by its notes, one level deeper.
    def list_with_notes(lines)
      lines.flat_map { |line, notes| bullets([line], "") + bullets(notes, INDENT) }.join("\n")
    end

    def steps(found) = numbered(found, "").join("\n")

    # The text with a period, unless it already ends or ends in a slash, which belongs to a path.
    def ended(words) = words.match?(%r{[.!?:/\\]\z}) ? words : "#{words}."

    # The text with its first letter changed.
    def first_letter(words, change) = words[0].to_s.public_send(change) + words[1..].to_s

    def bullets(lines, indent)
      lines.flat_map { |line| ["#{indent}- #{line.text}", *line.items.map { |item| "#{indent}#{INDENT}- #{item}" }] }
    end

    def numbered(found, indent)
      found.map { |step| on_one_line(step) }.each.with_index(1).flat_map do |step, number|
        text = step.as_written ? ended(step.text) : first_letter(ended(step.text), :upcase)
        ["#{indent}#{number}. #{text}",
         *bullets(step.notes, indent + INDENT), *numbered(step.steps, indent + INDENT)]
      end
    end

    # A condition with one instruction reads as one sentence.
    def on_one_line(step)
      return step unless step.condition

      single = step.steps.first
      return Step.new("#{step.text}:", step.notes, step.steps) if step.steps.size != 1 || single.condition

      Step.new("#{step.text}: #{single.text}", step.notes + single.notes, single.steps)
    end
  end
end
