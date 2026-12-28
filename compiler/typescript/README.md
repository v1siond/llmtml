# The compiler in TypeScript

This is the llmtml compiler for Node 24 or later. Node runs the TypeScript files as they are, so we install nothing and build nothing. The [page of the compiler](../README.md) says what it does, and we decide the rules in the Elixir one.

From the folder of this repository:

```
node compiler/typescript/compile.ts <source folder> <output folder> [--path name=folder]
```

It takes the same arguments as the Elixir command, and it writes and prints the same bytes.

The files follow the ones in `compiler/elixir/lib/llmtml` and have the same names, so you can read them side by side. `nodes.ts` holds the data that Elixir keeps in a few small modules.

JavaScript has one trap here. In a pattern, `.` doesn't match the line separators of Unicode. That's why our patterns with a wildcard have the flag `s`.

To run the tests on the shared cases:

```
node --test compiler/typescript/tests/cases.test.ts
```
