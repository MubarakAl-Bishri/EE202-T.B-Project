import unittest

import sympy

from core.calculus_engine import CalculusEngine
from core.error_handler import ErrorHandler


class CalculusEngineTests(unittest.TestCase):
    def setUp(self) -> None:
        self.engine = CalculusEngine()

    def parse(self, expression: str, *, allow_symbols: bool = False) -> sympy.Expr:
        return ErrorHandler.parse_symbolic(
            expression,
            allow_symbols=allow_symbols,
            symbols={"x": self.engine.variable},
        )

    def test_differentiates_a_user_expression(self) -> None:
        result = self.engine.differentiate(self.parse("x^3 + sin(x)"))
        self.assertEqual(result, "3·x^2 + cos(x)")
        self.assertNotIn("*", result)

        exponential = self.engine.differentiate(self.parse("exp(x)"))
        self.assertEqual(exponential, "exp(x)")

    def test_differentiates_supported_function_aliases(self) -> None:
        result = self.engine.differentiate(self.parse("e^x(x) + log10(x)"))
        self.assertEqual(result, "exp(x) + 1/(x·log(10))")

    def test_supports_nth_order_differentiation(self) -> None:
        result = self.engine.differentiate(self.parse("x^4"), order=2)
        self.assertEqual(result, "12·x^2")

    def test_integrates_indefinitely_and_with_symbolic_bounds(self) -> None:
        indefinite = self.engine.integrate_indefinite(self.parse("2*x"))
        self.assertEqual(indefinite, "x^2 + C")

        self.assertEqual(
            self.engine.integrate_definite(
                self.parse("x^2"), self.parse("0"), self.parse("2")
            ),
            "8/3",
        )
        result = self.engine.integrate_definite(
            self.parse("x"),
            self.parse("a", allow_symbols=True),
            self.parse("b", allow_symbols=True),
        )
        self.assertEqual(result, "-a^2/2 + b^2/2")

    def test_supports_repeated_indefinite_integration_with_each_constant(self) -> None:
        result = self.engine.integrate_indefinite(self.parse("1"), order=2)
        self.assertEqual(result, "C₁·x + C₂ + x^2/2")

    def test_rejects_calculus_orders_outside_supported_range(self) -> None:
        for order in (0, "11", "abc", "1.5", "", 1.5, True):
            with (
                self.subTest(order=order),
                self.assertRaisesRegex(ValueError, "integer from 1 to 10"),
            ):
                ErrorHandler.validate_calculus_order(order)
        self.assertEqual(ErrorHandler.validate_calculus_order("1"), 1)

    def test_rejects_invalid_or_unsafe_expressions_and_bounds(self) -> None:
        for expression in ("", "x.__class__", "__import__('os')"):
            with self.subTest(expression=expression), self.assertRaises(ValueError):
                self.parse(expression)

        with self.assertRaises(ValueError):
            self.parse("not a bound", allow_symbols=True)

    def test_rejects_zero_divided_by_zero_in_symbolic_expressions(self) -> None:
        with self.assertRaisesRegex(ValueError, "indeterminate"):
            self.parse("0/0")


if __name__ == "__main__":
    unittest.main()
