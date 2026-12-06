"""Predefined graph functions and safe evaluation for custom expressions."""

import ast
import operator
from collections.abc import Callable
from typing import ClassVar

import numpy as np


class PredefinedFunction:
    """Evaluate a predefined function or safe custom expression."""

    FUNCTIONS: ClassVar[dict[str, tuple[str, Callable[[np.ndarray], np.ndarray]]]] = {
        "Linear": ("f(x) = x", lambda x: x),
        "Quadratic": ("f(x) = x²", lambda x: x**2),
        "Cubic": ("f(x) = x³", lambda x: x**3),
        "Sine": ("f(x) = sin(x)", np.sin),
        "Cosine": ("f(x) = cos(x)", np.cos),
        "Exponential": ("f(x) = eˣ", np.exp),
        "Natural logarithm": ("f(x) = ln(x)", np.log),
    }

    EXP_MAX_X = 700
    CUSTOM_FUNCTIONS: ClassVar[dict[str, Callable[[np.ndarray], np.ndarray]]] = {
        "sin": np.sin,
        "cos": np.cos,
        "tan": np.tan,
        "asin": np.arcsin,
        "acos": np.arccos,
        "atan": np.arctan,
        "ln": np.log,
        "log": np.log10,
        "sqrt": np.sqrt,
        "exp": np.exp,
        "abs": np.abs,
    }
    _BINARY_OPERATORS: ClassVar[dict[type[ast.operator], Callable]] = {
        ast.Add: operator.add,
        ast.Sub: operator.sub,
        ast.Mult: operator.mul,
        ast.Div: operator.truediv,
        ast.Pow: operator.pow,
        ast.Mod: operator.mod,
    }
    _UNARY_OPERATORS: ClassVar[dict[type[ast.unaryop], Callable]] = {
        ast.UAdd: operator.pos,
        ast.USub: operator.neg,
    }

    def __init__(self, name: str) -> None:
        if name not in self.FUNCTIONS:
            raise ValueError(f"Unknown function: '{name}'.")

        self.name = name
        self.equation, self.formula = self.FUNCTIONS[name]

    def evaluate(self, x_values: np.ndarray) -> np.ndarray:
        """Return the y-values for a NumPy array of x-values."""
        return self.formula(x_values)

    @classmethod
    def evaluate_custom(cls, expression: str, x_values: np.ndarray) -> np.ndarray:
        """Evaluate a small mathematical expression without executing Python code."""
        normalized = expression.replace("^", "**").strip()
        if not normalized:
            raise ValueError("Enter a function of x.")
        if len(normalized) > 200:
            raise ValueError("The function must be at most 200 characters.")

        try:
            syntax_tree = ast.parse(normalized, mode="eval")
        except SyntaxError as error:
            raise ValueError("Enter a valid mathematical expression.") from error

        def evaluate_node(node: ast.AST) -> np.ndarray | float:
            if isinstance(node, ast.Expression):
                return evaluate_node(node.body)
            if isinstance(node, ast.Name):
                if node.id == "x":
                    return x_values
                if node.id == "pi":
                    return np.pi
                raise ValueError(
                    f"Unknown name '{node.id}'. Use x and supported functions."
                )
            if isinstance(node, ast.Constant) and type(node.value) in (int, float):
                return node.value
            if isinstance(node, ast.BinOp):
                operation = cls._BINARY_OPERATORS.get(type(node.op))
                if operation is None:
                    raise ValueError("This operator is not supported in a function.")
                return operation(evaluate_node(node.left), evaluate_node(node.right))
            if isinstance(node, ast.UnaryOp):
                operation = cls._UNARY_OPERATORS.get(type(node.op))
                if operation is None:
                    raise ValueError("This unary operator is not supported.")
                return operation(evaluate_node(node.operand))
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                function = cls.CUSTOM_FUNCTIONS.get(node.func.id)
                if function is None or len(node.args) != 1 or node.keywords:
                    raise ValueError("Use a supported one-argument math function.")
                return function(evaluate_node(node.args[0]))
            raise ValueError("Enter a valid mathematical expression.")

        try:
            return np.asarray(evaluate_node(syntax_tree), dtype=float)
        except (ArithmeticError, TypeError, ValueError) as error:
            if isinstance(error, ValueError) and str(error).startswith(
                ("Enter ", "Unknown ", "This ", "Use ")
            ):
                raise
            raise ValueError(
                "The function cannot be evaluated for this interval."
            ) from error

    def check_domain(self, start: float, end: float) -> None:
        """Raise ``ValueError`` if the interval is outside the function domain."""
        if self.name == "Natural logarithm" and end <= 0:
            raise ValueError(
                "ln(x) is only defined for x > 0. "
                "Choose an interval that includes positive x values."
            )

        if self.name == "Exponential" and end > self.EXP_MAX_X:
            raise ValueError(
                f"eˣ is too large to plot for x > {self.EXP_MAX_X}. "
                "Please choose a smaller end value."
            )

    @classmethod
    def available_functions(cls) -> list[str]:
        """Return the function names for the GUI selection list."""
        return list(cls.FUNCTIONS)

    def __str__(self) -> str:
        return f"{self.name}: {self.equation}"
