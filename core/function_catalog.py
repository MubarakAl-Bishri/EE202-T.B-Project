"""Canonical math-function definitions, aliases, and graph presets."""

import math
import re
from collections.abc import Callable
from dataclasses import dataclass

import sympy

from core.enums import AngleMode

ScalarEvaluator = Callable[[float, AngleMode], float]
SymbolicEvaluator = Callable[[sympy.Expr], sympy.Expr]
NUMERIC_EPSILON = 1e-12


@dataclass(frozen=True)
class FunctionSpec:
    """One function's name, aliases, and calculator/symbolic implementations."""

    name: str
    aliases: tuple[str, ...]
    numeric: ScalarEvaluator
    symbolic: SymbolicEvaluator


def _angle_in_radians(value: float, mode: AngleMode) -> float:
    return math.radians(value) if mode == AngleMode.DEGREE else value


def _angle_from_radians(value: float, mode: AngleMode) -> float:
    return math.degrees(value) if mode == AngleMode.DEGREE else value


def _sin(value: float, mode: AngleMode) -> float:
    result = math.sin(_angle_in_radians(value, mode))
    return 0.0 if abs(result) <= NUMERIC_EPSILON else result


def _cos(value: float, mode: AngleMode) -> float:
    result = math.cos(_angle_in_radians(value, mode))
    return 0.0 if abs(result) <= NUMERIC_EPSILON else result


def _tan(value: float, mode: AngleMode) -> float:
    angle = _angle_in_radians(value, mode)
    if abs(math.cos(angle)) <= NUMERIC_EPSILON:
        raise ValueError("tan is undefined")
    return math.tan(angle)


def _inverse_trig(
    function: Callable[[float], float], value: float, mode: AngleMode
) -> float:
    if function in {math.asin, math.acos} and not -1 <= value <= 1:
        raise ValueError("Invalid input")
    return _angle_from_radians(function(value), mode)


def _logarithm(function: Callable[[float], float], value: float) -> float:
    if value <= 0:
        raise ValueError("Domain error: Logarithm of zero or negative number")
    return function(value)


def _square_root(value: float, _mode: AngleMode) -> float:
    if value < 0:
        raise ValueError("Domain error: Square root of a negative number")
    return math.sqrt(value)


def _reciprocal(value: float, _mode: AngleMode) -> float:
    if value == 0:
        raise ZeroDivisionError("Cannot divide by zero")
    return 1 / value


FUNCTIONS: tuple[FunctionSpec, ...] = (
    FunctionSpec("sin", (), _sin, sympy.sin),
    FunctionSpec("cos", (), _cos, sympy.cos),
    FunctionSpec("tan", (), _tan, sympy.tan),
    FunctionSpec(
        "asin",
        (),
        lambda value, mode: _inverse_trig(math.asin, value, mode),
        sympy.asin,
    ),
    FunctionSpec(
        "acos",
        (),
        lambda value, mode: _inverse_trig(math.acos, value, mode),
        sympy.acos,
    ),
    FunctionSpec(
        "atan",
        (),
        lambda value, mode: _inverse_trig(math.atan, value, mode),
        sympy.atan,
    ),
    FunctionSpec(
        "ln", ("loge",), lambda value, _mode: _logarithm(math.log, value), sympy.log
    ),
    FunctionSpec(
        "log",
        ("log10",),
        lambda value, _mode: _logarithm(math.log10, value),
        lambda value: sympy.log(value, 10),
    ),
    FunctionSpec("abs", ("absolute",), lambda value, _mode: abs(value), sympy.Abs),
    FunctionSpec(
        "exp", ("e^x", "exponential"), lambda value, _mode: math.exp(value), sympy.exp
    ),
    FunctionSpec("sqrt", ("√", "√x", "root"), _square_root, sympy.sqrt),
    FunctionSpec(
        "square", ("x²",), lambda value, _mode: value**2, lambda value: value**2
    ),
    FunctionSpec(
        "cube", ("x³",), lambda value, _mode: value**3, lambda value: value**3
    ),
    FunctionSpec(
        "reciprocal",
        ("1/x",),
        _reciprocal,
        lambda value: 1 / value,
    ),
)

_FUNCTIONS_BY_NAME = {
    spelling: function
    for function in FUNCTIONS
    for spelling in (function.name, *function.aliases)
}


def resolve_function(name: str) -> FunctionSpec | None:
    """Return a function definition for its canonical name or any alias."""
    return _FUNCTIONS_BY_NAME.get(name)


def function_names() -> tuple[str, ...]:
    """Return recognized function spellings, longest first for tokenization."""
    return tuple(sorted(_FUNCTIONS_BY_NAME, key=len, reverse=True))


def canonicalize_function_calls(expression: str) -> str:
    """Replace aliases only when they are used as function calls."""
    normalized = expression
    for alias in function_names():
        function = resolve_function(alias)
        if function is None or alias == function.name:
            continue
        pattern = re.compile(rf"(?<![A-Za-z_]){re.escape(alias)}(?=\s*\()")
        normalized = pattern.sub(function.name, normalized)
    return normalized


PREDEFINED_FUNCTIONS: dict[str, tuple[str, str]] = {
    "Linear": ("f(x) = x", "x"),
    "Quadratic": ("f(x) = x²", "x^2"),
    "Cubic": ("f(x) = x³", "x^3"),
    "Sine": ("f(x) = sin(x)", "sin(x)"),
    "Cosine": ("f(x) = cos(x)", "cos(x)"),
    "Exponential": ("f(x) = eˣ", "exp(x)"),
    "Natural logarithm": ("f(x) = ln(x)", "ln(x)"),
}
