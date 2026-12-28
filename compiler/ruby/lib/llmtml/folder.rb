# frozen_string_literal: true

module Llmtml
  # The files of the source folder. Every path in it is relative to that folder.
  class Folder
    attr_reader :sources, :left_out, :errors

    def initialize(root, trigger_paths)
      @root = root
      @trigger_paths = trigger_paths
      @sources = []
      @left_out = []
      @errors = []
      files("").sort_by(&:b).each { |path| add(path) }
    end

    # A page of documentation can be named in a load too, and it defines nothing.
    def source(path) = sources.find { |source| source.path == path } || Source.new(path, [], [])

    def folder?(path) = File.directory?(File.join(@root, path))

    # Finds what the path of a load names. The first part may be a name that the trigger gives. Its folder comes from
    # `--path`, and without one `<word>_folder_path` is the folder `<word>`. What isn't in that folder is looked up from
    # the source folder.
    def find(path)
      path = clean(path)
      first, rest = path.split("/", 2)
      named = @trigger_paths[first] || first.to_s[/\A(.+)_folder_path\z/, 1]
      choices = named && !exists?(first) ? [clean("#{named}/#{rest}"), rest.to_s] : [path]
      choices.find { |choice| choice != "" && exists?(choice) }
    end

    private

    # A path that leads out of the source folder names nothing in it.
    def exists?(path) = !path.start_with?("..") && File.exist?(File.join(@root, path))

    # The path without empty parts, `.` and `..`. We do it ourselves, because each language cleans a path in its own way.
    def clean(path)
      parts = path.split("/").each_with_object([]) do |part, found|
        next found.pop if part == ".." && found.any? && found.last != ".."

        found << part unless ["", "."].include?(part)
      end
      parts.join("/")
    end

    # A folder that is a link is not entered, because a link can lead back to a folder above it.
    def files(inside)
      visible = Dir.children(File.join(@root, inside), encoding: "UTF-8").reject { |name| name.start_with?(".") }
      visible.flat_map do |name|
        path = inside == "" ? name : "#{inside}/#{name}"
        whole = File.join(@root, path)
        next files(path) if File.directory?(whole) && !File.symlink?(whole)

        File.file?(whole) && [".llmtml", ".md"].include?(File.extname(path)) ? [path] : []
      end
    end

    def add(path)
      text = File.binread(File.join(@root, path)).force_encoding("UTF-8")
      return errors << "#{path}: the file is not UTF-8 text" unless text.valid_encoding?

      text = text.delete_prefix("\uFEFF")
      return left_out << path if path.end_with?(".md") && !Reader.llmtml?(text)

      sources << Reader.read(path, text)
    rescue Error => e
      errors << e.message
    end
  end
end
