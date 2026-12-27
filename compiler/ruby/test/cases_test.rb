# frozen_string_literal: true

# Runs the command on every case in compiler/cases and compares what it writes and prints, byte for byte.
# The README of that folder says what a case holds.
# Run: ruby compiler/ruby/test/cases_test.rb
# Plugins of other installed gems have no part in these tests, and one of them can stop the run.
ENV["MT_NO_PLUGINS"] = "1"
require "minitest/autorun"
require "open3"
require "rbconfig"
require "tmpdir"

class CasesTest < Minitest::Test
  COMMAND = File.expand_path("../compile.rb", __dir__)
  CASES = File.expand_path("../../cases", __dir__)

  Dir.children(CASES).select { |name| File.directory?(File.join(CASES, name)) }.sort.each do |name|
    define_method("test_#{name}") do
      folder = File.join(CASES, name)
      Dir.mktmpdir { |scratch| check(folder, File.join(scratch, "output")) }
    end
  end

  # The rake task takes the same arguments, and a Rails app gets it by requiring it.
  def test_the_rake_task_runs_the_command
    tasks = File.expand_path("../lib/llmtml/tasks.rb", __dir__)
    Dir.mktmpdir do |scratch|
      output = File.join(scratch, "output")
      task = "llmtml:compile[source,#{output},--path,common=shared]"
      printed, status = Open3.capture2e(RbConfig.ruby, "-S", "rake", "-f", tasks, task,
                                        chdir: File.join(CASES, "paths"))
      assert_equal File.read(File.join(CASES, "paths", "printed.txt")), printed
      assert_predicate status, :success?
      assert_equal files(File.join(CASES, "paths", "expected")), files(output)
    end
  end

  private

  def check(folder, output)
    expected = [File.binread(File.join(folder, "printed.txt")), files(File.join(folder, "expected"))]
    # The second run writes over the first one and must change nothing.
    2.times do
      command = [RbConfig.ruby, COMMAND, *arguments(folder, output)]
      printed, status = Open3.capture2e(*command, chdir: folder, binmode: true)
      assert_equal expected, [printed, files(output)]
      assert_equal File.exist?(File.join(folder, "expected")), status.success?
    end
  end

  def arguments(folder, output)
    path = File.join(folder, "arguments.txt")
    text = File.exist?(path) ? File.read(path) : "source\n{output}\n"
    text.sub("{output}", output).split("\n")
  end

  def files(folder)
    paths = Dir.glob("**/*", base: folder).select { |path| File.file?(File.join(folder, path)) }
    paths.to_h { |path| [path, File.binread(File.join(folder, path))] }
  end
end
