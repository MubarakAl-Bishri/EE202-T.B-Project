# Scientific Calculator

A PyQt6 scientific calculator with editable keyboard input, scientific
functions, degree/radian angle modes, calculation history, calculus, a
symbolic system solver, and a customizable function plotter.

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
one equation per row using `=` (for example, `x + y = 5`). Add rows to match
the number of variables. The solver automatically handles linear or nonlinear
systems and may return multiple solutions. Scientific notation and common
functions such as `sin`, `sqrt`, and `exp` are supported. In solver and plotter
expressions, implicit products such as `2x` and `2pi` work, and both `pi` and
`π` represent the constant. In the function plotter, choose a predefined
function or enter a custom function of `x`. Drag on the graph to pan and scroll
the mouse wheel to zoom around the pointer. **Reset View** restores the default
scale centered on `(0, 0)`. The graph resamples to the visible range and canvas
resolution. Select a line style, marker, and color, then use **Save Graph** to
export it.

The calculator supports direct keyboard editing (including cursor movement),
number and operator keys, and Enter/Return or Space to calculate. It supports
arithmetic, percentages, parentheses, powers, π and e, trigonometric and
inverse trigonometric functions, logarithms, exponentials, square roots,
squares, cubes, reciprocals, and absolute values. The solver handles square
systems of linear or nonlinear equations symbolically, including multiple
solutions when found.
The plotter includes linear, quadratic, cubic, sine, cosine, exponential, and
natural-logarithm functions, plus custom expressions using arithmetic and
`sin`, `cos`, `tan`, `asin`, `acos`, `atan`, `ln`, `log`, `sqrt`, `exp`, and
`abs`. Calculus supports n-th differentiation, repeated indefinite integration,
and definite integration with numeric or symbolic bounds. The calculus order
defaults to one; enter a different order when needed. Results use compact
mathematical notation with `^` for powers and `·` for multiplication.
Calculation results and errors
are stored locally in `~/.ee202_scientific_calculator/history.sqlite3`, along
with the action and inputs needed to replay calculator, solver, plotter, and
calculus work. Plot changes are saved after three seconds without further
plotter updates. Click a history entry to reopen its workspace and rerun it.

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
