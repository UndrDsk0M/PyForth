# Python embedding API

Import `VM`, `Limits`, `API_VERSION`, and `__version__` from `pyforth`. The contract below applies to API version 1.

## VM(limits=None, module_roots=())

Creates a VM with its own dictionary and registered functions. Supply paths to trusted module directories to enable imports. A simultaneous or reentrant operation on the same VM raises `BusyError`. Independent VMs can run in parallel.

## register(name, handler, *, inputs, outputs)

Registers a trusted callable under a fresh identifier. It receives positional arguments in stack order, bottom to top. The return convention depends on the declared output count.

| Outputs | Handler returns |
| --- | --- |
| 0 | `None` |
| 1 | One supported value, including `None` for null |
| 2 or more | A tuple of exactly that length |

Boundary values are null, booleans, integers, finite floats, Unicode strings, lists, and string-keyed dictionaries. Booleans become integer flags. Containers are copied. Cycles, unsupported objects, and over-budget values fail validation.

## load(source, filename="memory.fs")

Parses definitions and imports together. A failed load discards all additions from that load. Pass a meaningful filename to identify errors. Application loads accept declarations only.

## call(name, args)

Takes a list of arguments and returns a new list containing the entire final stack. A call starts with only its supplied arguments. Definitions survive calls. The caller validates the expected result count.

```python
from pyforth import VM

vm = VM()
vm.load(": divide // ;")
quotient, = vm.call("divide", [-7, 3])
assert quotient == -3
```

## run(source, args=None, filename="memory.fs")

Executes a script containing top-level instructions and returns its final stack. Successful definitions become available for later calls. The base VM exposes computation words. The CLI adds terminal I/O. See the [errors and execution limits](errors.md) when designing a host application.
