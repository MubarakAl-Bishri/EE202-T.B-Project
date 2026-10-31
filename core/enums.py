from enum import Enum


class AngleMode(Enum):
    DEGREE = "DEG"
    RADIAN = "RAD"


class ErrorType(Enum):
    DIV_ZERO = "DIV_ZERO"
    DOMAIN_ERROR = "DOMAIN_ERROR"
    SYNTAX_ERROR = "SYNTAX_ERROR"
    EMPTY_INPUT = "EMPTY_INPUT"
    NON_NUMERIC_INPUT = "NON_NUMERIC_INPUT"
    NO_SOLUTION = "NO_SOLUTION"
    INVALID_INPUT = "INVALID_INPUT"


class CalculusOperation(Enum):
    DERIVATIVE = "DERIVATIVE"
    INTEGRAL = "INTEGRAL"
