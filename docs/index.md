# PyForth documentation

PyForth runs stack-based Forth+ programs on Python. A small program can run in the terminal or become a word that your Python application calls with lists, maps, and Unicode text.

```forth
: square dup * ;
5 square .
```

This program prints `25`. The word `dup` copies the top number, `*` multiplies the two copies, and `.` prints the result.

## Learn by running programs

[Install PyForth and run your first file](tutorial/first-program.md). Then follow a value through the [stack](tutorial/stack.md), write [words and loops](tutorial/words.md), and [transform a record](tutorial/records.md). The last two lessons call that transformation [from Python](tutorial/embedding.md) and [from a module](tutorial/modules.md).

## Look up a detail

| When you need to… | Read |
| --- | --- |
| Check which operand a word consumes first | [Language and stack effects](reference/language.md) |
| Register a Python function or call a word | [Embedding API v1](reference/api.md) |
| Diagnose an underflow or bound a program | [Errors and limits](reference/errors.md) |

These pages describe runtime **0.1.0**, embedding API **1**, and Python **3.11 or later**.
