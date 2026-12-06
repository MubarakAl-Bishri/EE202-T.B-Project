# Scientific Calculator Architecture

The application separates PyQt6 pages from calculation, solving, plotting,
calculus, and history services.

## Application and interface

- `main.py` starts `CalculatorController`.
- `qt_designer/ui.ui` defines the calculator form; `gui/ui.py` is generated from
  it. `qt_designer/style.qss` contains shared styling.
- `gui/calculator_controller.py` creates the application, wires navigation and
  signals, and coordinates the core services.
- `gui/workspaces.py` contains `HomePage`, `SystemSolverPage`,
  `FunctionPlotterPage`, `CalculusPage`, and `HistoryPage`. These pages collect
  input and display results; they do not perform the calculations.

The calculator's editable `QLineEdit` is the input source. `ExpressionParser`
converts its text to tokens, while the controller preserves normal cursor,
selection, and keyboard editing. Enter/Return and Space calculate the current
expression.

## Calculation and data services

- `core/expression_parser.py` tokenizes editable expressions and retains keypad
  operations for signs, powers, and reciprocals.
- `core/math_engine.py` evaluates arithmetic, percentages, constants,
  trigonometric and inverse-trigonometric functions, logarithms, exponentials,
  and roots. `core/enums.py` defines shared angle modes and operation types.
- `core/error_handler.py` validates calculator tokens and translates evaluation
  errors for the GUI.
- `core/solver.py` defines `LinearEquation` and solves two equations in two
  unknowns. `SystemSolverPage` validates its six numeric fields before the
  controller calls the solver.
- `core/predefined_function.py` supplies the seven predefined plots and safely
  evaluates custom expressions using a restricted mathematical syntax.
  `core/plot.py` (`GraphPlotter`) samples functions, draws labeled and gridded
  Matplotlib figures, applies line styles/markers/colors, and exports images.
- `core/calculus_engine.py` parses supported expressions and owns all SymPy
  differentiation and integration logic. `CalculusPage` collects an operation,
  expression, and optional definite-integral bounds.
- `core/history_manager.py` (`HistoryManager`) stores calculator results and
  errors in SQLite under the user's home directory. `HistoryPage` displays the
  saved entries.

The controller passes validated page input to these services and displays
their results or user-facing errors. Custom plot expressions are limited to
arithmetic, `x`, and the supported one-argument functions; calculator and
calculus logic do not evaluate arbitrary Python input.

## Tests and UML

The `tests/` modules cover calculator input and domains, plotting, history,
calculus, and solving. `uml/checkpoint3.puml` shows the current class
responsibilities and relationships.
