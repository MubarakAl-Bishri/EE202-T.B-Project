"""Enumerations shared by the calculator's core modules."""

from enum import Enum


class AngleMode(Enum):
    """Supported angle units for trigonometric calculations."""

    DEGREE = "DEG"
    RADIAN = "RAD"


class CalculusOperation(Enum):
    """Calculus operations available to callers."""

    DERIVATIVE = "DERIVATIVE"
    INTEGRAL = "INTEGRAL"


class ErrorType(Enum):
    """Categories used to classify calculator input and evaluation errors."""

    DIV_ZERO = "DIV_ZERO"
    UNDEFINED_0_0 = "UNDEFINED_0_0"
    DOMAIN_ERROR = "DOMAIN_ERROR"
    SYNTAX_ERROR = "SYNTAX_ERROR"
    EMPTY_INPUT = "EMPTY_INPUT"
    NON_NUMERIC_INPUT = "NON_NUMERIC_INPUT"
    NO_SOLUTION = "NO_SOLUTION"
    INVALID_INPUT = "INVALID_INPUT"


class CalculatorShortcut(Enum):
    """Keypad actions that edit the current operand."""

    EXPONENTIAL = "e^x("
    SQUARE = "x²("
    CUBE = "x³("
    RECIPROCAL = "1/x("
