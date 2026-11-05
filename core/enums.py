from enum import Enum


class AngleMode(Enum):
    DEGREE = "DEG"
    RADIAN = "RAD"


class MathFunction(Enum):
    SIN = "sin"
    COS = "cos"
    TAN = "tan"
    ASIN = "asin"
    ACOS = "acos"
    ATAN = "atan"
    LN = "ln"
    LOG = "log"
    EXPONENTIAL = "e^x"
    SQRT = "sqrt"
    ROOT_SYMBOL = "√"
    ROOT_X = "√x"
    SQUARE = "x²"
    CUBE = "x³"
    RECIPROCAL = "1/x"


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
