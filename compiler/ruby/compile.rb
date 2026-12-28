# frozen_string_literal: true

# Translates a folder of llmtml into a folder of instruction files.
# Run: ruby compiler/ruby/compile.rb <source folder> <output folder> [--path name=folder]
require_relative "lib/llmtml"

exit Llmtml::Command.start(ARGV)
