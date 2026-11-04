import unittest

from core.expression_parser import ExpressionParser

# Assuming ExpressionParser is imported here:
# from your_module import ExpressionParser


class TestExpressionParser(unittest.TestCase):
    def setUp(self):
        """Re-initialize the parser before every test to ensure a clean state."""
        self.parser = ExpressionParser()

    # --- Setup & Basic State ---
    def test_initialization_and_clear(self):
        self.assertEqual(self.parser.token_list, [])
        self.parser.add_token("5")
        self.assertEqual(self.parser.token_list, ["5"])
        self.parser.clear()
        self.assertEqual(self.parser.token_list, [])

    # --- Token Insertion (add_token) ---
    def test_add_token_groups_consecutive_digits(self):
        self.parser.add_token("1")
        self.parser.add_token("2")
        self.parser.add_token("3")
        self.assertEqual(self.parser.token_list, ["123"])

    def test_add_token_separates_operators(self):
        self.parser.add_token("1")
        self.parser.add_token("+")
        self.parser.add_token("2")
        self.assertEqual(self.parser.token_list, ["1", "+", "2"])

    def test_add_token_prevents_duplicate_decimals(self):
        self.parser.add_token("1")
        self.parser.add_token(".")
        self.parser.add_token("5")
        self.parser.add_token(".")  # Should be ignored
        self.parser.add_token("2")
        self.assertEqual(self.parser.token_list, ["1.52"])

    def test_add_token_handles_constants(self):
        self.parser.add_token("π")
        self.parser.add_token("+")
        self.parser.add_token("e")
        self.assertEqual(self.parser.token_list, ["π", "+", "e"])

    # --- Token Deletion (delete_token) ---
    def test_delete_token_empty_buffer(self):
        # Should not raise an exception
        try:
            self.parser.delete_token()
            self.parser.delete_token(cursor_position=0)
        except Exception as e:
            self.fail(f"delete_token crashed on empty buffer with: {e}")

    def test_delete_token_partial_number(self):
        self.parser.tokens = ["123"]
        self.parser.delete_token()  # Default to end
        self.assertEqual(self.parser.token_list, ["12"])

    def test_delete_token_full_operator_or_function(self):
        self.parser.tokens = ["12", "+", "sin("]
        self.parser.delete_token()
        self.assertEqual(self.parser.token_list, ["12", "+"])
        self.parser.delete_token()
        self.assertEqual(self.parser.token_list, ["12"])

    # --- Token Modification ---
    def test_toggle_sign_positive_to_negative(self):
        self.parser.tokens = ["15"]
        self.parser.toggle_sign()
        self.assertEqual(self.parser.token_list, ["-15"])

    def test_toggle_sign_negative_to_positive(self):
        self.parser.tokens = ["-15"]
        self.parser.toggle_sign()
        self.assertEqual(self.parser.token_list, ["15"])

    def test_toggle_sign_empty_buffer(self):
        self.parser.toggle_sign()
        self.assertEqual(self.parser.token_list, ["-"])

    def test_set_tokens_from_result_strips_trailing_zero(self):
        self.parser.tokens = ["5", "+", "5"]
        self.parser.set_tokens_from_result(10.0)
        self.assertEqual(self.parser.token_list, ["10"])

    def test_set_tokens_from_result_keeps_necessary_decimals(self):
        self.parser.tokens = ["5", "+", "5.5"]
        self.parser.set_tokens_from_result(10.5)
        self.assertEqual(self.parser.token_list, ["10.5"])

    # --- Output Integrations ---
    def test_get_display_string(self):
        self.parser.tokens = ["12", "+", "5", "*", "sin(", "90", ")"]
        self.assertEqual(self.parser.display_string, "12 + 5 * sin( 90 )")


if __name__ == "__main__":
    unittest.main()
