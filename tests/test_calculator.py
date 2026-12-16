import unittest

from core.enums import AngleMode, CalculatorShortcut
from core.error_handler import ErrorHandler
from core.expression_parser import ExpressionParser
from core.function_catalog import resolve_function
from core.math_engine import MathEngine


class CalculatorInputTests(unittest.TestCase):
    def test_parses_editable_input_and_evaluates_nested_expression(self) -> None:
        parser = ExpressionParser()
        parser.set_expression_text("2 * (3 + 4)")

        self.assertTrue(ErrorHandler().validate_syntax(parser.token_list))
        self.assertEqual(MathEngine().evaluate(parser.token_list), 14.0)

    def test_supports_postfix_percentage_and_rejects_invalid_domains(self) -> None:
        parser = ExpressionParser()
        parser.set_expression_text("50%")
        self.assertTrue(ErrorHandler().validate_syntax(parser.token_list))
        self.assertEqual(MathEngine().evaluate(parser.token_list), 0.5)

        parser.set_expression_text("ln(-1)")
        with self.assertRaisesRegex(ValueError, "Domain error"):
            MathEngine().evaluate(parser.token_list)

    def test_rejects_multiple_decimal_points_in_one_number(self) -> None:
        parser = ExpressionParser()
        parser.set_expression_text("1.2.3")
        self.assertFalse(ErrorHandler().validate_syntax(parser.token_list))

    def test_expression_text_accepts_visible_operator_glyphs_and_trig_modes(
        self,
    ) -> None:
        parser = ExpressionParser()
        parser.set_expression_text(
            "2 \N{MULTIPLICATION SIGN} 3 + 4 \N{DIVISION SIGN} 2"
        )
        self.assertEqual(MathEngine().evaluate(parser.token_list), 8.0)

        engine = MathEngine()
        engine.set_angle_mode(AngleMode.RADIAN)
        parser.set_expression_text("sin(0)")
        self.assertEqual(engine.evaluate(parser.token_list), 0.0)

    def test_division_by_zero_is_reported_as_a_calculator_error(self) -> None:
        parser = ExpressionParser()
        parser.set_expression_text("1 / 0")

        with self.assertRaises(ZeroDivisionError):
            MathEngine().evaluate(parser.token_list)

    def test_zero_divided_by_zero_is_indeterminate(self) -> None:
        parser = ExpressionParser()
        parser.set_expression_text("0 / 0")

        with self.assertRaisesRegex(ValueError, "indeterminate"):
            MathEngine().evaluate(parser.token_list)

        error = ValueError("0 divided by 0 is indeterminate.")
        error_type, message = ErrorHandler().translate_exception(error)
        self.assertEqual(error_type.value, "UNDEFINED_0_0")
        self.assertEqual(message, "0 divided by 0 is indeterminate.")

    def test_scientific_shortcuts_apply_to_the_complete_final_operand(self) -> None:
        parser = ExpressionParser()
        parser.set_expression_text("2 + sin(30)")
        self.assertTrue(parser.apply_power(2))
        self.assertEqual(MathEngine().evaluate(parser.token_list), 2.25)

        parser.set_expression_text("2 + sin(30)")
        parser.apply_reciprocal()
        self.assertEqual(MathEngine().evaluate(parser.token_list), 4.0)

    def test_sign_toggle_and_delete_edit_the_final_operand(self) -> None:
        parser = ExpressionParser()
        parser.set_expression_text("2 + 3")
        parser.toggle_sign()
        self.assertEqual(MathEngine().evaluate(parser.token_list), -1.0)

        parser.toggle_sign()
        self.assertEqual(MathEngine().evaluate(parser.token_list), 5.0)
        parser.delete_token()
        self.assertEqual(parser.token_list, ["2", "+"])

    def test_keypad_tokens_join_digits_and_clear_the_expression(self) -> None:
        parser = ExpressionParser()
        for token in ("1", ".", "5"):
            parser.add_token(token)

        self.assertEqual(parser.token_list, ["1.5"])
        parser.clear()
        self.assertEqual(parser.token_list, [])

    def test_trigonometric_logarithmic_and_root_functions(self) -> None:
        parser = ExpressionParser()
        engine = MathEngine()

        for expression, expected in (
            ("sin(90)", 1.0),
            ("asin(1)", 90.0),
            ("log(100)", 2.0),
            ("sqrt(9)", 3.0),
            ("e^x(1)", 2.718281828459045),
        ):
            with self.subTest(expression=expression):
                parser.set_expression_text(expression)
                self.assertAlmostEqual(engine.evaluate(parser.token_list), expected)

    def test_inverse_trigonometric_functions_in_degree_mode(self) -> None:
        parser = ExpressionParser()
        engine = MathEngine()
        engine.set_angle_mode(AngleMode.DEGREE)

        for expression, expected in (
            ("asin(0.5)", 30.0),
            ("acos(0.5)", 60.0),
            ("atan(1)", 45.0),
        ):
            with self.subTest(expression=expression):
                parser.set_expression_text(expression)
                self.assertAlmostEqual(engine.evaluate(parser.token_list), expected)

    def test_inverse_trigonometric_functions_in_radian_mode(self) -> None:
        parser = ExpressionParser()
        engine = MathEngine()
        engine.set_angle_mode(AngleMode.RADIAN)

        for expression, expected in (
            ("asin(0.5)", 0.5235987755982989),
            ("acos(0.5)", 1.0471975511965976),
            ("atan(1)", 0.7853981633974483),
        ):
            with self.subTest(expression=expression):
                parser.set_expression_text(expression)
                self.assertAlmostEqual(
                    engine.evaluate(parser.token_list),
                    expected,
                    places=12,
                )

    def test_syntax_validation_rejects_incomplete_groups_and_operators(self) -> None:
        parser = ExpressionParser()
        handler = ErrorHandler()

        for expression in ("", "2 +", "(2 + 3", "sin()", "2 ** 3"):
            with self.subTest(expression=expression):
                parser.set_expression_text(expression)
                self.assertFalse(handler.validate_syntax(parser.token_list))

    def test_exponents_are_right_associative_without_mutating_input(self) -> None:
        tokens = ["2", "^", "3", "^", "2"]

        self.assertEqual(MathEngine().evaluate(tokens), 512.0)
        self.assertEqual(tokens, ["2", "^", "3", "^", "2"])

    def test_error_translation_is_shared_and_stateless(self) -> None:
        handler = ErrorHandler()
        empty_type, empty_message = handler.translate_exception(
            ValueError("Empty expression")
        )
        syntax_type, syntax_message = handler.translate_exception(
            SyntaxError("bad syntax")
        )

        self.assertEqual(empty_type.value, "EMPTY_INPUT")
        self.assertEqual(syntax_type.value, "SYNTAX_ERROR")
        self.assertEqual(
            handler.message_for(ValueError("Empty expression")), empty_message
        )
        self.assertEqual(handler.message_for(SyntaxError("bad syntax")), syntax_message)

    def test_scientific_notation_and_shared_math_functions(self) -> None:
        parser = ExpressionParser()
        parser.set_expression_text("1.25e-3 * 8e2 + abs(-3) + exp(0)")

        self.assertEqual(MathEngine().evaluate(parser.token_list), 5.0)
        parser.set_expression_text("2pi")
        self.assertAlmostEqual(
            MathEngine().evaluate(parser.token_list), 2 * 3.141592653589793
        )

    def test_function_aliases_share_specs_and_evaluate_in_calculator(self) -> None:
        parser = ExpressionParser()
        parser.set_expression_text("√(9) + log10(100) + e^x(0)")

        self.assertTrue(ErrorHandler.validate_syntax(parser.token_list))
        self.assertEqual(MathEngine().evaluate(parser.token_list), 6.0)
        self.assertIs(resolve_function("√x"), resolve_function("sqrt"))
        self.assertIs(resolve_function("e^x"), resolve_function("exp"))
        self.assertEqual(CalculatorShortcut.SQUARE.value, "x²(")

    def test_math_engine_uses_shared_validation(self) -> None:
        with self.assertRaisesRegex(ValueError, "Invalid expression syntax"):
            MathEngine().evaluate(["2", "+"])


if __name__ == "__main__":
    unittest.main()
