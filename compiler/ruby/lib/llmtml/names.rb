# frozen_string_literal: true

module Llmtml
  # Resolves every load statement of the folder before anything is translated. `own` holds every name a file defines or
  # loads, by file.
  class Names
    attr_reader :own, :errors

    def initialize(folder)
      @folder = folder
      @own = {}
      @errors = []
      @loads = {} # the names each load line introduces, by file and line
      folder.sources.each { |source| resolve(source) }
    end

    # The names a file defines itself. They hold in the whole file.
    def self.defined(source) = source.definitions.to_h { |one| [Llmtml.key(one.name), one] }

    # The names a load line introduces, with the names its processes bring. Nothing when it loads nothing here.
    def loaded_at(node)
      loaded = @loads[[node.path, node.line]]
      loaded && [loaded, brought(loaded)]
    end

    # The names a process has from the programs that load it. A process is carried out inside such a program, so it knows
    # what the program knows.
    def inherited_names(source, seen = [])
      return {} if seen.include?(source.path)

      programs = @folder.sources.select do |program|
        own[program.path].values.any? { |meaning| meaning.is_a?(Source) && meaning.path == source.path }
      end
      programs.reduce({}) do |names, program|
        around = inherited_names(program, [source.path, *seen])
        known = own[program.path]
        Scope.merge(names, { **around, **brought(known), **variables(program, source), **known })
      end
    end

    # Every value of the folder and every definition of the files that only define names, for a text that names what its
    # program loads or sets.
    def all
      defines = @folder.sources.select(&:only_defines?)
      definitions = defines.reduce({}) { |names, source| Scope.merge(names, Names.defined(source)) }
      assigned_in(@folder.sources).merge(definitions)
    end

    private

    def resolve(source)
      own[source.path] = Names.defined(source)
      Llmtml.walk(source.nodes).each { |node| resolve_line(node, own[source.path]) }
    rescue Error => e
      errors << e.message
    end

    def resolve_line(node, own)
      items, path = Reader.load_parts(node)
      return unless items && path?(path)
      raise Error.new(node.children.first, "nothing can be written under a load statement") if node.children.any?

      target = @folder.find(path)
      raise Error.new(node, "#{path} is not in the source folder") unless target

      @loads[[node.path, node.line]] = items.to_h do |name, new_name|
        meaning = meaning(node, target, name, own)
        known_as = new_name || (meaning.is_a?(Definition) ? meaning.name : name)
        Reader.check_name(known_as, node)
        key = Llmtml.key(known_as)
        check_free(own[key], meaning, key, node)
        [key, own[key] = meaning]
      end
    end

    def check_free(known, meaning, key, node)
      return if known.nil? || known.place == meaning.place

      raise Error.new(node, "#{key} already has a meaning in this file, from #{known.place}")
    end

    # Anything else after `from` is a name of the program or plain words, so the line is an instruction.
    def path?(path)
      looks_like_one = !path.include?(" ") && (path.include?("/") || path.match?(/\.(md|llmtml)\z/))
      looks_like_one || !@folder.find(path).nil?
    end

    def meaning(node, target, name, own)
      return process(node, target, name) if @folder.folder?(target)

      definitions = Names.defined(@folder.source(target))
      return definitions[Llmtml.key(name)] if definitions.key?(Llmtml.key(name))

      kind_name, thing = name.split(/ /, 2)
      found = definitions[Llmtml.key(thing.to_s)]
      raise Error.new(node, "#{target} does not define #{name}") unless found

      kind = own[Llmtml.key(kind_name)]
      raise Error.new(node, "#{kind_name} was never loaded or defined above this line") unless kind.is_a?(Definition)

      found.dup.tap { |one| one.kind = kind }
    end

    # The file with that name wins, then the file whose Process Name is that name.
    def process(node, target, name)
      inside = @folder.sources.select { |source| File.dirname(source.path) == target && source.process? }
      found = inside.find { |source| Llmtml.key(source.file_name) == Llmtml.key(name) } ||
              inside.find { |source| Llmtml.key(source.title) == Llmtml.key(name) }
      found || raise(Error.new(node, "#{target} has no process named #{name}"))
    end

    def brought(loaded)
      processes = loaded.sort_by { |name, _meaning| name.b }.map(&:last).grep(Source)
      processes.reduce({}) { |names, process| Scope.merge(names, own[process.path]) }
    end

    # What a program sets, itself or in the files it loads from. We can't know the order from here, so a process knows all
    # of it.
    def variables(program, process)
      reached = [process.path]
      following = [program.path]
      until following.empty?
        path = following.shift
        next if reached.include?(path)

        reached << path
        following += own.fetch(path, {}).values.map { |meaning| meaning.is_a?(Source) ? meaning.path : meaning.node.path }
      end
      others = (reached - [process.path, program.path]).sort_by(&:b)
      assigned_in([*others.map { |path| @folder.source(path) }, program])
    end

    def assigned_in(sources) = {}.merge(*sources.map { |source| assigned(source.nodes) })

    def assigned(nodes)
      lines = nodes.flat_map { |node| carried_out(node) }
      lines.filter_map { |line| Reader.assignment(line)&.first }.to_h { |name| [Llmtml.key(name), Variable.new(name)] }
    end

    # The plain lines that can set a value. A plain line under a dash or a definition is text, so it sets nothing.
    def carried_out(node)
      return [node] if node.value?
      return [] unless [nil, :process].include?(node.content)

      is_block = node.tag? && node.keyword != "define"
      node.children.select { |child| is_block || !child.plain? }.flat_map { |child| carried_out(child) }
    end
  end
end
