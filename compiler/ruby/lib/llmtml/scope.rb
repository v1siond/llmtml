# frozen_string_literal: true

module Llmtml
  # The names a line can use.
  #
  # `names` holds what the file defines and loads, `brought` what a loaded process brings, and `variables` what has been
  # set so far. `inside` lists the definitions and processes the text is written in, the closest one first. In a scope with
  # `only_as_written`, a name is found only in brackets or with an underscore. `in_condition` says that the text is part of
  # a condition.
  class Scope
    attr_reader :inside, :in_condition

    def initialize(names, outer: nil, inside: [], variables: {}, only_as_written: false)
      @names = names
      @outer = outer
      @inside = inside
      @brought = {}
      @variables = variables
      @only_as_written = only_as_written
      @in_condition = false
    end

    # The same names, for a text that is part of a condition or for one that isn't.
    def as_condition(in_condition) = dup.tap { |scope| scope.in_condition = in_condition }

    # Both sets of names. A name with a different meaning in each one becomes a conflict.
    def self.merge(names, more)
      names.merge(more) { |_name, one, other| one.place == other.place ? other : conflict(one, other) }
    end

    def self.conflict(one, other)
      places = one.is_a?(Conflict) ? one.places : [one.place]
      Conflict.new([*places, other.place].uniq)
    end

    # The scope of a text that is written in another place and used here. The values set so far hold in it too.
    def enter(meaning, names)
      Scope.new(names.dup, outer: self, inside: [meaning, *inside], variables: @variables.dup).as_condition(in_condition)
    end

    # Back from a text that was carried out. Its variables hold for as long as the program is used, so they stay.
    def leave(inner) = @variables.update(inner.variables)

    # The names of a load statement hold from its line on, also when the name had a value before.
    def load(names, brought)
      [*names.keys, *brought.keys].each { |name| @variables.delete(name) }
      @names.update(names)
      @brought.replace(Scope.merge(@brought, brought))
    end

    def set(name) = @variables[Llmtml.key(name)] = Variable.new(name)

    def find(name)
      key = Llmtml.key(name)
      @variables[key] || @names[key] || @brought[key] || @outer&.find(name)
    end

    # The names that count wherever they are written, the longest first.
    def plain_names = all_names.uniq.sort_by { |name| [-name.length, name.b] }

    # Says whether a text uses the name it is the meaning of, which is then an ordinary word.
    def own?(meaning) = !meaning.nil? && inside.first&.place == meaning.place

    def inside?(meaning) = inside.any? { |one| one.place == meaning.place }

    protected

    attr_reader :variables
    attr_writer :in_condition

    def all_names
      return [] if @only_as_written

      [*@names.keys, *@brought.keys, *@variables.keys, *@outer&.all_names]
    end
  end
end
