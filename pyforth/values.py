import math
from dataclasses import dataclass, fields

from .errors import ResourceLimit, TypeMismatch


@dataclass(frozen=True)
class Limits:
    max_steps: int = 100_000
    max_stack: int = 4096
    max_call_depth: int = 128
    max_source: int = 262_144
    max_value: int = 65_536

    def __post_init__(self):
        for field in fields(self):
            value = getattr(self, field.name)
            if type(value) is not int or value < 1:
                raise ValueError(f"{field.name} must be a positive integer")


def copy_value(value, budget):
    """Validate while copying, charging repeated references for each occurrence."""
    ancestors = set()

    def charge(count):
        nonlocal budget
        budget -= count
        if budget < 0:
            raise ResourceLimit("value size limit")

    def visit(item, depth):
        charge(1)
        kind = type(item)
        if item is None or kind is bool:
            return None if item is None else int(item)
        if kind is int:
            charge((item.bit_length() + 7) // 8)
        elif kind is float:
            if not math.isfinite(item):
                raise TypeMismatch("finite number required")
        elif kind is str:
            if len(item) > budget:
                raise ResourceLimit("value size limit")
            try:
                charge(len(item.encode("utf-8")))
            except UnicodeError:
                raise TypeMismatch("invalid Unicode scalar") from None
        elif kind in (dict, list):
            if depth >= 64:
                raise ResourceLimit("value nesting limit")
            if id(item) in ancestors:
                raise TypeMismatch("cyclic value")
            ancestors.add(id(item))
            if kind is list:
                result = [visit(child, depth + 1) for child in item]
            else:
                result = {}
                for key, child in item.items():
                    if type(key) is not str:
                        raise TypeMismatch("map keys must be strings")
                    result[visit(key, depth + 1)] = visit(child, depth + 1)
            ancestors.remove(id(item))
            return result
        else:
            raise TypeMismatch("JSON value required")
        return item

    return visit(value, 0)
