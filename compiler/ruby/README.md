# The compiler in Ruby

This is the llmtml compiler for Ruby 3.1 or later. It's plain Ruby and needs no other gem. The [page of the compiler](../README.md) says what it does, and we decide the rules in the Elixir one.

From the folder of this repository:

```
ruby compiler/ruby/compile.rb <source folder> <output folder> [--path name=folder]
```

It takes the same arguments as the Elixir command, and it writes and prints the same bytes.

## In a Rails app

Add the gem to the `Gemfile`, with the path to this folder:

```
gem "llmtml", path: "../llmtml/compiler/ruby"
```

Then require the task in the `Rakefile`, below the line that loads the application:

```
require "llmtml/tasks"
```

Now the app has the task. It takes the same arguments, separated by commas:

```
bundle exec rake "llmtml:compile[programs,instructions]"
bundle exec rake "llmtml:compile[programs,instructions,--path,common=shared]"
```

## The files

The files in `lib/llmtml` follow the ones in `compiler/elixir/lib/llmtml` and have the same names, so you can read them side by side. `nodes.rb` holds the data that Elixir keeps in a few small modules, and `tasks.rb` is the rake task.

Ruby has one trap here. When a pattern ignores case, a class of letters that looks back can miss a letter such as `İ`. We turn that off where a pattern looks back, and `reader.rb` says so.

To run the tests on the shared cases and on the rake task:

```
ruby compiler/ruby/test/cases_test.rb
```
