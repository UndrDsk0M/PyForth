from contextlib import contextmanager
from dataclasses import dataclass, field
from pathlib import Path
from threading import Lock

from .errors import (BusyError, ForthError, HostFailure, ModuleError, ResourceLimit,
                     SyntaxFault, TypeMismatch, UnknownWord)
from .modules import read_module
from .parser import Instruction, parse, valid_name
from .values import Limits, copy_value
from .words import WORDS, apply, require


@dataclass(frozen=True)
class Native:
    handler: object
    inputs: int
    outputs: int


@dataclass
class Frame:
    code: list
    index: int = 0
    counts: list = field(default_factory=list)


class VM:
    def __init__(self, limits=None, module_roots=()):
        self.limits = limits if limits is not None else Limits()
        self._roots = tuple(Path(root).resolve() for root in module_roots)
        self._lock = Lock()
        self._definitions = {}
        self._private = set()
        self._modules = set()
        self._native = {}

    @contextmanager
    def _operation(self):
        if not self._lock.acquire(blocking=False):
            raise BusyError("VM is already active")
        try:
            yield
        finally:
            self._lock.release()

    def _builtin(self, name):
        return name in WORDS or name in self._native

    def register(self, name, handler, *, inputs, outputs):
        with self._operation():
            name = name.casefold() if type(name) is str else None
            if not valid_name(name) or self._builtin(name) or (None, name) in self._definitions:
                raise ValueError("invalid or occupied word name")
            if not callable(handler):
                raise TypeError("handler must be callable")
            for count in (inputs, outputs):
                if type(count) is not int or not 0 <= count <= self.limits.max_stack:
                    raise ValueError("invalid native arity")
            self._native[name] = Native(handler, inputs, outputs)

    def _prepare(self, source, filename, script):
        definitions = self._definitions.copy()
        private = self._private.copy()
        modules = self._modules.copy()
        remaining = self.limits.max_source
        active = set()

        def compile_source(text, path, namespace, allow_script=False):
            nonlocal remaining
            if type(text) is not str:
                raise TypeMismatch("source must be text")
            if len(text) > remaining:
                raise ResourceLimit("source size limit")
            try:
                remaining -= len(text.encode("utf-8"))
            except UnicodeError:
                raise SyntaxFault("invalid source encoding") from None
            if remaining < 0:
                raise ResourceLimit("source size limit")
            unit = parse(text, path, self.limits, allow_script)
            for module, loc in unit.imports.items():
                if module in active:
                    raise ModuleError("cyclic import", loc)
                if module not in modules:
                    if len(active) >= min(64, self.limits.max_call_depth):
                        raise ResourceLimit("import depth limit", loc)
                    active.add(module)
                    content, origin = read_module(module, self._roots, remaining, loc)
                    compile_source(content, origin, module)
                    active.remove(module)
                    modules.add(module)
            for name, (body, hidden, loc) in unit.definitions.items():
                key = (namespace, name)
                if self._builtin(name) or key in definitions:
                    raise SyntaxFault("occupied word name", loc)
                definitions[key] = body
                if hidden:
                    private.add(key)

            def link(code):
                for ins in code:
                    if ins.op != "call" or self._builtin(ins.arg):
                        continue
                    parts = ins.arg.split(".")
                    if len(parts) == 1:
                        key = (namespace, ins.arg)
                    elif len(parts) == 2 and parts[0] in unit.imports:
                        key = tuple(parts)
                        if key in private:
                            raise UnknownWord("private module word", ins.loc)
                    else:
                        raise UnknownWord("unknown word", ins.loc)
                    if key not in definitions:
                        raise UnknownWord("unknown word", ins.loc)
                    ins.arg = key

            for body, _, _ in unit.definitions.values():
                link(body)
            link(unit.main)
            return unit.main

        main = compile_source(source, filename, None, script)
        return definitions, private, modules, main

    def load(self, source, filename="memory.fs"):
        with self._operation():
            definitions, private, modules, _ = self._prepare(source, filename, False)
            self._definitions, self._private, self._modules = definitions, private, modules

    def _arguments(self, args):
        if type(args) is not list:
            raise TypeMismatch("arguments must be a list")
        if len(args) > self.limits.max_stack:
            raise ResourceLimit("stack depth limit")
        return copy_value(args, self.limits.max_value)

    def call(self, name, args):
        with self._operation():
            stack = self._arguments(args)
            if type(name) is not str:
                raise TypeMismatch("expected a word name")
            word = name.casefold()
            if not self._builtin(word):
                parts = word.split(".")
                word = (None, word) if len(parts) == 1 else tuple(parts)
                if word not in self._definitions or word in self._private:
                    raise UnknownWord("unknown public word")
            return self._run([Instruction("call", word, None)], stack, self._definitions)

    def run(self, source, args=None, filename="memory.fs"):
        """Execute a CLI-style script with explicit initial and final stacks."""
        with self._operation():
            stack = self._arguments([] if args is None else args)
            definitions, private, modules, main = self._prepare(source, filename, True)
            result = self._run(main, stack, definitions)
            self._definitions, self._private, self._modules = definitions, private, modules
            return result

    def _invoke(self, native, stack):
        require(stack, native.inputs)
        start = len(stack) - native.inputs
        if start + native.outputs > self.limits.max_stack:
            raise ResourceLimit("stack depth limit")
        args = copy_value(stack[start:], self.limits.max_value)
        try:
            result = native.handler(*args)
        except Exception:
            raise HostFailure("native handler failed") from None
        if native.outputs == 0 and result is None:
            values = []
        elif native.outputs == 1:
            values = [result]
        elif native.outputs > 1 and type(result) is tuple and len(result) == native.outputs:
            values = list(result)
        else:
            raise HostFailure("invalid native result arity")
        stack[start:] = copy_value(values, self.limits.max_value)

    def _primitive(self, name, stack):
        if name in self._native:
            self._invoke(self._native[name], stack)
        else:
            apply(name, stack, self.limits)

    def _run(self, code, stack, definitions):
        frames = [Frame(code)]
        steps = 0
        while frames:
            frame = frames[-1]
            if frame.index == len(frame.code):
                frames.pop()
                continue
            ins = frame.code[frame.index]
            frame.index += 1
            steps += 1
            if steps > self.limits.max_steps:
                raise ResourceLimit("instruction limit", ins.loc)
            try:
                if ins.op == "call":
                    if isinstance(ins.arg, tuple):
                        if len(frames) > self.limits.max_call_depth:
                            raise ResourceLimit("call depth limit")
                        frames.append(Frame(definitions[ins.arg]))
                    else:
                        self._primitive(ins.arg, stack)
                elif ins.op == "literal":
                    stack.append(ins.arg)
                elif ins.op in ("if", "until"):
                    require(stack, 1)
                    if not stack.pop():
                        frame.index = ins.arg
                elif ins.op == "else":
                    frame.index = ins.arg
                elif ins.op == "times":
                    require(stack, 1)
                    if type(stack[-1]) is not int or stack[-1] < 0:
                        raise TypeMismatch("times requires a nonnegative integer")
                    count = stack.pop()
                    if count:
                        frame.counts.append(count)
                    else:
                        frame.index = ins.arg
                elif ins.op == "repeat":
                    frame.counts[-1] -= 1
                    if frame.counts[-1]:
                        frame.index = ins.arg
                    else:
                        frame.counts.pop()
                if len(stack) > self.limits.max_stack:
                    raise ResourceLimit("stack depth limit")
            except ForthError as error:
                error.location = ins.loc
                raise
        return copy_value(stack, self.limits.max_value)
