import operator
from random import shuffle

from .errors import ForthError, StackUnderflow, TypeMismatch
from .values import copy_value


BINARY = {"+": operator.add, "-": operator.sub, "*": operator.mul,
          "/": operator.truediv, "//": operator.floordiv, "mod": operator.mod,
          "<": operator.lt, "<=": operator.le, ">": operator.gt, ">=": operator.ge,
          "min": min, "max": max}
# The indexes specify output order relative to the consumed inputs.
PERMUTATIONS = {"drop": (1, ()), "dup": (1, (0, 0)), "swap": (2, (1, 0)),
                "rot": (3, (1, 2, 0)), "nip": (2, (1,)), "tuck": (2, (1, 0, 1)),
                "over": (2, (0, 1, 0))}
WORDS = set(BINARY) | set(PERMUTATIONS) | set(
    "negate abs = clear clearstack reverse shuffle sort count mean sum minmax get put append".split()
)


def require(stack, count):
    if len(stack) < count:
        raise StackUnderflow(f"word needs {count} stack items")


def numeric(items):
    if any(type(item) not in (int, float) for item in items):
        raise TypeMismatch("numeric operand required")


def apply(word, stack, limits):
    if word in PERMUTATIONS:
        count, positions = PERMUTATIONS[word]
        require(stack, count)
        start = len(stack) - count
        stack[start:] = [stack[start + i] for i in positions]
    elif word in BINARY or word == "=":
        require(stack, 2)
        a, b = stack[-2:]
        if word == "=":
            result = int(a == b)
        else:
            numeric((a, b))
            try:
                result = BINARY[word](a, b)
            except (ZeroDivisionError, OverflowError):
                raise ForthError("numeric operation out of range or zero divisor") from None
        stack[-2:] = [copy_value(result, limits.max_value)]
    elif word in ("abs", "negate"):
        require(stack, 1)
        numeric(stack[-1:])
        stack[-1] = abs(stack[-1]) if word == "abs" else -stack[-1]
    elif word in ("clear", "clearstack"):
        stack.clear()
    elif word == "reverse":
        stack.reverse()
    elif word == "shuffle":
        shuffle(stack)
    elif word == "count":
        stack.append(len(stack))
    elif word in ("sort", "sum", "mean", "minmax"):
        numeric(stack)
        if word == "sort":
            stack.sort()
        elif word == "minmax":
            require(stack, 1)
            stack.extend((min(stack), max(stack)))
        else:
            if word == "mean":
                require(stack, 1)
            try:
                total = sum(stack)
                result = total // len(stack) if word == "mean" else total
            except OverflowError:
                raise ForthError("numeric result out of range") from None
            stack.append(copy_value(result, limits.max_value))
    elif word == "get":
        require(stack, 2)
        obj, key = stack[-2:]
        if type(obj) is list and type(key) is int and 0 <= key < len(obj):
            result = obj[key]
        elif type(obj) is dict and type(key) is str and key in obj:
            result = obj[key]
        else:
            raise TypeMismatch("invalid collection or missing key")
        stack[-2:] = [result]
    elif word == "put":
        require(stack, 3)
        obj, key, value = stack[-3:]
        if type(obj) is not dict or type(key) is not str:
            raise TypeMismatch("put expects a map and string key")
        stack[-3:] = [copy_value({**obj, key: value}, limits.max_value)]
    elif word == "append":
        require(stack, 2)
        obj, value = stack[-2:]
        if type(obj) is not list:
            raise TypeMismatch("append expects a list")
        stack[-2:] = [copy_value([*obj, value], limits.max_value)]
