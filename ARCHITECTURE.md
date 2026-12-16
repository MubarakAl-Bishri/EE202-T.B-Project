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

- `core/expression_parser.py` tokenizes editable expressions, retains keypad
  operations for signs, powers, and reciprocals, and provides the shared
  restricted parser for symbolic and NumPy expression evaluation.
- `core/enums.py` defines shared non-function types and calculator shortcut
  actions.
- `core/function_catalog.py` is the single source for each math function's name,
  aliases, calculator evaluator, and SymPy evaluator. It also stores graph
  preset labels and expressions. The parser, validator, calculator, and graph
  presets all use these definitions.
- `core/math_engine.py` evaluates arithmetic, percentages, constants,
  trigonometric and inverse-trigonometric functions, logarithms, exponentials,
  roots, and absolute values using the catalog's numeric evaluators.
- `core/error_handler.py` is the shared validation and error-translation
  service. Calculator, calculus, solving, and plotting route their expression
  validation/evaluation helpers through it; no service maintains a separate
  error handler. `HistoryManager` is the single source of persisted calculation
  and error history.
- `core/solver.py` retains `LinearEquation` for direct two-variable linear
  solving and provides symbolic solving for square systems of linear or
  nonlinear equations. The solver infers unknowns from the entered equations.
- `core/predefined_function.py` evaluates catalogued graph presets and applies
  graph-specific domain checks; it uses the shared expression parser for
  predefined and custom evaluation. `core/plot.py` (`GraphPlotter`) samples
  functions, draws labeled and gridded Matplotlib figures at a density based on
  the visible canvas, resamples on view changes, and applies line
  styles/markers/colors. The plotter workspace provides direct mouse-drag pan,
  wheel zoom, and an origin-centered reset view.
- `CalculatorController` validates and parses calculus inputs before passing
  SymPy expressions to `core/calculus_engine.py`, which owns differentiation
  and integration logic. `CalculusPage` collects an operation, expression,
  order, and optional definite-integral bounds.
- `core/history_manager.py` (`HistoryManager`) stores calculator, solver,
  plotting, and calculus results and errors in SQLite under the user's home
  directory, with action labels and replay context. Plot updates are debounced
  for three seconds. `HistoryPage` displays saved actions and replays them in
  their original workspace when selected.

The controller passes page input to these services and displays their results
or shared user-facing errors. Custom expressions are restricted to arithmetic,
constants, variables allowed for the operation, and supported one-argument
functions; input is never evaluated as arbitrary Python code.

## Tests and UML

The `tests/` modules cover calculator input and domains, plotting, history,
calculus, and solving. `uml/checkpoint3.puml` shows the current class
responsibilities and relationships.
