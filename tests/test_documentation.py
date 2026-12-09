"""Exercise the snippets readers copy from the documentation."""
import re
import subprocess
import sys
from pathlib import Path

import pytest

from pyforth.cli import TerminalVM

DOCS = Path(__file__).resolve().parents[1] / "docs"


def snippets(page, language):
    text = (DOCS / (page + ".md")).read_text(encoding="utf-8")
    return re.findall(rf"^```{language}\n(.*?)^```$", text, re.MULTILINE | re.DOTALL)


@pytest.mark.parametrize(("page", "outputs"), [
    ("index", ["25"]),
    ("tutorial/first-program", ["16"]),
    ("tutorial/stack", ["[3, 4]\n[4, 3]\n1"]),
    ("tutorial/words", ["16", "48", "3\n2\n1"]),
    ("tutorial/records", ["pass", "retry"]),
])
def test_forth_snippets(page, outputs, capsys):
    for code, expected in zip(snippets(page, "forth"), outputs, strict=True):
        TerminalVM().run(code)
        assert capsys.readouterr().out.strip() == expected


def test_module_lesson(tmp_path, capsys):
    module, report = snippets("tutorial/modules", "forth")
    (tmp_path / "grading.fs").write_text(module, encoding="utf-8")
    TerminalVM(module_roots=[tmp_path]).run(report)
    assert capsys.readouterr().out.strip() == "pass"


@pytest.mark.parametrize(("page", "outputs"), [
    ("tutorial/embedding", ["pass"]),
    ("reference/api", [""]),
    ("reference/errors", ["math.fs:1:11: word needs 2 stack items", "memory.fs:1:13: instruction limit"]),
])
def test_python_snippets(page, outputs):
    for script, expected in zip(snippets(page, "python"), outputs, strict=True):
        result = subprocess.run([sys.executable, "-c", script], cwd=DOCS.parent,
                                text=True, capture_output=True, check=True)
        assert result.stdout.strip() == expected
