from dataclasses import dataclass, field

from .errors import SyntaxFault
from .lexer import CONSTANTS, tokenize


CONTROL = {"if", "else", "then", "begin", "until", "times", "repeat"}
RESERVED = CONTROL | {":", ";", "local", "import"} | CONSTANTS.keys()


def valid_name(name):
    return type(name) is str and name.isidentifier() and name not in RESERVED


@dataclass
class Instruction:
    op: str
    arg: object
    loc: object


class Body:
    def __init__(self):
        self.code = []
        self.blocks = []

    def emit(self, token):
        word = token.value
        op = "literal" if token.literal else "call"
        arg = word
        if not token.literal and word in CONTROL:
            op, arg = word, None
            index = len(self.code)
            if word in ("if", "begin", "times"):
                self.blocks.append((word, index))
            else:
                allowed = {"else": ("if",), "then": ("if", "else"),
                           "until": ("begin",), "repeat": ("times",)}
                if not self.blocks or self.blocks[-1][0] not in allowed[word]:
                    raise SyntaxFault(f"unmatched {word}", token.loc)
                _, start = self.blocks.pop()
                self.code[start].arg = index + 1
                if word == "else":
                    self.blocks.append((word, index))
                elif word in ("until", "repeat"):
                    arg = start + 1
        self.code.append(Instruction(op, arg, token.loc))

    def finish(self):
        if self.blocks:
            kind, pos = self.blocks[-1]
            raise SyntaxFault(f"unclosed {kind}", self.code[pos].loc)
        return self.code


@dataclass
class Source:
    definitions: dict = field(default_factory=dict)
    imports: dict = field(default_factory=dict)
    main: list = field(default_factory=list)


def parse(source, filename, limits, script=False):
    tokens = iter(tokenize(source, filename, limits))
    result = Source()
    main = Body()

    def take_name(keyword):
        token = next(tokens, None)
        if token is None or token.literal or not valid_name(token.value):
            raise SyntaxFault("expected an identifier", keyword.loc)
        return token

    for token in tokens:
        word = None if token.literal else token.value
        private = word == "local"
        if private:
            colon = next(tokens, None)
            if not colon or colon.literal or colon.value != ":":
                raise SyntaxFault("expected : after local", token.loc)
            word = ":"
        if word in (":", "import") and main.blocks:
            raise SyntaxFault("declaration inside control structure", token.loc)
        if word == "import":
            name = take_name(token)
            result.imports[name.value] = name.loc
        elif word == ":":
            name = take_name(token)
            if name.value in result.definitions:
                raise SyntaxFault("duplicate definition", name.loc)
            body = Body()
            for part in tokens:
                if not part.literal and part.value == ";":
                    break
                if not part.literal and part.value in (":", "import", "local"):
                    raise SyntaxFault("nested declaration", part.loc)
                body.emit(part)
            else:
                raise SyntaxFault("missing ;", name.loc)
            result.definitions[name.value] = (body.finish(), private, name.loc)
        elif word == ";" or not script:
            raise SyntaxFault("unexpected top-level token", token.loc)
        else:
            main.emit(token)
    result.main = main.finish()
    return result
