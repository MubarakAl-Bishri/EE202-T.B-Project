# Scientific Calculator

A PyQt6 desktop calculator with basic arithmetic, scientific functions, and
degree/radian angle modes. Input is entered using the on-screen keypad.
Validation and calculation errors are displayed in the result area.

## Team

- Mubarak Ismail Al-Bishri
- Mohammad Almenhali
- Naeif
- Meshal Saud Alharbi
- Abdulrahman Almalki

## Requirements

- Python 3.14 or newer
- [uv](https://docs.astral.sh/uv/)

Install the declared dependencies and launch the application:

```bash
uv sync
uv run python main.py
```

The calculator supports arithmetic, parentheses, powers, π and e, trigonometric
and inverse trigonometric functions, logarithms, exponentials, square roots,
squares, cubes, and reciprocals.

## Project layout

- `core/` — enums, expression parsing, calculation, and error handling
- `gui/` — generated PyQt interface and calculator controller
- `qt_designer/` — Qt Designer form and stylesheet
- `ARCHITECTURE.md` — implementation scope and class responsibilities
- `uml/` — class design
- `main.py` — application entry point

Regenerate the Python interface after editing the Designer form:

```bash
uv run pyuic6 qt_designer/ui.ui -o gui/ui.py
```

Run the configured lint and format checks with:

```bash
uv run ruff check .
uv run ruff format --check .
```
