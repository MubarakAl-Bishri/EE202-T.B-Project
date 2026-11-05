import unittest

from core import ErrorHandler, ErrorType


class TestErrorHandler(unittest.TestCase):
    def setUp(self) -> None:
        self.handler = ErrorHandler()

    def test_validate_syntax_accepts_supported_expressions(self) -> None:
        valid_expressions = (
            ["2", "+", "3", "*", "4"],
            ["-", "5", "^", "2"],
            ["(", "2", "+", "3", ")", "*", "4"],
            ["sin(", "30", ")"],
            ["2π", "+", "e"],
            ["2", "(", "3", ")"],
        )

        for tokens in valid_expressions:
            with self.subTest(tokens=tokens):
                self.assertTrue(self.handler.validate_syntax(tokens))

    def test_validate_syntax_rejects_malformed_expressions(self) -> None:
        invalid_expressions = (
            [],
            ["2", "+"],
            ["2", "*", "*", "3"],
            ["(", "2", "+", "3"],
            [")", "2", "("],
            ["(", ")"],
            ["sin(", ")"],
            ["2", "unknown", "3"],
        )

        for tokens in invalid_expressions:
            with self.subTest(tokens=tokens):
                self.assertFalse(self.handler.validate_syntax(tokens))

    def test_translate_exception_maps_and_records_errors(self) -> None:
        self.assertEqual(
            self.handler.translate_exception(ZeroDivisionError()),
            (ErrorType.DIV_ZERO, "Cannot divide by zero."),
        )
        self.assertEqual(
            self.handler.translate_exception(ValueError("Mismatched parentheses")),
            (ErrorType.SYNTAX_ERROR, "Invalid expression syntax."),
        )
        self.assertEqual(
            self.handler.translate_exception(ValueError("Domain error")),
            (ErrorType.DOMAIN_ERROR, "The operation is outside its valid domain."),
        )
        self.assertEqual(
            self.handler.get_history(),
            "Cannot divide by zero.\n"
            "Invalid expression syntax.\n"
            "The operation is outside its valid domain.",
        )

    def test_translate_exception_handles_empty_and_unknown_errors(self) -> None:
        self.assertEqual(
            self.handler.translate_exception(
                ValueError("Empty mathematical expression.")
            ),
            (ErrorType.EMPTY_INPUT, "Enter an expression."),
        )
        self.assertEqual(
            self.handler.translate_exception(RuntimeError()),
            (ErrorType.INVALID_INPUT, "The operation could not be completed."),
        )

    def test_delete_history_clears_recorded_errors(self) -> None:
        self.handler.translate_exception(ZeroDivisionError())

        self.handler.delete_history()

        self.assertEqual(self.handler.get_history(), "")


if __name__ == "__main__":
    unittest.main()
