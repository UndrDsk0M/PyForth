import argparse
import sys
from pathlib import Path

from .errors import ForthError, ResourceLimit
from .vm import VM
from .words import WORDS, require


HELP = {"help", "h", "?", "commands", "words", "newwordl"}
TERMINAL = HELP | {".", "stack", "page", "bye"}


class TerminalVM(VM):
    def _builtin(self, name):
        return name in TERMINAL or super()._builtin(name)

    def _primitive(self, name, stack):
        if name == ".":
            require(stack, 1)
            print(stack.pop())
        elif name == "stack":
            print(stack)
        elif name in HELP:
            print(" ".join(sorted(WORDS | TERMINAL)))
        elif name == "bye":
            raise SystemExit(0)
        elif name == "page":
            print("\033c", end="")
        else:
            super()._primitive(name, stack)


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("source_file", nargs="?", type=Path)
    parser.add_argument("--module-root", action="append", default=[])
    options = parser.parse_args(argv)
    vm = TerminalVM(module_roots=options.module_root)
    if options.source_file:
        try:
            with options.source_file.open("rb") as stream:
                data = stream.read(vm.limits.max_source + 1)
            if len(data) > vm.limits.max_source:
                raise ResourceLimit("source size limit")
            vm.run(data.decode("utf-8"), filename=str(options.source_file))
        except (OSError, UnicodeError, ForthError) as error:
            print(error, file=sys.stderr)
            return 1
    else:
        stack = []
        if sys.stdin.isatty():
            print("PyForth — type help for words, bye to exit.")
        for line in sys.stdin:
            try:
                stack = vm.run(line, stack, "<stdin>")
            except ForthError as error:
                print(error, file=sys.stderr)
                if not sys.stdin.isatty():
                    return 1
    return 0
