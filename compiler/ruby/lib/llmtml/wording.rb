# frozen_string_literal: true

module Llmtml
  # Puts the meaning of a name in place of the name, inside a sentence or a condition.
  #
  # Every method gets the notes of the line so far and adds to them. A note is what a meaning says beyond the sentence
  # that fits in the line.
  class Wording
    DETERMINERS = Llmtml.any_case(
      "a|an|the|every|each|any|no|this|that|these|those|another|some|my|your|his|her|its|our|their"
    ).freeze
    WORD = '\p{L}\p{N}_'
    ARTICLE = /\A(?:#{Llmtml.any_case("an?|the")}) +/
    A_THING = /\A#{Llmtml.any_case("an?")} +/
    TRUTH = /\A#{Llmtml.any_case("true (?:when|if)")} +/
    AND_OR = /(?<![#{WORD}-])(?:#{Llmtml.any_case("and|or")})(?![#{WORD}-])/
    OPERATOR = /( *, *(?:(?:#{Llmtml.any_case("and|or")}) +)?| +(?:#{Llmtml.any_case("and|or")}) +)/
    NOT = Llmtml.any_case("not").freeze
    SINGLE_WORD = /\A(?:#{NOT} +)?(\p{L}[#{WORD}-]*)\z/
    THIS_IS_A = /\A *#{Llmtml.any_case("this is")} +(#{NOT} +)?#{Llmtml.any_case("an?")} +(\p{L}[#{WORD} -]*)\z/
    WHOLE_SIDE = /\A *(#{NOT} +)?<?(\p{L}[#{WORD} -]*?)>? *\z/
    VOWEL = /\A(?:#{Llmtml.any_case("a|e|i|o|u")})/
    VALUE_PATTERN = /<(?<brackets>\p{L}[^<>]*)>/
    UNDERSCORED = "(?<underscored>(?<![#{WORD}/.-])\\p{L}[#{WORD}-]*_[#{WORD}-]*" \
                  "(?![#{WORD}/-]|\\.[#{WORD}]))".freeze
    # One word that follows `if` and is no name. The page on names writes `if exist`.
    PLAIN_CONDITIONS = %w[exist exists].freeze

    # `own` holds the names of every file, for the definitions written in it.
    def initialize(own)
      @own = own
    end

    # The meaning of a name, or an error when it has none or more than one.
    def self.known(name, node, scope)
      meaning = scope.find(name)
      raise Error.new(node, "#{name} was never loaded or defined above this line") unless meaning
      return meaning unless meaning.is_a?(Conflict)

      raise Error.new(node, "#{name} has more than one meaning here, load it in this file: #{meaning.place}")
    end

    # The text with every name replaced. Without `ends` something follows the text, so a long meaning is cut to its
    # first sentence. With `value` only a name in brackets is a name, because the text is a command or a path.
    def phrase(text, node, scope, notes, ends: true, value: false)
      pattern = value ? VALUE_PATTERN : name_pattern(scope)
      done = +""
      position = 0
      while (match = pattern.match(text, position))
        done << text[position...match.begin(0)]
        words = replacement(match, node, scope, notes, ends)
        position = match.end(0) + repeated_noun(words, match) + extra_stop(words, match.post_match)
        done << (words == match[0] ? words : fitted_in(words, match, scope))
      end
      done + text[position..]
    end

    # The meaning as part of a sentence. What doesn't fit in the sentence goes to the notes.
    def meaning(meaning, node, scope, notes, ends:)
      return "the process #{meaning.title} (#{Llmtml.output_path(meaning.path)})" if meaning.is_a?(Source)

      return value(meaning, node, scope, notes).join(", ") if meaning.value?

      check_usable(meaning, node, scope)
      inner = scope.enter(meaning, @own[meaning.node.path])
      first, *others = Reader.lines_of_text(meaning.lines)
      if ends && others.empty? && first.items.empty?
        words = phrase(first.text, first.node, inner, notes)
        note_kind(meaning, Llmtml.without_full_stop(words), scope, notes)
        return words
      end

      sentence, rest = first_sentence(first.text)
      # The list goes to a note, so the colon that opened it goes too.
      sentence = sentence.sub(/:+\z/, "") if first.items.any?
      words = phrase(sentence, first.node, inner, notes, ends: false)
      lines = [Entry.new(first.node, rest, first.items, []), *others]
      note_rest(meaning, lines, inner, notes) unless noted?(notes, meaning)
      note_kind(meaning, Llmtml.without_full_stop(words), scope, notes)
      words
    end

    # Says whether a definition is a concept that a value can hold: a thing, or something that is true or false.
    def self.concept?(one)
      text = one.lines.first.text
      !one.statements? && (text.match?(A_THING) || text.match?(TRUTH))
    end

    # What a value holds when it is a concept.
    def concept(one, node, scope, notes)
      words = Markdown.first_letter(Llmtml.without_full_stop(meaning(one, node, scope, notes, ends: false)), :downcase)
      words.match?(TRUTH) ? "#{words}, and to false when it isn't" : words
    end

    # What a value holds: its items, or its text as the only one. Everything else written with it goes to the notes.
    def value(one, node, scope, notes)
      check_usable(one, node, scope)
      inner = scope.enter(one, @own[one.node.path])
      first, *others = Reader.lines_of_text(one.lines)
      items = one.list_items
      parts = items.map { |item| phrase(item, first.node, inner, notes, ends: false) }
      parts = [phrase(first.text, first.node, inner, notes, value: true)] if items.empty?
      note_rest(one, [beside(first, items), *others], inner, notes) unless noted?(notes, one)
      note_kind(one, parts.join(", "), scope, notes)
      parts
    end

    # Adds what the kind of a definition says about it. One line says it once for each thing.
    def note_kind(one, words, scope, notes)
      kind = one.kind
      return if kind.nil?

      both = "#{one.place} is #{kind.place}"
      return if notes.any? { |note| note.place == both }

      inner = scope.enter(kind, @own[kind.node.path]).as_condition(false)
      lines = Reader.lines_of_text(kind.lines)
      whole = lines.map { |line| phrase(line.text, line.node, inner, notes) }.join(" ")
      items = lines.flat_map { |line| items(line, inner, notes) }
      notes << Line.new("Note: #{words} is #{whole}", items, both)
    end

    # Says whether a line opens with a value, which can be a command or a path and keeps its small letter.
    def begins_with_value?(text, scope)
      match = name_pattern(scope).match(text)
      return false if match.nil? || match.begin(0) != 0 || match["determiner"]

      written = written_name(match)
      return false unless written && value?(scope.find(written))

      !match["brackets"].nil? || !(in_path?(match, scope) || plain_word?(scope.find(written), written, scope))
    end

    # The items of the list under a line, with their names replaced.
    def items(entry, scope, notes) = entry.items.map { |item| phrase(item, entry.node, scope, notes) }

    # The words of a condition. A name that is a whole condition, or a whole side of `and` and `or`, becomes a statement,
    # such as "this is an order that arrived after closing time".
    def condition(text, node, scope, notes)
      scope = scope.as_condition(true)
      word = text[SINGLE_WORD, 1]
      Wording.known(word, node, scope) if word && !PLAIN_CONDITIONS.include?(Llmtml.small(word))
      position = 0
      after_name = false
      sides = Reader.mask_quoted(text).split(OPERATOR, -1)
      sides.each_with_index.map do |masked, index|
        part = text[position, masked.length]
        position += masked.length
        next part if index.odd?

        # "you're a cook or waiter": the side after `or` leans on the words before it, so it is a statement only when its
        # meaning is one that can be true.
        stated = stated(part, after_name, index < sides.size - 1, node, scope, notes)
        after_name = ends_with_name?(part, scope) if stated.nil?
        stated || phrase(part, node, scope, notes, ends: false)
      end.join
    end

    private

    def name_pattern(scope)
      words = scope.plain_names.map { |name| any_name(name) }.join("|")
      name = words == "" ? "" : "(?<name>(?<![#{WORD}-])(?:#{words})(?![#{WORD}-]|\\.[#{WORD}]))|"
      determiner = "(?:(?<![#{WORD}-])(?<determiner>#{DETERMINERS}) +)?"
      /(?<code>`[^`]*`)|#{determiner}(?:<(?<brackets>\p{L}[^<>]*)>|#{name}#{UNDERSCORED})/
    end

    def any_name(name) = name.split("_", -1).map { |word| Llmtml.any_case(Regexp.escape(word)) }.join("[ _]+")

    def written_name(match) = match.named_captures.values_at("brackets", "name", "underscored").compact.first

    def value?(meaning) = meaning.is_a?(Definition) && meaning.value?

    # A path that ends in dots or a slash needs no full stop after it, because one more dot would make another path.
    def extra_stop(words, rest) = Llmtml.path_at_end?(words) && rest.match?(/\A\.(?![#{WORD}.])/) ? 1 : 0

    # The meaning with the letter and the brackets it needs in its place. A value keeps its first letter.
    def fitted_in(words, match, scope)
      is_value = match.named_captures["determiner"].nil? && value?(scope.find(written_name(match)))
      words = sentence_case(words, match.pre_match) unless is_value
      # In "no guest who eats and pays" the brackets begin after `no`. An article is a part of the meaning.
      word = match.named_captures["determiner"] || "a"
      begins = %w[a an].include?(Llmtml.small(word)) ? 0 : word.length + 1
      words[0...begins] + in_brackets(words[begins..], scope)
    end

    # A condition reads another way when a meaning brings its own `and` or `or`, so that meaning stays together.
    def in_brackets(words, scope)
      return words unless scope.in_condition

      Reader.mask_quoted(words).gsub(/\([^()]*\)/, "").match?(AND_OR) ? "(#{words})" : words
    end

    def replacement(match, node, scope, notes, ends)
      found = match.named_captures
      brackets = found["brackets"]
      written = written_name(match)
      return match[0] if written.nil? || (!brackets && in_path?(match, scope))

      meaning = Wording.known(written, node, scope)
      return match[0] if !brackets && plain_word?(meaning, written, scope)
      if meaning.is_a?(Variable)
        return after_determiner(found["determiner"], apart(match, "the value of #{meaning.name}"), false)
      end

      ends &&= match.post_match.match?(/\A[ .!?]*\z/)
      words = meaning(meaning, node, scope, notes, ends: ends)
      words = Llmtml.without_full_stop(words) if !value?(meaning) && (match.post_match != "" || !ends)
      after_determiner(found["determiner"], words, value?(meaning))
    end

    def check_usable(definition, node, scope)
      raise Error.new(node, "the definition of #{definition.name} uses itself") if scope.inside?(definition)
      return unless definition.statements?

      raise Error.new(node, "#{definition.name} holds statements, so it is used only in a tag that begins with its " \
                            "name")
    end

    # What the first line has besides the value: the text over a list, or the list under a placeholder.
    def beside(first, items)
      over = items.any? && first.items.any? ? first.text.sub(/:+\z/, "") : ""
      Entry.new(first.node, over, items.any? ? [] : first.items, [])
    end

    def note_rest(definition, lines, inner, notes)
      inner = inner.as_condition(false)
      lines.reject { |line| line.text == "" && line.items.empty? }.each do |line|
        words = phrase(line.text, line.node, inner, notes)
        items = items(line, inner, notes)
        notes << Line.new("Note: #{words == "" ? "this list goes with it:" : words}", items, definition.place)
      end
    end

    def noted?(notes, definition) = notes.any? { |note| note.place == definition.place }

    # A variable keeps its name, a placeholder is used in brackets or with its underscore, and a definition or a process
    # may use its own name as an ordinary word.
    def plain_word?(meaning, written, scope)
      return true if meaning.is_a?(Variable)

      scope.own?(meaning) || (meaning.is_a?(Definition) && meaning.placeholder? && !written.include?("_"))
    end

    # A word of a path is left alone. `accept/reject` is no path, because each side is a name.
    def in_path?(match, scope)
      first = (match.pre_match + match[0]).split(/ /, -1).last
      last = match.post_match.split(/ /, -1).first
      word = "#{first}#{last}".gsub(/\A[.,:;?!"'()]+|[.,:;?!"'()]+\z/, "")
      word.include?("/") && !word.split("/", -1).all? { |part| scope.find(part) }
    end

    # Keeps a value apart from the letters it is written against, as in <attempts>-file.
    def apart(match, words)
      is_joined = match.post_match.match?(%r{\A[#{WORD}/-]})
      is_joined ||= match.named_captures["determiner"].nil? && match.pre_match.match?(%r{[#{WORD}/-]\z})
      is_joined ? "(#{words})" : words
    end

    def stated(part, leans, goes_on, node, scope, notes)
      truth = part.match(THIS_IS_A)
      found = truth || part.match(WHOLE_SIDE)
      meaning = found && scope.find(found[2])
      no = found && found[1] ? "not " : ""
      return "#{meaning.name} is #{no}true" if meaning.is_a?(Variable) && !truth && !leans
      return if !meaning.is_a?(Definition) || scope.own?(meaning) || meaning.value?
      return if (truth || leans) && !meaning.lines.first.text.match?(TRUTH)

      words = Llmtml.without_full_stop(meaning(meaning, node, scope, notes, ends: false))
      return statement(words, no, scope) if no == "" || !words.match?(TRUTH)

      # What comes after "it is not true that" belongs to it, so another side of the condition stays outside.
      denied = "it is not true that #{statement(words, "", scope)}"
      goes_on ? "(#{denied})" : denied
    end

    def statement(words, no, scope)
      return in_brackets(words.sub(TRUTH, ""), scope) if words.match?(TRUTH)
      return no + in_brackets(words, scope) unless words.match?(ARTICLE)

      "this is #{no}#{in_brackets(Markdown.first_letter(words, :downcase), scope)}"
    end

    def ends_with_name?(part, scope)
      words = Llmtml.trim(part).split(/ /, -1)
      [1, 2, 3].any? { |count| scope.find(words.last(count).join(" ")).is_a?(Definition) }
    end

    def after_determiner(determiner, words, is_value)
      return words unless determiner
      return "#{determiner} #{words}" if is_value
      return "#{determiner} #{words.sub(ARTICLE, "")}" unless %w[a an].include?(Llmtml.small(determiner))

      words = "#{words.match?(VOWEL) ? "an" : "a"} #{words}" unless words.match?(ARTICLE) || words.match?(TRUTH)
      Markdown.first_letter(words, determiner.start_with?("A") ? :upcase : :downcase)
    end

    # A sentence opens with a capital. An article that opened a definition loses its own in the middle of one.
    def sentence_case(words, written)
      before = Llmtml.trim(written)
      return words if before == ""
      return Markdown.first_letter(words, :upcase) if before.match?(/#{SENTENCE_END}\z/)

      words.match?(ARTICLE) ? Markdown.first_letter(words, :downcase) : words
    end

    # `cook helper`, with cook as "a helper that ...", says helper once.
    def repeated_noun(words, match)
      noun = words[/\A[#{WORD}]+ +([#{WORD}]+) +that(?![#{WORD}])/, 1]
      return 0 if noun.nil? || words == match[0]

      match.post_match[/\A +#{Llmtml.any_case(noun)}(?![#{WORD}-])/].to_s.length
    end

    # A sentence ends before a capital letter, and a title such as "Mr." ends none.
    def first_sentence(text)
      position = 0
      while (ending = text.match(/#{SENTENCE_END}( +)/, position))
        sentence = text[0...ending.begin(1)]
        first = ending.post_match[0].to_s
        is_title = sentence.match?(/(?<!\p{L})(?:Mr|Mrs|Ms|Dr|St)\.\z/)
        return [sentence, ending.post_match] if first.downcase != first && !is_title

        position = ending.end(0)
      end
      [text, ""]
    end
  end
end
