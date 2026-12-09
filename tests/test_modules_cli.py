from pathlib import Path
import subprocess
import sys

import pytest

from pyforth import Limits, VM
from pyforth.errors import ModuleError, ResourceLimit, SyntaxFault, UnknownWord

ROOT = Path(__file__).resolve().parents[1]


def test_modules_and_private_words(tmp_path):
    (tmp_path / "lib.fs").write_text("local : hidden 2 * ; : twice hidden ;")
    (tmp_path / "other.fs").write_text("import lib : four 2 lib.twice ;")
    vm = VM(module_roots=[tmp_path])
    vm.load("import other : sample other.four ;")
    assert vm.call("sample", []) == [4]
    with pytest.raises(UnknownWord):
        vm.call("lib.hidden", [1])
    with pytest.raises(UnknownWord):
        vm.load("import lib : leak lib.hidden ;")
    with pytest.raises(UnknownWord):
        vm.load(": missing lib.twice ;")
    with pytest.raises(ModuleError):
        VM().load("import lib")


def test_module_escape_cycles_and_atomicity(tmp_path):
    root = tmp_path / "modules"
    root.mkdir()
    (tmp_path / "outside.fs").write_text(": x 1 ;")
    (root / "outside.fs").symlink_to(tmp_path / "outside.fs")
    (root / "good.fs").write_text(": ok 1 ;")
    (root / "cycle.fs").write_text("import cycle")
    vm = VM(module_roots=[root])
    for source, error in [("import ../outside", SyntaxFault), ("import outside", ModuleError),
                          ("import cycle", ModuleError), ("import good 1", SyntaxFault),
                          ("import good : call missing ;", UnknownWord)]:
        with pytest.raises(error):
            vm.load(source)
        with pytest.raises(UnknownWord):
            vm.call("good.ok", [])
    with pytest.raises(ResourceLimit):
        VM(Limits(max_source=12), [root]).load("import good")


def test_cli_and_import(tmp_path):
    def command(*args, stdin=None):
        return subprocess.run([sys.executable, *args], cwd=ROOT, text=True,
                              input=stdin, capture_output=True)

    assert command("-c", "import pyforth").stdout == ""
    for entry in (["pyforth.py"], ["-m", "pyforth"]):
        result = command(*entry, "examples/squares.fs")
        assert (result.returncode, result.stdout) == (0, "25\n")
        result = command(*entry, "test.fs")
        assert result.returncode == 1
        assert "test.fs:8:" in result.stderr and "stack" in result.stderr
        result = command(*entry, stdin=": twice dup + ;\n3\ntwice .\nbye\n")
        assert (result.returncode, result.stdout) == (0, "6\n")
    (tmp_path / "lib.fs").write_text(": two 2 ;")
    result = command("-m", "pyforth", "--module-root", str(tmp_path),
                     stdin="import lib lib.two .\n")
    assert (result.returncode, result.stdout) == (0, "2\n")
