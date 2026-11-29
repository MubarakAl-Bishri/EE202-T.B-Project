# Scientific Calculator Architecture

The application separates the PyQt6 workspaces from the calculation, solver,
and plotting services.

## Application and interface

- `main.py` is the entry point; it starts `CalculatorController`.
- `qt_designer/ui.ui` defines the scientific-calculator keypad.
- `gui/ui.py` is generated from the Designer form.
- `gui/workspaces.py` builds the home, linear-system solver, and function
  plotter pages.
- `qt_designer/style.qss` contains the shared dark workspace styling.
- `gui/calculator_controller.py` creates the application and window, wires the
  navigation and calculator keypad, coordinates the solver and plotter, and
  displays results or validation errors.

## Calculation core

- `core/expression_parser.py` stores keypad input as tokens and supports
  deletion, sign toggling, powers, reciprocals, and exponential entry.
- `core/math_engine.py` evaluates basic arithmetic, powers, constants,
  trigonometric and inverse trigonometric functions, logarithms, exponentials,
  and square roots.
- `core/error_handler.py` validates expression syntax and translates
  calculation exceptions into user-facing messages.
- `core/enums.py` defines angle modes, supported math functions, and error
  categories.
- `core/solver.py` defines `LinearEquation` and solves two equations in two
  unknowns with Cramer's rule.
- `core/predefined_function.py` defines the seven functions available to the
  plotter and enforces their domain limits.
- `core/plot.py` samples a selected function over a finite user interval and
  renders it on a Matplotlib `Figure`.

The solver page validates all six coefficient fields before constructing two
`LinearEquation` objects. `SystemSolver` returns a unique `(x, y)` result or
raises a visible validation error for a singular system. The plotter page
passes the selected function and interval to `GraphPlotter`; its figure is
embedded in the PyQt window with Matplotlib's Qt canvas.

The calculator expression remains visible after a calculation. Input is
keypad-only; the expression field is read-only.

## UML

[`uml/checkpoint3.puml`](uml/checkpoint3.puml) shows the implemented checkpoint
three classes and their relationships. The broader [`uml/classes.drawio`](uml/classes.drawio)
diagram retains the team's overall design.
