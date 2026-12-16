import unittest

import sympy

from core.calculus_engine import CalculusEngine


class CalculusEngineTests(unittest.TestCase):
    def setUp(self) -> None:
        self.engine = CalculusEngine()

    def test_differentiates_a_user_expression(self) -> None:
        result = self.engine.differentiate("x^3 + sin(x)")
        self.assertEqual(result, "3*x**2 + cos(x)")
        self.assertEqual(self.engine.differentiate("exp(x)"), "exp(x)")

    def test_differentiates_supported_function_aliases(self) -> None:
        self.assertEqual(
            self.engine.differentiate("e^x(x) + log10(x)"), "exp(x) + 1/(x*log(10))"
        )

    def test_integrates_indefinitely_and_with_symbolic_bounds(self) -> None:
        self.assertEqual(self.engine.integrate_indefinite("2*x"), "x**2 + C")

        self.assertEqual(self.engine.integrate_definite("x^2", "0", "2"), "8/3")
        result = self.engine.integrate_definite("x", "a", "b")
        self.assertEqual(
            sympy.sympify(result), (sympy.Symbol("b") ** 2 - sympy.Symbol("a") ** 2) / 2
        )

    def test_rejects_invalid_or_unsafe_expressions_and_bounds(self) -> None:
        for expression in ("", "x.__class__", "__import__('os')"):
            with self.subTest(expression=expression), self.assertRaises(ValueError):
                self.engine.differentiate(expression)

        with self.assertRaises(ValueError):
            self.engine.integrate_definite("x", "0", "not a bound")

    def test_rejects_zero_divided_by_zero_in_symbolic_expressions(self) -> None:
        with self.assertRaisesRegex(ValueError, "indeterminate"):
            self.engine.differentiate("0/0")


if __name__ == "__main__":
    unittest.main()
