# Scientific Calculator

A PyQt6 scientific calculator with basic arithmetic, scientific functions,
degree/radian angle modes, a two-equation linear solver, and a predefined
function plotter.

## Team

- Mubarak Ismail Al-Bishri
- Mohammad Almenhali
- Naeif
- Meshal Saud Alharbi
- Abdulrahman Almalki

## Requirements

- Python 3.14 or newer
- [uv](https://docs.astral.sh/uv/)

## Run the application

From the project folder, install the declared dependencies and start the app:

```bash
uv sync
uv run python main.py
```

Use the sidebar to switch between **Calculator**, **System Solver**, and
**Function Plotter**. In the system solver, enter coefficients for
`a₁x + b₁y = c₁` and `a₂x + b₂y = c₂`, then select **Solve System**. In the
function plotter, choose a predefined function, enter the start and end of the
interval, and select **Plot Function**.

The calculator supports arithmetic, parentheses, powers, π and e,
trigonometric and inverse trigonometric functions, logarithms, exponentials,
square roots, squares, cubes, and reciprocals. The solver handles two linear
equations in two unknowns. The plotter graphs linear, quadratic, cubic, sine,
cosine, exponential, and natural-logarithm functions over a user-selected
interval.

## Project layout

- `core/` — expression parsing, calculation, linear-system solving, and plotting
- `gui/` — generated calculator interface, controller, and workspace pages
- `qt_designer/` — Qt Designer form and stylesheet
- `ARCHITECTURE.md` — implementation scope and class responsibilities
- `uml/` — class design, including the checkpoint-three class diagram
- `main.py` — application entry point

Run the focused solver and plotting tests:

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
