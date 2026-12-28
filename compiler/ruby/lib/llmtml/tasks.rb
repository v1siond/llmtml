# frozen_string_literal: true

# The rake task. A Rails app gets it with `require "llmtml/tasks"` in its Rakefile.
require "rake"
require_relative "../llmtml"

namespace :llmtml do
  desc "Translates a folder of llmtml into a folder of instruction files"
  task :compile, %i[source output] do |_task, arguments|
    status = Llmtml::Command.start(arguments.to_a)
    exit status unless status.zero?
  end
end
