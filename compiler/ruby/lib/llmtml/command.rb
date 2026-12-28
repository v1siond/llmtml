# frozen_string_literal: true

require "fileutils"

module Llmtml
  # The command. It reads the source folder, translates every file and writes the output folder.
  class Command
    USAGE = "Usage: <source folder> <output folder> [--path name=folder]"

    # What went wrong, one message a line.
    class Stop < StandardError; end

    # Runs the command, prints what it gives and returns the exit status.
    def self.start(arguments, out: $stdout, err: $stderr)
      out.write(new(arguments).run)
      0
    rescue Stop => e
      err.write("#{e.message}\n")
      1
    end

    def initialize(arguments)
      @folders = []
      @trigger_paths = {}
      read_arguments(arguments.dup)
      raise Stop, USAGE if @folders.size != 2

      @source, @output = @folders
    end

    # Writes the output folder and gives the text to print.
    def run
      check_folders
      folder = Folder.new(@source, @trigger_paths)
      stop_on(folder.errors)
      stop_on(same_targets(folder))
      names = Names.new(folder)
      stop_on(names.errors)
      files = translate(folder, names)
      files.each { |path, text| write(path, text) }
      printed(files.size, folder.left_out)
    end

    private

    def read_arguments(arguments)
      until arguments.empty?
        argument = arguments.shift
        next @folders << argument unless argument.start_with?("--")

        name, folder = arguments.shift.to_s.split("=", 2)
        raise Stop, USAGE if argument != "--path" || [nil, ""].include?(name) || [nil, ""].include?(folder)

        @trigger_paths[name] = folder.gsub(%r{\A/+|/+\z}, "")
      end
    end

    def check_folders
      raise Stop, "#{@source} is not a folder" unless File.directory?(@source)

      inside, outside = @folders.map { |folder| File.join(File.expand_path(folder), "") }
      if inside.start_with?(outside) || outside.start_with?(inside)
        raise Stop, "the output folder can't hold the source folder or be inside it"
      end
      return if File.directory?(existing(outside.chomp("/")))

      raise Stop, "#{@folders.last} can't be a folder, because there is a file in its place"
    end

    def existing(path) = path == "" || File.exist?(path) ? File.join(path, "") : existing(File.dirname(path))

    def same_targets(folder)
      groups = folder.sources.map(&:path).group_by { |path| Llmtml.output_path(path) }
      groups = groups.sort_by { |target, _paths| target.b }
      groups.flat_map do |target, (first, *others)|
        others.map { |path| "#{path}: #{first} is also written to #{target}, rename one of them" }
      end
    end

    def translate(folder, names)
      translator = Translator.new(names)
      errors = []
      files = folder.sources.filter_map do |source|
        [Llmtml.output_path(source.path), translator.translate(source)]
      rescue Error => e
        errors << e.message
        nil
      end
      stop_on(errors)
      files
    end

    def stop_on(errors)
      raise Stop, errors.uniq.join("\n") if errors.any?
    end

    def write(path, text)
      target = File.join(@output, path)
      FileUtils.mkdir_p(File.dirname(target))
      File.binwrite(target, text)
    rescue SystemCallError
      raise Stop, "#{path} can't be written in #{@output}"
    end

    def printed(count, left_out)
      files = count == 1 ? "1 file written\n" : "#{count} files written\n"
      return files if left_out.empty?

      "#{files}Left out, because they hold no llmtml:\n#{left_out.map { |path| "  #{path}\n" }.join}"
    end
  end
end
