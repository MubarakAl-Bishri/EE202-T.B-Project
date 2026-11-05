import math
import unittest

from core import ExpressionParser, MathEngine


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

    def test_evaluate_handles_unary_signs(self) -> None:
        self.assertEqual(self.engine.evaluate(["-", "5", "+", "3"]), -2.0)

    def test_evaluate_handles_nested_parentheses(self) -> None:
        tokens = ["(", "2", "+", "(", "3", "*", "4", ")", ")", "^", "2"]

        self.assertEqual(self.engine.evaluate(tokens), 196.0)

    def test_evaluate_replaces_constants(self) -> None:
        self.assertAlmostEqual(self.engine.evaluate(["π", "*", "2"]), math.tau)
        self.assertAlmostEqual(self.engine.evaluate(["e", "^", "1"]), math.e)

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
        self.engine.current_result = 7.0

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
