"""Differentiate and integrate user-entered expressions safely with SymPy."""

import ast
import operator
from collections.abc import Callable
from typing import ClassVar

import sympy


class CalculusEngine:
    """Parse supported math expressions and apply symbolic calculus operations."""

    _x = sympy.Symbol("x")
    _functions: ClassVar[dict[str, Callable]] = {
        "sin": sympy.sin,
        "cos": sympy.cos,
        "tan": sympy.tan,
        "asin": sympy.asin,
        "acos": sympy.acos,
        "atan": sympy.atan,
        "ln": sympy.log,
        "log": lambda value: sympy.log(value, 10),
        "sqrt": sympy.sqrt,
        "exp": sympy.exp,
    }
    _binary_operators: ClassVar[dict[type[ast.operator], Callable]] = {
        ast.Add: operator.add,
        ast.Sub: operator.sub,
        ast.Mult: operator.mul,
        ast.Div: operator.truediv,
        ast.Pow: operator.pow,
    }
    _unary_operators: ClassVar[dict[type[ast.unaryop], Callable]] = {
        ast.UAdd: operator.pos,
        ast.USub: operator.neg,
    }

    def _parse(self, expression: str, *, allow_symbols: bool = False) -> sympy.Expr:
        normalized = expression.replace("^", "**").strip()
        if not normalized or len(normalized) > 200:
            raise ValueError("Enter a non-empty expression of at most 200 characters.")

        try:
            syntax_tree = ast.parse(normalized, mode="eval")
        except SyntaxError as error:
            raise ValueError("Enter a valid mathematical expression.") from error

        def parse_node(node: ast.AST) -> sympy.Expr:
            if isinstance(node, ast.Expression):
                return parse_node(node.body)
            if isinstance(node, ast.Name):
                if node.id == "x":
                    return self._x
                if node.id == "pi":
                    return sympy.pi
                if node.id == "e":
                    return sympy.E
                if allow_symbols and node.id.isidentifier():
                    return sympy.Symbol(node.id)
                raise ValueError(f"Unknown name '{node.id}'.")
            if isinstance(node, ast.Constant) and type(node.value) in (int, float):
                return sympy.sympify(node.value)
            if isinstance(node, ast.BinOp):
                operation = self._binary_operators.get(type(node.op))
                if operation is None:
                    raise ValueError("This operator is not supported.")
                return operation(parse_node(node.left), parse_node(node.right))
            if isinstance(node, ast.UnaryOp):
                operation = self._unary_operators.get(type(node.op))
                if operation is None:
                    raise ValueError("This unary operator is not supported.")
                return operation(parse_node(node.operand))
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                function = self._functions.get(node.func.id)
                if function is None or len(node.args) != 1 or node.keywords:
                    raise ValueError("Use a supported one-argument math function.")
                return function(parse_node(node.args[0]))
            raise ValueError("Enter a valid mathematical expression.")

        try:
            return parse_node(syntax_tree)
        except (RecursionError, TypeError) as error:
            raise ValueError("The expression is too complex to process.") from error

    def differentiate(self, expression: str) -> str:
        """Return the simplified first derivative with respect to x."""
        parsed = self._parse(expression)
        return str(sympy.simplify(sympy.diff(parsed, self._x)))

    def integrate_indefinite(self, expression: str) -> str:
        """Return the simplified indefinite integral, including its constant."""
        parsed = self._parse(expression)
        integral = sympy.integrate(parsed, self._x)
        return f"{sympy.simplify(integral)} + C"

    def integrate_definite(
        self, expression: str, lower_bound: str, upper_bound: str
    ) -> str:
        """Return the definite integral for numeric or symbolic bounds."""
        parsed = self._parse(expression)
        lower = self._parse(lower_bound, allow_symbols=True)
        upper = self._parse(upper_bound, allow_symbols=True)
        result = sympy.integrate(parsed, (self._x, lower, upper))
        return str(sympy.simplify(result))
