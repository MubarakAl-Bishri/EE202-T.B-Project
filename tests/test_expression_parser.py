import unittest

from core.expression_parser import ExpressionParser

# Note: Adjust the import statement to match your file structure, e.g.,
# from parser_module import ExpressionParser


class TestExpressionParser(unittest.TestCase):
    def setUp(self):
        """Initialize a fresh ExpressionParser before every test."""
        self.parser = ExpressionParser()

    # --- Initialization and Basic Properties ---
    def test_initialization(self):
        self.assertEqual(self.parser.token_list, [])
        self.assertEqual(self.parser.display_string, "")

    def test_token_list_returns_a_copy(self):
        tokens = self.parser.token_list
        tokens.append("1")

        self.assertEqual(self.parser.token_list, [])

    def test_clear(self):
        self.parser._tokens = ["12", "+", "34"]
        self.parser.clear()
        self.assertEqual(self.parser.token_list, [])

    # --- add_token: Basic Appending ---
    def test_add_token_basic_digits(self):
        self.parser.add_token("1")
        self.parser.add_token("2")
        self.assertEqual(self.parser.token_list, ["12"])

    def test_add_token_operators(self):
        self.parser.add_token("12")
        self.parser.add_token("+")
        self.parser.add_token("34")
        self.assertEqual(self.parser.token_list, ["12", "+", "34"])

    def test_add_token_functions(self):
        self.parser.add_token("sin(")
        self.parser.add_token("90")
        self.assertEqual(self.parser.token_list, ["sin(", "90"])

    # --- add_token: Decimals and Edge Cases ---
    def test_add_token_decimal_first(self):
        self.parser.add_token(".")
        self.assertEqual(self.parser.token_list, ["0."])

    def test_add_token_decimal_middle(self):
        self.parser.add_token("5")
        self.parser.add_token(".")
        self.parser.add_token("5")
        self.assertEqual(self.parser.token_list, ["5.5"])

    def test_add_token_prevent_multiple_decimals(self):
        self.parser.add_token("5")
        self.parser.add_token(".")
        self.parser.add_token("5")
        self.parser.add_token(".")  # Should be ignored
        self.assertEqual(self.parser.token_list, ["5.5"])

    def test_add_token_after_existing_decimal_token(self):
        self.parser._tokens = ["5.5", "+"]
        self.parser.add_token(".")
        self.assertEqual(self.parser.token_list, ["5.5", "+", "0."])

    # --- add_token: Constants and Negatives (Requires the fixes discussed previously) ---
    def test_add_token_negative_concatenation(self):
        self.parser._tokens = ["-5"]
        self.parser.add_token("3")
        self.assertEqual(self.parser.token_list, ["-53"])

    def test_add_token_constants_concatenation(self):
        self.parser._tokens = ["3"]
        self.parser.add_token("π")
        self.assertEqual(self.parser.token_list, ["3π"])

    # --- add_token: Cursor Positioning ---
    def test_add_token_cursor_insert_digit_middle(self):
        self.parser._tokens = ["13"]
        # String is "13". Insert '2' at cursor 1 (between 1 and 3)
        self.parser.add_token("2", cursor_position=1)
        self.assertEqual(self.parser.token_list, ["123"])

    def test_add_token_cursor_insert_operator_between_tokens(self):
        self.parser._tokens = ["12", "34"]
        # String is "12 34". Insert '+' at cursor 3 (the space)
        self.parser.add_token("+", cursor_position=3)
        self.assertEqual(self.parser.token_list, ["12", "+", "34"])

    def test_add_token_cursor_out_of_bounds_negative(self):
        self.parser._tokens = ["12"]
        self.parser.add_token("3", cursor_position=-5)
        self.assertEqual(
            self.parser.token_list, ["12"]
        )  # Should ignore or prepend cleanly

    def test_add_token_cursor_out_of_bounds_positive(self):
        self.parser._tokens = ["12"]
        self.parser.add_token("3", cursor_position=100)
        self.assertEqual(self.parser.token_list, ["12"])  # Safe ignore or append to end

    # --- delete_token: Standard and Edge Cases ---
    def test_delete_token_empty(self):
        # Should not raise an error
        self.parser.delete_token()
        self.assertEqual(self.parser.token_list, [])

    def test_delete_token_from_end_digit(self):
        self.parser._tokens = ["123"]
        self.parser.delete_token()
        self.assertEqual(self.parser.token_list, ["12"])

    def test_delete_token_from_end_operator(self):
        self.parser._tokens = ["12", "+"]
        self.parser.delete_token()
        self.assertEqual(self.parser.token_list, ["12"])

    def test_delete_token_from_end_function(self):
        self.parser._tokens = ["12", "+", "sin("]
        self.parser.delete_token()
        self.assertEqual(self.parser.token_list, ["12", "+"])

    def test_delete_token_last_digit_leaves_empty(self):
        self.parser._tokens = ["1"]
        self.parser.delete_token()
        self.assertEqual(self.parser.token_list, [])

    def test_delete_token_negative_single_digit(self):
        self.parser._tokens = ["-5"]
        self.parser.delete_token()
        # According to logic: new_token != "-" -> self.tokens.pop()
        self.assertEqual(self.parser.token_list, [])

    # --- delete_token: Cursor Positioning ---
    def test_delete_token_cursor_middle_of_number(self):
        self.parser._tokens = ["123", "+", "456"]
        # display: "123 + 456" (Length 9).
        # Cursor at 2 means delete character before index 2 (which is '2' at index 1)
        self.parser.delete_token(cursor_position=2)
        self.assertEqual(self.parser.token_list, ["13", "+", "456"])

    def test_delete_token_cursor_on_operator(self):
        self.parser._tokens = ["12", "+", "34"]
        # display: "12 + 34" (Length 7).
        # Cursor at 5 (after '+ ') targets the '+' token.
        self.parser.delete_token(cursor_position=5)
        self.assertEqual(self.parser.token_list, ["12", "34"])

    def test_deleting_any_function_name_character_removes_its_call(self):
        for cursor_position in (3, 4, 5):
            with self.subTest(cursor_position=cursor_position):
                self.parser._tokens = ["7", "tan(", "77", ")"]
                self.parser.delete_token(cursor_position=cursor_position)
                self.assertEqual(self.parser.token_list, ["7"])

    def test_delete_token_cursor_zero(self):
        self.parser._tokens = ["123"]
        self.parser.delete_token(cursor_position=0)
        self.assertEqual(
            self.parser.token_list, ["123"]
        )  # Nothing to delete to the left

    # --- toggle_sign: Standard and Edge Cases ---
    def test_toggle_sign_empty(self):
        self.parser.toggle_sign()
        self.assertEqual(self.parser.token_list, ["-"])

    def test_toggle_sign_positive_to_negative(self):
        self.parser._tokens = ["12"]
        self.parser.toggle_sign()
        self.assertEqual(self.parser.token_list, ["-12"])

    def test_toggle_sign_negative_to_positive(self):
        self.parser._tokens = ["-12"]
        self.parser.toggle_sign()
        self.assertEqual(self.parser.token_list, ["12"])

    def test_toggle_sign_constants(self):
        self.parser._tokens = ["π"]
        self.parser.toggle_sign()
        self.assertEqual(self.parser.token_list, ["-π"])
        self.parser.toggle_sign()
        self.assertEqual(self.parser.token_list, ["π"])

    def test_toggle_sign_operator(self):
        self.parser._tokens = ["12", "+"]
        self.parser.toggle_sign()
        # Should ignore the '+' and do nothing
        self.assertEqual(self.parser.token_list, ["12", "+"])

    def test_toggle_sign_with_cursor(self):
        self.parser._tokens = ["12", "+", "34"]
        # Cursor at 2 targets the first token "12"
        self.parser.toggle_sign(cursor_position=2)
        self.assertEqual(self.parser.token_list, ["-12", "+", "34"])

    def test_toggle_sign_changes_a_parenthesized_operand_as_a_whole(self):
        self.parser._tokens = ["1", "+", "(", "2", "+", "3", ")"]
        self.parser.toggle_sign()
        self.assertEqual(
            self.parser.token_list, ["1", "+", "-", "(", "2", "+", "3", ")"]
        )
        self.parser.toggle_sign()
        self.assertEqual(self.parser.token_list, ["1", "+", "(", "2", "+", "3", ")"])

    def test_toggle_sign_changes_a_powered_operand_as_a_whole(self):
        self.parser._tokens = ["5", "^", "2"]
        self.parser.toggle_sign()
        self.assertEqual(self.parser.token_list, ["-", "5", "^", "2"])

    def test_toggle_sign_removes_a_separate_unary_minus(self):
        self.parser._tokens = ["-", "5"]
        self.parser.toggle_sign()
        self.assertEqual(self.parser.token_list, ["5"])

    def test_apply_power_uses_the_previous_complete_operand(self):
        self.parser._tokens = ["(", "2", "+", "3", ")"]
        self.assertTrue(self.parser.apply_power(2))
        self.assertEqual(self.parser.token_list, ["(", "2", "+", "3", ")", "^", "2"])

    def test_apply_power_groups_an_existing_power_before_extending_it(self):
        self.parser._tokens = ["2", "^", "3"]
        self.assertTrue(self.parser.apply_power(2))
        self.assertEqual(self.parser.token_list, ["(", "2", "^", "3", ")", "^", "2"])

    def test_apply_power_preserves_a_negative_base(self):
        self.parser._tokens = ["-5"]
        self.assertTrue(self.parser.apply_power(2))
        self.assertEqual(self.parser.token_list, ["(", "-5", ")", "^", "2"])

    # --- set_tokens_from_result ---
    def test_set_tokens_from_result_integer(self):
        self.parser.set_tokens_from_result(15.0)
        self.assertEqual(self.parser.token_list, ["15"])

    def test_set_tokens_from_result_float(self):
        self.parser.set_tokens_from_result(15.5)
        self.assertEqual(self.parser.token_list, ["15.5"])


if __name__ == "__main__":
    unittest.main()
