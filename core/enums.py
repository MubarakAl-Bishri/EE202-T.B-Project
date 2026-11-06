"""Enumerations shared by the calculator's core modules."""

from enum import Enum


class AngleMode(Enum):
    """Supported angle units for trigonometric calculations."""

    DEGREE = "DEG"  # Interpret trig inputs and outputs as degrees.
    RADIAN = "RAD"  # Keep trig inputs and outputs in radians.


class MathFunction(Enum):
    """Function names and calculator shortcuts supported by the application."""

    SIN = "sin"  # Direct trigonometric functions.
    COS = "cos"
    TAN = "tan"
    ASIN = "asin"  # Inverse trigonometric functions.
    ACOS = "acos"
    ATAN = "atan"
    LN = "ln"  # Natural and base-10 logarithms.
    LOG = "log"
    EXPONENTIAL = "e^x"  # Natural exponential function.
    SQRT = "sqrt"  # Square-root function names and shortcuts.
    ROOT_SYMBOL = "√"
    ROOT_X = "√x"
    SQUARE = "x²"  # Integer-power shortcuts.
    CUBE = "x³"
    RECIPROCAL = "1/x"  # Reciprocal shortcut.


class ErrorType(Enum):
    """Categories used to classify calculator input and evaluation errors."""

    DIV_ZERO = "DIV_ZERO"  # An operation attempted division by zero.
    DOMAIN_ERROR = "DOMAIN_ERROR"  # A value is outside an operation's domain.
    SYNTAX_ERROR = "SYNTAX_ERROR"  # The expression cannot be parsed.
    EMPTY_INPUT = "EMPTY_INPUT"  # No expression was provided.
    NON_NUMERIC_INPUT = "NON_NUMERIC_INPUT"  # An operand is not numeric.
    NO_SOLUTION = "NO_SOLUTION"  # A solver found no valid solution.
    INVALID_INPUT = "INVALID_INPUT"  # Other invalid or unsupported input.


class CalculusOperation(Enum):
    """Calculus operations available to callers."""

    DERIVATIVE = "DERIVATIVE"  # Differentiate an expression.
    INTEGRAL = "INTEGRAL"  # Integrate an expression.
