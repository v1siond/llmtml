# The compiler in Python

This is the llmtml compiler for Python 3.8 or later. It needs no other package. The [page of the compiler](../README.md) says what it does, and we decide the rules in the Elixir one.

From the folder of this repository:

```
python3 compiler/python/compile.py <source folder> <output folder> [--path name=folder]
```

It takes the same arguments as the Elixir command, and it writes and prints the same bytes.

The files follow the ones in `compiler/elixir/lib/llmtml` and have the same names, so you can read them side by side. `nodes.py` holds the data that Elixir keeps in a few small modules.

To run the tests on the shared cases:

```
python3 -B -m unittest discover -s compiler/python/tests
```
