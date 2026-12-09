# Errors and limits

## Diagnose a failure

Catch `ForthError` from `pyforth.errors` for a general language failure. A source location contains the filename and 1-based line and column when available.

```python
from pyforth import VM
from pyforth.errors import StackUnderflow

vm = VM()
vm.load(": combine + ;", filename="math.fs")
try:
    vm.call("combine", [2])
except StackUnderflow as error:
    print(error)
```

Expected output: `math.fs:1:11: word needs 2 stack items`. Here `+` requires two operands and the caller supplied one.

| Exception | Check |
| --- | --- |
| `SyntaxFault` | Delimiters, definitions, malformed literals |
| `UnknownWord` | Spelling, module qualification, private names |
| `StackUnderflow` | Stack effect and supplied arguments |
| `TypeMismatch` | Operand types, keys, indexes, boundary values |
| `ResourceLimit` | Instruction, depth, source, or value budget |
| `ModuleError` | Configured roots, import cycles, symlinks |
| `HostFailure` | Host callback failure or invalid return arity |
| `BusyError` | Concurrent use of the VM or callback reentry |

## Configure a VM

| Limits field | Default | Measures |
| --- | ---: | --- |
| `max_steps` | 100,000 | Instructions per invocation |
| `max_stack` | 4,096 | Stack slots |
| `max_call_depth` | 128 | Nested word calls |
| `max_source` | 262,144 | UTF-8 source bytes including imports per load |
| `max_value` | 65,536 | Value nodes, UTF-8 bytes, and integer magnitude bytes |

All five limits take positive integers. Complete argument and return lists must also fit the value budget. Value containers can nest up to 64 levels, including the boundary list.

```python
from pyforth import Limits, VM
from pyforth.errors import ResourceLimit

vm = VM(limits=Limits(max_steps=100))
try:
    vm.run("begin false until")
except ResourceLimit as error:
    print(error)
```

## Host responsibilities

The VM grants filesystem access through configured module roots and additional capabilities through registered Python handlers. Keep module directories under trusted control. Native handlers execute with the host process’s privileges. Enforce native timeouts and OS resource budgets separately for hostile workloads. A failed call discards its stack, but external writes by a handler still require application-level transaction handling.
