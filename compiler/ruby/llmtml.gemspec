# frozen_string_literal: true

Gem::Specification.new do |spec|
  spec.name = "llmtml"
  spec.version = "0.1.0"
  spec.summary = "Translates a folder of llmtml into a folder of instruction files"
  spec.authors = ["v1siond"]
  spec.required_ruby_version = ">= 3.1"
  spec.files = Dir["lib/**/*.rb", base: __dir__]
end
