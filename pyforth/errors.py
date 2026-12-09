from dataclasses import dataclass


@dataclass(frozen=True)
class Location:
    filename: str
    line: int
    column: int

    def __str__(self):
        return f"{self.filename}:{self.line}:{self.column}"


class ForthError(Exception):
    def __init__(self, message, location=None):
        super().__init__(message)
        self.location = location

    def __str__(self):
        message = super().__str__()
        return f"{self.location}: {message}" if self.location else message


class SyntaxFault(ForthError):
    pass


class UnknownWord(ForthError):
    pass


class StackUnderflow(ForthError):
    pass


class TypeMismatch(ForthError):
    pass


class ResourceLimit(ForthError):
    pass


class HostFailure(ForthError):
    pass


class ModuleError(ForthError):
    pass


class BusyError(ForthError):
    pass
