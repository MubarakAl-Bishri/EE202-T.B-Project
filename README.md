# Scientific Calculator — Team B, 2026

## Team

- Mubarak Ismail Al-Bishri
- Mohammad Almenhali
- Naeif
- Meshal Saud Alharbi
- Abdulrahman Almalki

## Overview

A desktop scientific calculator built with Python and PyQt6. The calculator
interface is connected to the expression parser, math engine, and error handler.

### Available now

- Basic arithmetic, parentheses, powers, and constants (`π` and `e`)
- Trigonometric and inverse trigonometric functions
- Logarithms, exponentials, square roots, squares, cubes, and reciprocals
- Degree and radian angle modes (degrees are selected by default)
- On-screen expression entry, cursor-aware insertion, backspace, clear, and sign
  toggle
- Rich-text superscript display for powers, with Up/Down cursor movement into
  and out of exponents, plus shortcuts for squaring/cubing the current operand
- The rich-text prototype formats powers as superscripts; subscript expression
  syntax is not part of the current calculator grammar
- The `eˣ` key inserts `e^` and places the cursor where you can enter the
  exponent
- Square-root entry without a placeholder, and reciprocal input as an explicit
  ratio
- Mouse, physical keyboard, and on-screen arrow cursor navigation
- Formatted results, near-zero cleanup, and recalculation in the selected angle
  mode
- Validation and calculation errors are shown in the result area in red, without
  pop-up dialogs; press **Enter** or **=** to validate and calculate

The Home and Calculator workspaces are available. The Linear Solver, System
Solver, Function Plotter, and Calculus Engine are shown in the navigation but
are not implemented yet.

## Requirements

- Python 3.14 or newer
- [`uv`](https://docs.astral.sh/uv/)

The project dependencies, including PyQt6 and SymPy, are declared in
`pyproject.toml` and pinned in `uv.lock`.

## Setup and launch

Create and activate a local virtual environment:

```bash
python3 -m venv .venv
```

```bash
# macOS / Linux
source .venv/bin/activate

# Windows PowerShell
.venv\Scripts\Activate.ps1
```

Install `uv` if it is not already available, then synchronize the project
environment from the dependency manifest and lockfile:

```bash
pip install uv
uv sync
```

You can confirm the active interpreter with `python --version` and
`which python` (on Windows, use `where python`).

Launch the desktop application:

```bash
uv run python main.py
```

Select **Calculator** from the navigation to open the calculator. Enter
expressions with the on-screen keypad. Use **DEG/RAD** to change the angle mode,
or the physical keyboard while the window is active: digits and `+`, `-`, `/`,
parentheses, **Shift+8** (`*`), **Shift+6** (`^`), **Shift+9** (`(`), and
**Shift+0** (`)`) enter expression tokens; **←/→** move horizontally and
**↑/↓** move into/out of superscript exponents; **Enter** or **Space** calculate.
**⌫** deletes at the cursor, **C** clears, and
**Ctrl/Command+A** followed by **Backspace/Delete** clears the full expression.
**=** evaluates. The expression remains available after evaluation: pressing
**=**, **Enter**, or **Space** again recalculates it in the current angle mode,
and further input edits or extends the existing expression.

## Tests and code quality

Run the test suite:

```bash
uv run python -m unittest discover -v
```

Run Ruff checks:

```bash
uv run ruff check .
uv run ruff format --check .
```

To format the project:

```bash
uv run ruff format .
```

## Project layout

- `core/` — expression parsing, mathematical evaluation, enums, and error
  handling
- `gui/` — generated PyQt6 interface, GUI refinements, and calculator
  controller
- `qt_designer/` — Qt Designer form and application stylesheet
- `tests/` — unit and GUI-controller tests
- `main.py` — application entry point and signal wiring

When changing the Qt Designer form, regenerate the Python UI module with:

```bash
uv run pyuic6 qt_designer/ui.ui -o gui/ui.py
```

## Development setup

For automatic formatting in VS Code, install the official Ruff extension and
use these workspace settings in `.vscode/settings.json`:

```json
{
    "[python]": {
        "editor.defaultFormatter": "charliermarsh.ruff",
        "editor.formatOnSave": true,
        "editor.codeActionsOnSave": {
            "source.fixAll.ruff": "explicit",
            "source.organizeImports.ruff": "explicit"
        }
    }
}
```

Disable other Python formatters such as autopep8 or Black in VS Code to avoid
conflicting format-on-save behavior.

Enable the configured pre-commit hooks with:

```bash
uv run pre-commit install
```

Manage dependencies with `uv` so `pyproject.toml` and `uv.lock` stay in sync:

```bash
uv add <package>
uv add --dev <package>
uv remove <package>
```

Do not install project dependencies with `pip`; use `uv` so the manifest and
lockfile remain synchronized.

### Handy commands

```bash
# Check and automatically fix lint issues
uv run ruff check --fix .

# Format Python files
uv run ruff format .

# Regenerate the Python UI after editing the Qt Designer form
uv run pyuic6 qt_designer/ui.ui -o gui/ui.py
```

## Planned work

- Implement the linear and system solvers, function plotter, and calculus
  workspace.
