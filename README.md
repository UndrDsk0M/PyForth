# PyForth

PyForth is an embeddable Python interpreter for a concatenative language. The top of the stack is on the right. Developed from UndrDsk0M's MIT-licensed [PyForth](https://github.com/UndrDsk0M/PyForth).

## Language

Separate words and literals with whitespace. A backslash at a token boundary starts a line comment. Word names use Unicode case folding. Double-quoted strings retain case and use JSON escapes. Use signed decimal integers, finite decimal floats (including exponents), true (1), false (0), null, and JSON array/object literals. Maps have unique string keys. Strings must contain Unicode scalar values. Empty collections, empty strings, null and numeric zero are false. Equality compares values structurally. Arithmetic accepts numbers without string conversion, and mixed operations follow Python numeric promotion.

Define a word with `: square dup * ;`. Definitions can call themselves and other definitions in the same load. IF ... [ELSE ...] THEN consumes a condition. BEGIN ... UNTIL repeats until its condition is true. TIMES ... REPEAT consumes a nonnegative integer and executes its body that many times. Control structures nest within a word. There is no implicit loop index. Word names must be identifiers or registered operators. Syntax and unknown references are checked even in unreachable branches.

| Words | Stack effect and behavior |
|---|---|
| + - * / // mod min max | ( a b -- result ) with / for true division, // for floor quotient and mod for remainder with divisor's sign. For example -7 3 // gives -3 and -7 3 mod gives 2. Zero divisors fail. |
| negate abs | ( n -- result ) |
| = < > <= >= | ( a b -- flag ) with numeric ordering |
| dup swap rot | ( a -- a a ), ( a b -- b a ), ( a b c -- b c a ) |
| drop nip over tuck | ( a -- ), ( a b -- b ), ( a b -- a b a ), ( a b -- b a b ) |
| clear clearstack reverse sort shuffle | Clear or reorder the whole stack. Sort expects numbers. |
| count sum mean minmax | Preserve the stack and append its depth, numeric sum, floor mean, or minimum and maximum. Mean and extrema require data. |
| get | ( collection key -- value ) with a string map key or nonnegative list index |
| append put | ( list value -- new-list ), ( map string value -- new-map ). Updates preserve the original. |
| . stack page bye help h ? words commands newwordl | CLI output, screen reset, exit and help. Embedded VMs have no terminal words by default. |

Use `import mathlib` at file scope to load mathlib.fs from a configured directory. A module may use `local : helper ... ;` for a private definition. Within a module, unqualified names resolve locally first. Call public module words as `mathlib.square`. Imports are explicit per source, module names are single identifiers, and cycles and symlinked module files fail. VM.load accepts declarations only. Duplicate definitions fail. CLI programs may also execute top-level instructions.

## Setup and verification

Use Python 3.11 or later. The interpreter has no third-party runtime dependencies.

    python -m venv .venv
    . .venv/bin/activate
    python -m pip install .
    python -m pip install pytest
    python -m pytest
    python examples/pipeline.py
    python pyforth.py examples/squares.fs

The installed command is `pyforth`, also available as `python -m pyforth`. Without a filename it reads interactive lines, preserving the successful stack and definitions. Enter a complete definition or control structure on one line in interactive mode. Use repeated `--module-root DIR` options to enable imports.

## Embedding and limits

    from pyforth import VM, Limits, API_VERSION
    vm = VM(limits=Limits(max_steps=100_000, max_stack=4096, max_call_depth=128))
    vm.register("lookup", lambda key: {"title": key}, inputs=1, outputs=1)
    vm.load(': recall lookup "title" get ;', filename="memory.fs")
    assert vm.call("recall", ["İstanbul"]) == ["İstanbul"]

API version 1 uses positional arguments from bottom to top. A handler returns None for zero outputs, one JSON value for one output, or an exact-length tuple for multiple outputs. Each call starts with fresh copied arguments and returns an isolated list. Callers check output count. A VM rejects simultaneous or reentrant operations. Use separate VMs in parallel. Pin a tested release or commit in consuming applications.

Limits bound source bytes per load (including imports), instructions per invocation, call depth, stack slots, and individual value size. Value size counts nodes, UTF-8 bytes and integer magnitude bytes. Value nesting is capped. Budget OS memory and execution time separately when processing hostile scripts. Native handlers run with host privileges and need their own deadlines and resource controls. Only register trusted functions. Keep configured module directories under trusted control. A VM is not an OS sandbox.

Catch `pyforth.errors.ForthError` to handle language failures. Its subclasses include `SyntaxFault`, `UnknownWord`, `StackUnderflow`, `TypeMismatch`, `ResourceLimit`, `ModuleError`, `HostFailure`, and `BusyError`. Source errors carry a `location` with filename and 1-based line and column. A native exception becomes a generic host failure. A failed load discards all definitions and imports staged by that load. A failed call discards its stack. Host side effects require their own transaction handling.

The defaults for `max_source` and `max_value` are 262144 and 65536. Each argument or result list crossing the host boundary must also fit within `max_value` as a whole. Containers support up to 64 nesting levels, including the boundary list. Each VM caches successful imports. The first configured root containing a module supplies its source.

## Migration from 0.0.8

The baseline at 13a43d8 used a process-global stack, split on whitespace, and implemented mod as floor division. Use // for that old result. The legacy file command and REPL remain available. Explicit output replaces automatic stack traces. Script errors carry locations and return a failing process status. The original test.fs deliberately ends with stack underflow. The execution backend is an interpreter.

[Read the tutorial and documentation](https://undrdsk0m.github.io/PyForth/).

## Build the documentation

Install the documentation tools with `python -m pip install -r docs-requirements.txt`. Run `python -m mkdocs serve` for a local preview, or `python -m mkdocs build --strict` to validate the site. Maintainers publish reviewed changes to the GitHub Pages branch with `python -m mkdocs gh-deploy --strict`.
