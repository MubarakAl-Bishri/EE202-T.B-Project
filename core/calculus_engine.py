"""Differentiate and integrate parsed expressions with SymPy."""

import sympy


class CalculusEngine:
    """Apply symbolic calculus operations to supported expressions."""

    _SUBSCRIPT_DIGITS = str.maketrans("0123456789", "₀₁₂₃₄₅₆₇₈₉")
    variable = sympy.Symbol("x")

    def differentiate(self, expression: sympy.Expr, order: int = 1) -> str:
        """Return the simplified derivative of a parsed expression."""
        result = sympy.simplify(sympy.diff(expression, self.variable, order))
        return self._format_expression(result)

    def integrate_indefinite(self, expression: sympy.Expr, order: int = 1) -> str:
        """Return the requested repeated indefinite integral of a parsed expression."""
        integral = expression
        for _ in range(order):
            integral = sympy.integrate(integral, self.variable)
        integral = sympy.simplify(integral)
        if order == 1:
            return f"{self._format_expression(integral)} + C"

        integration_constants = []
        for index in range(1, order + 1):
            power = order - index
            constant = sympy.Symbol(f"C{str(index).translate(self._SUBSCRIPT_DIGITS)}")
            integration_constants.append(
                constant * self.variable**power / sympy.factorial(power)
            )
        result = sympy.simplify(integral + sum(integration_constants))
        return self._format_expression(result)

    def integrate_definite(
        self,
        expression: sympy.Expr,
        lower_bound: sympy.Expr,
        upper_bound: sympy.Expr,
    ) -> str:
        """Return the definite integral of a parsed expression and bounds."""
        result = sympy.integrate(expression, (self.variable, lower_bound, upper_bound))
        return self._format_expression(sympy.simplify(result))

    @staticmethod
    def _format_expression(expression: sympy.Expr) -> str:
        """Render SymPy's compact form with mathematical operators."""
        return str(expression).replace("**", "^").replace("*", "·")
