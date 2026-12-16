"""Differentiate and integrate user-entered expressions safely with SymPy."""

import sympy

from core.error_handler import ErrorHandler


class CalculusEngine:
    """Apply symbolic calculus operations to supported expressions."""

    _x = sympy.Symbol("x")

    def _parse(self, expression: str) -> sympy.Expr:
        return ErrorHandler.parse_symbolic(expression, symbols={"x": self._x})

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
        lower = ErrorHandler.parse_symbolic(lower_bound, allow_symbols=True)
        upper = ErrorHandler.parse_symbolic(upper_bound, allow_symbols=True)
        result = sympy.integrate(parsed, (self._x, lower, upper))
        return str(sympy.simplify(result))
