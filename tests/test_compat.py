import pytest
from pyforth import VM


@pytest.mark.parametrize(("program", "stack"), [
    ("1 2 3 rot", [2, 3, 1]), ("1 2 tuck", [2, 1, 2]),
    ("1 2 nip", [2]), ("2 3 over + swap", [5, 2]),
    ("3 1 2 sort reverse", [3, 2, 1]),
    ("1 2 3 mean", [1, 2, 3, 2]), ("4 2 minmax", [4, 2, 2, 4]),
    ("4 2 sum count", [4, 2, 6, 3]), ("-3 ABS dup *", [9]),
])
def test_legacy_words(program, stack):
    vm = VM()
    vm.load(f": sample {program} ;")
    assert vm.call("sample", []) == stack
