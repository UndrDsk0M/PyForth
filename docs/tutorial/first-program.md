# Run your first program

Download the [PyForth source archive](https://github.com/UndrDsk0M/PyForth/archive/refs/heads/master.zip), extract it, and open a terminal in the folder containing `pyproject.toml`.

## Install in a virtual environment

On macOS or Linux, run these commands.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install .
```

On Windows PowerShell, use `py -3 -m venv .venv` and activate it with `.\.venv\Scripts\Activate.ps1` before running the same pip command.

## Run a file

Save this program as `first.fs`. The interpreter reads the tokens from left to right.

```forth
5 3 + 2 * .
```

```bash
python -m pyforth first.fs
```

You should see `16`. The numbers `5` and `3` enter the stack first. The word `+` replaces them with `8`, then `2 *` doubles it. Finally, `.` removes and prints the top value.

## Try a change

Run `python -m pyforth` without a filename to open the interactive interpreter. Enter `5 3 - .` on one line. It prints `2`. Enter `bye` to leave. After installation, the shorter `pyforth first.fs` command also works.
