# Scientific Calculator

A PyQt6 scientific calculator with editable keyboard input, scientific
functions, degree/radian angle modes, calculation history, calculus, a
two-equation linear solver, and a customizable function plotter.

## Team

- Mubarak Ismail Al-Bishri
- Mohammad Almenhali
- Naeif
- Meshal Saud Alharbi
- Abdulrahman Almalki

## Requirements

- Python 3.11 or newer
- [uv](https://docs.astral.sh/uv/)

## Run the application

From the project folder, install the declared dependencies and start the app:

```bash
uv sync
uv run python main.py
```

Use the sidebar to switch between **Calculator**, **System Solver**,
**Function Plotter**, **Calculus**, and **History**. In the system solver, enter
coefficients for `a₁x + b₁y = c₁` and `a₂x + b₂y = c₂`, then select **Solve
System**. In the function plotter, choose a predefined function or enter a
custom function of `x`. The graph updates as you edit the custom expression.
Select a line style, marker, and color, then use **Save Graph** to export it.

The calculator supports direct keyboard editing (including cursor movement),
number and operator keys, and Enter/Return or Space to calculate. It supports
arithmetic, percentages, parentheses, powers, π and e, trigonometric and
inverse trigonometric functions, logarithms, exponentials, square roots,
squares, cubes, and reciprocals. The solver handles two linear equations in
two unknowns. The plotter includes linear, quadratic, cubic, sine, cosine,
exponential, and natural-logarithm functions, plus custom expressions using
arithmetic and `sin`, `cos`, `tan`, `asin`, `acos`, `atan`, `ln`, `log`, `sqrt`,
`exp`, and `abs`. Calculus supports differentiation, indefinite integration,
and definite integration with numeric or symbolic bounds. Calculation results
and errors are stored locally in
`~/.ee202_scientific_calculator/history.sqlite3`.

## Project layout

- `core/` — expression parsing, calculation, solving, plotting, calculus, and history
- `gui/` — generated calculator interface, controller, and workspace pages
- `qt_designer/` — Qt Designer form and stylesheet
- `ARCHITECTURE.md` — implementation scope and class responsibilities
- `uml/` — class design, including the checkpoint-three class diagram
- `main.py` — application entry point

Run the project tests:

```bash
uv run python -m unittest discover -s tests
```

Regenerate the calculator interface after editing the Designer form:

```bash
uv run pyuic6 qt_designer/ui.ui -o gui/ui.py
```

Run the configured lint and format checks with:

```bash
uv run ruff check .
uv run ruff format --check .
```
