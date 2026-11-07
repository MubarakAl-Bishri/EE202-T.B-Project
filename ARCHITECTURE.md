# Calculator Architecture

The application separates the PyQt6 interface from expression parsing,
calculation, and error handling.

## Application and interface

- `main.py` is the entry point; it starts `CalculatorController`.
- `qt_designer/ui.ui` defines the calculator-only interface.
- `gui/ui.py` is generated from the Designer form.
- `qt_designer/style.qss` contains the calculator's visual styling.
- `gui/calculator_controller.py` creates the application and window, wires the
  on-screen keypad to the parser, selects angle mode, validates calculations,
  and displays results or errors.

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

The controller displays validation and calculation errors in the result area.
The expression remains visible after a calculation. Input is keypad-only; the
expression field is read-only.

## UML scope

The UML includes proposed solver, plotting, and calculus classes as well as the
calculator classes. This application implements the calculator functionality
required for this project; those additional workspaces and symbolic helpers are
not part of the current application.
