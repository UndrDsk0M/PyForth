import json
import re
from dataclasses import dataclass

from .errors import ForthError, Location, ResourceLimit, SyntaxFault
from .values import copy_value


@dataclass(frozen=True)
class Token:
    value: object
    literal: bool
    loc: Location


NUMBER = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?")
SPACE = re.compile(r"\s+|\\[^\n]*")
WORD = re.compile(r"\S+")
CONSTANTS = {"null": None, "true": 1, "false": 0}


def unique_map(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate key")
    return result


def tokenize(source, filename, limits):
    decoder = json.JSONDecoder(object_pairs_hook=unique_map)
    pos, line, column = 0, 1, 1
    while pos < len(source):
        start = pos
        loc = Location(filename, line, column)
        skip = SPACE.match(source, pos)
        if skip:
            pos = skip.end()
        else:
            try:
                literal = True
                if source[pos] in '"[{':
                    value, pos = decoder.raw_decode(source, pos)
                    if pos < len(source) and not source[pos].isspace():
                        raise SyntaxFault("expected whitespace", loc)
                else:
                    word = WORD.match(source, pos)
                    pos = word.end()
                    spelling = word[0].casefold()
                    if NUMBER.fullmatch(spelling):
                        value = float(spelling) if any(c in spelling for c in ".e") else int(spelling)
                    elif spelling in CONSTANTS:
                        value = CONSTANTS[spelling]
                    else:
                        literal, value = False, spelling
                if literal:
                    value = copy_value(value, limits.max_value)
            except RecursionError:
                raise ResourceLimit("literal nesting limit", loc) from None
            except ValueError:
                raise SyntaxFault("invalid literal", loc) from None
            except ForthError as error:
                error.location = loc
                raise
            yield Token(value, literal, loc)
        segment = source[start:pos]
        lines = segment.count("\n")
        line += lines
        column = len(segment) - segment.rfind("\n") if lines else column + len(segment)
