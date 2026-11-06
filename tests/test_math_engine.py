import math
import unittest

from core import AngleMode, ExpressionParser, MathEngine, MathFunction


class TestMathEngine(unittest.TestCase):
    def setUp(self) -> None:
        self.engine = MathEngine()

    def test_evaluate_respects_operator_precedence(self) -> None:
        cases = [
            (["2", "+", "3", "*", "4"], 14.0),
            (["10", "/", "2", "+", "3"], 8.0),
            (["(", "2", "+", "3", ")", "*", "4"], 20.0),
        ]

        for tokens, expected in cases:
            with self.subTest(tokens=tokens):
                self.assertEqual(self.engine.evaluate(tokens), expected)

    def test_evaluate_exponentiation_is_right_associative(self) -> None:
        self.assertEqual(self.engine.evaluate(["2", "^", "3", "^", "2"]), 512.0)

    def test_evaluate_squared_negative_operand(self) -> None:
        self.assertEqual(self.engine.evaluate(["(", "-5", ")", "^", "2"]), 25.0)

    def test_evaluate_handles_unary_signs(self) -> None:
        self.assertEqual(self.engine.evaluate(["-", "5", "+", "3"]), -2.0)

    def test_evaluate_handles_nested_parentheses(self) -> None:
        tokens = ["(", "2", "+", "(", "3", "*", "4", ")", ")", "^", "2"]

        self.assertEqual(self.engine.evaluate(tokens), 196.0)

    def test_evaluate_replaces_constants(self) -> None:
        self.assertAlmostEqual(self.engine.evaluate(["π", "*", "2"]), math.tau)
        self.assertAlmostEqual(self.engine.evaluate(["e", "^", "1"]), math.e)

    def test_execute_trig_respects_degree_mode(self) -> None:
        self.assertAlmostEqual(self.engine.execute_trig(MathFunction.SIN, 30), 0.5)
        self.assertAlmostEqual(self.engine.execute_trig(MathFunction.COS, 60), 0.5)
        self.assertAlmostEqual(
            self.engine.execute_trig(MathFunction.TAN, 45), 1.0, places=12
        )

    def test_engine_state_is_read_only_outside_supported_methods(self) -> None:
        with self.assertRaises(AttributeError):
            self.engine.current_result = 1.0
        with self.assertRaises(AttributeError):
            self.engine.angle_mode = AngleMode.RADIAN

        self.engine.set_angle_mode(AngleMode.RADIAN)
        self.assertEqual(self.engine.angle_mode, AngleMode.RADIAN)

    def test_execute_trig_respects_radian_mode(self) -> None:
        self.engine.set_angle_mode(AngleMode.RADIAN)
        self.assertEqual(self.engine.angle_mode, AngleMode.RADIAN)

        self.assertAlmostEqual(
            self.engine.execute_trig(MathFunction.SIN, math.pi / 6), 0.5
        )
        self.assertAlmostEqual(
            self.engine.execute_trig(MathFunction.COS, math.pi / 3), 0.5
        )
        self.assertAlmostEqual(
            self.engine.execute_trig(MathFunction.TAN, math.pi / 4), 1.0, places=12
        )

    def test_evaluate_normalizes_near_zero_results(self) -> None:
        self.engine.set_angle_mode(AngleMode.RADIAN)

        self.assertEqual(self.engine.evaluate(["sin(", "π", ")"]), 0.0)
        self.assertEqual(self.engine.current_result, 0.0)

    def test_evaluate_rejects_division_by_sine_of_pi_in_radian_mode(self) -> None:
        self.engine.set_angle_mode(AngleMode.RADIAN)

        with self.assertRaises(ZeroDivisionError):
            self.engine.evaluate(
                [
                    "(",
                    "5",
                    "(",
                    "7",
                    ")",
                    "-",
                    "3",
                    "sin(",
                    "π",
                    ")",
                    ")",
                    "/",
                    "sin(",
                    "π",
                    ")",
                ]
            )

    def test_execute_inverse_trig_respects_angle_mode(self) -> None:
        self.assertAlmostEqual(self.engine.execute_trig(MathFunction.ASIN, 0.5), 30)
        self.assertAlmostEqual(self.engine.execute_trig(MathFunction.ACOS, 0.5), 60)
        self.assertAlmostEqual(self.engine.execute_trig(MathFunction.ATAN, 1), 45)

        self.engine.set_angle_mode(AngleMode.RADIAN)
        self.assertAlmostEqual(
            self.engine.execute_trig(MathFunction.ASIN, 0.5), math.pi / 6
        )
        self.assertAlmostEqual(
            self.engine.execute_trig(MathFunction.ACOS, 0.5), math.pi / 3
        )
        self.assertAlmostEqual(
            self.engine.execute_trig(MathFunction.ATAN, 1), math.pi / 4
        )

    def test_execute_trig_rejects_undefined_or_invalid_inputs(self) -> None:
        with self.assertRaisesRegex(ValueError, "tan is undefined"):
            self.engine.execute_trig(MathFunction.TAN, 90)

        for operation in (MathFunction.ASIN, MathFunction.ACOS):
            with (
                self.subTest(operation=operation),
                self.assertRaisesRegex(ValueError, "Invalid input"),
            ):
                self.engine.execute_trig(operation, 2)

        with self.assertRaisesRegex(ValueError, "Invalid operation"):
            self.engine.execute_trig(MathFunction.LOG, 0)

    def test_evaluate_dispatches_supported_math_functions(self) -> None:
        cases = [
            (["sin(", "30", ")"], 0.5),
            (["asin(", "0.5", ")"], 30.0),
            (["ln(", "e", ")"], 1.0),
            (["log(", "100", ")"], 2.0),
            (["e^x(", "1", ")"], math.e),
            (["sqrt(", "9", ")"], 3.0),
            (["√(", "9", ")"], 3.0),
            (["√x(", "9", ")"], 3.0),
            (["x²(", "3", ")"], 9.0),
            (["x³(", "2", ")"], 8.0),
            (["1/x(", "4", ")"], 0.25),
        ]

        for tokens, expected in cases:
            with self.subTest(tokens=tokens):
                self.assertAlmostEqual(self.engine.evaluate(tokens), expected)

    def test_evaluate_rejects_invalid_logarithm_and_square_root_domains(self) -> None:
        cases = [
            (["ln(", "0", ")"], "Logarithm"),
            (["log(", "-1", ")"], "Logarithm"),
            (["sqrt(", "-1", ")"], "Square root"),
        ]

        for tokens, message in cases:
            with (
                self.subTest(tokens=tokens),
                self.assertRaisesRegex(ValueError, message),
            ):
                self.engine.evaluate(tokens)

    def test_execute_arithmetic_handles_supported_operations(self) -> None:
        cases = [
            ("+", 5.0),
            ("-", -1.0),
            ("*", 6.0),
            ("/", 2 / 3),
        ]

        for operation, expected in cases:
            with self.subTest(operation=operation):
                self.assertEqual(
                    self.engine.execute_arithmetic(operation, 2, 3), expected
                )

    def test_execute_arithmetic_rejects_zero_division_and_unknown_operations(
        self,
    ) -> None:
        with self.assertRaises(ZeroDivisionError):
            self.engine.execute_arithmetic("/", 1, 0)

        with self.assertRaisesRegex(ValueError, "Unsupported operator"):
            self.engine.execute_arithmetic("%", 5, 2)

    def test_evaluate_supports_implicit_multiplication(self) -> None:
        cases = [
            (["2", "(", "3", "+", "4", ")"], 14.0),
            (["(", "2", "+", "3", ")", "4"], 20.0),
            (["π", "e"], math.pi * math.e),
        ]

        for tokens, expected in cases:
            with self.subTest(tokens=tokens):
                self.assertAlmostEqual(self.engine.evaluate(tokens), expected)

    def test_evaluate_splits_constants_attached_to_numbers(self) -> None:
        self.assertAlmostEqual(self.engine.evaluate(["3π"]), 3 * math.pi)
        self.assertAlmostEqual(self.engine.evaluate(["2e"]), 2 * math.e)
        self.assertAlmostEqual(self.engine.evaluate(["-3π"]), -3 * math.pi)

    def test_evaluate_accepts_parser_display_tokens(self) -> None:
        parser = ExpressionParser()
        parser.add_token("3")
        parser.add_token("π")

        self.assertEqual(parser.display_string, "3π")
        self.assertAlmostEqual(self.engine.evaluate(parser.token_list), 3 * math.pi)

    def test_evaluate_updates_current_result(self) -> None:
        result = self.engine.evaluate(["6", "/", "2"])

        self.assertEqual(result, 3.0)
        self.assertEqual(self.engine.current_result, result)

    def test_evaluate_does_not_mutate_input_tokens(self) -> None:
        tokens = ["(", "2", "+", "3", ")", "*", "4"]
        original_tokens = tokens.copy()

        self.engine.evaluate(tokens)

        self.assertEqual(tokens, original_tokens)

    def test_evaluate_rejects_empty_expression(self) -> None:
        with self.assertRaisesRegex(ValueError, "empty expression"):
            self.engine.evaluate([])

    def test_evaluate_rejects_mismatched_parentheses(self) -> None:
        cases = [
            (["(", "2", "+", "3"], "missing closing parenthesis"),
            (["2", "+", "3", ")"], "unexpected closing parenthesis"),
        ]

        for tokens, message in cases:
            with (
                self.subTest(tokens=tokens),
                self.assertRaisesRegex(ValueError, message),
            ):
                self.engine.evaluate(tokens)

    def test_evaluate_rejects_empty_parentheses(self) -> None:
        with self.assertRaisesRegex(ValueError, "Empty parentheses"):
            self.engine.evaluate(["(", ")"])

    def test_division_by_zero_raises(self) -> None:
        with self.assertRaises(ZeroDivisionError):
            self.engine.evaluate(["5", "/", "0"])

    def test_failed_evaluation_does_not_replace_current_result(self) -> None:
        self.engine.evaluate(["7"])

        with self.assertRaises(ZeroDivisionError):
            self.engine.evaluate(["1", "/", "0"])

        self.assertEqual(self.engine.current_result, 7.0)

    def test_apply_pemdas_rejects_malformed_expressions(self) -> None:
        cases = [
            ([], "Empty mathematical expression"),
            (["2", "+"], "Unexpected end of expression"),
            (["2", "3"], "Unexpected token"),
            (["not-a-number"], "Invalid number"),
        ]

        for tokens, message in cases:
            with (
                self.subTest(tokens=tokens),
                self.assertRaisesRegex(ValueError, message),
            ):
                self.engine.apply_pemdas(tokens)


if __name__ == "__main__":
    unittest.main()
